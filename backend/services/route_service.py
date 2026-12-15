from datetime import datetime, timedelta, timezone

import requests

from backend.services.errors import IntegrationError

GOOGLE_ROUTES_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"
GOOGLE_TRAFFIC_FORECAST_WINDOW = timedelta(days=7)


def _duration_to_seconds(duration_text):
    """Convert Google's duration format, such as '123s', to seconds."""
    if not duration_text or not duration_text.endswith("s"):
        raise ValueError(f"Unexpected route duration format: {duration_text}")
    return int(float(duration_text[:-1]))


def _route_duration(route, field):
    try:
        return _duration_to_seconds(route.get(field, route["duration"]))
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise IntegrationError(
            "Google Routes API",
            "Google Routes API returned an invalid route duration."
        ) from error


def _request_routes(body, headers):
    try:
        response = requests.post(
            GOOGLE_ROUTES_URL,
            json=body,
            headers=headers,
            timeout=20
        )
    except requests.Timeout as error:
        raise IntegrationError(
            "Google Routes API",
            "Google Routes API timed out. Please try again.",
            504
        ) from error
    except requests.RequestException as error:
        raise IntegrationError(
            "Google Routes API",
            "Google Routes API could not be reached. Please try again."
        ) from error

    try:
        response.raise_for_status()
    except requests.HTTPError as error:
        status = response.status_code
        if status in (401, 403):
            message = (
                "Google Routes API access was denied. Check the API key, "
                "Routes API access, and billing settings."
            )
        elif status == 400:
            message = (
                "Google Routes API rejected the route request. Check the "
                "locations and transportation method."
            )
        else:
            message = "Google Routes API returned an error. Please try again."
        raise IntegrationError(
            "Google Routes API",
            message,
            400 if status == 400 else 502
        ) from error

    try:
        routes = response.json().get("routes", [])
    except (ValueError, AttributeError) as error:
        raise IntegrationError(
            "Google Routes API",
            "Google Routes API returned an invalid response."
        ) from error

    if not isinstance(routes, list) or not routes:
        raise IntegrationError(
            "Google Routes API",
            "Google Routes API did not find a route. Check the locations."
        )
    return routes[0]


def _make_route_body(origin, destination, travel_mode):
    return {
        "origin": {"address": origin},
        "destination": {"address": destination},
        "travelMode": travel_mode,
    }


def _get_route(origin, destination, travel_mode, headers, departure_time=None,
               routing_preference=None, arrival_time=None):
    body = _make_route_body(origin, destination, travel_mode)
    if routing_preference:
        body["routingPreference"] = routing_preference
    if departure_time is not None:
        body["departureTime"] = departure_time.isoformat(timespec="seconds")
    if arrival_time is not None:
        body["arrivalTime"] = arrival_time.isoformat(timespec="seconds")
    return _request_routes(body, headers)


def get_commute_estimate(
    origin,
    destination,
    travel_mode,
    api_key,
    arrival_time=None
):
    """
    Request a route and, for driving, forecast traffic at the planned departure.

    A traffic-unaware route provides a baseline. Its duration is used to
    estimate departure time before requesting Google's future traffic forecast.
    """
    if not api_key:
        raise ValueError(
            "Google Routes API key is missing. Add GOOGLE_MAPS_API_KEY to .env."
        )
    if arrival_time is not None and arrival_time.tzinfo is None:
        raise ValueError("The route arrival time must include a time zone.")

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "routes.duration,routes.staticDuration,routes.distanceMeters"
        ),
    }

    traffic_estimate_type = "typical"
    if travel_mode == "DRIVE" and arrival_time is not None:
        baseline = _get_route(
            origin, destination, travel_mode, headers,
            routing_preference="TRAFFIC_UNAWARE"
        )
        normal_seconds = _route_duration(baseline, "duration")
        estimated_departure = (
            arrival_time.astimezone(timezone.utc)
            - timedelta(seconds=normal_seconds)
        ).astimezone(arrival_time.tzinfo)
        now = datetime.now(timezone.utc)

        if now < estimated_departure <= now + GOOGLE_TRAFFIC_FORECAST_WINDOW:
            route = _get_route(
                origin, destination, travel_mode, headers,
                departure_time=estimated_departure,
                routing_preference="TRAFFIC_AWARE"
            )
            traffic_estimate_type = "forecast"
        elif estimated_departure <= now:
            route = _get_route(
                origin, destination, travel_mode, headers,
                routing_preference="TRAFFIC_AWARE"
            )
            traffic_estimate_type = "current"
        else:
            route = baseline
    else:
        route = _get_route(
            origin,
            destination,
            travel_mode,
            headers,
            routing_preference=(
                "TRAFFIC_AWARE"
                if travel_mode == "DRIVE" and arrival_time is None
                else None
            ),
            arrival_time=arrival_time if travel_mode == "TRANSIT" else None
        )
        if travel_mode == "DRIVE":
            traffic_estimate_type = "current"

    current_seconds = _route_duration(route, "duration")
    normal_seconds = (
        _route_duration(route, "staticDuration")
        if route.get("staticDuration") is not None
        else current_seconds
    )
    traffic_delay_seconds = max(0, current_seconds - normal_seconds)

    return {
        "duration_minutes": round(current_seconds / 60),
        "normal_duration_minutes": round(normal_seconds / 60),
        "traffic_delay_minutes": round(traffic_delay_seconds / 60),
        "distance_meters": route.get("distanceMeters"),
        "travel_mode": travel_mode,
        "traffic_estimate_type": traffic_estimate_type,
    }
