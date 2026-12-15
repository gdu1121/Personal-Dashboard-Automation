from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def build_daily_recommendation(
    commute,
    forecast,
    arrival_time,
    timezone_name
):
    """
    Combine the route estimate and weather forecast into one recommendation.

    The route duration already includes Google's traffic estimate, so we do
    not add the traffic delay a second time.
    """
    local_timezone = ZoneInfo(timezone_name)

    if arrival_time.tzinfo is None:
        arrival_time = arrival_time.replace(tzinfo=local_timezone)
    else:
        arrival_time = arrival_time.astimezone(local_timezone)

    weather_buffer, weather_reasons = calculate_weather_buffer(forecast)

    route_minutes = commute["duration_minutes"]
    total_minutes = route_minutes + weather_buffer
    recommended_departure = (
        arrival_time.astimezone(timezone.utc) - timedelta(minutes=total_minutes)
    ).astimezone(local_timezone)

    return {
        "arrival_time": arrival_time.isoformat(),
        "recommended_departure": recommended_departure.isoformat(),
        "route_minutes": route_minutes,
        "normal_route_minutes": commute["normal_duration_minutes"],
        "traffic_delay_minutes": commute["traffic_delay_minutes"],
        "weather_buffer_minutes": weather_buffer,
        "total_recommended_travel_minutes": total_minutes,
        "weather_reasons": weather_reasons,
        "recommendation": (
            f"Leave by {recommended_departure.strftime('%I:%M %p').lstrip('0')} "
            f"to arrive by {arrival_time.strftime('%I:%M %p').lstrip('0')}."
        ),
    }


def calculate_weather_buffer(forecast):
    """Keep the decision rules in one place so they are easy to test."""
    from backend.services.weather_service import calculate_weather_buffer as weather_rule
    return weather_rule(forecast)
