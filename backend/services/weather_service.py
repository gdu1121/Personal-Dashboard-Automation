from datetime import datetime
from zoneinfo import ZoneInfo

import requests

from backend.services.errors import IntegrationError

NOAA_BASE_URL = "https://api.weather.gov"


def _get_json(url, headers):
    try:
        response = requests.get(url, headers=headers, timeout=15)
    except requests.Timeout as error:
        raise IntegrationError(
            "NOAA",
            "NOAA weather service timed out. Please try again.",
            504
        ) from error
    except requests.RequestException as error:
        raise IntegrationError(
            "NOAA",
            "NOAA weather service could not be reached. Please try again."
        ) from error

    try:
        response.raise_for_status()
    except requests.HTTPError as error:
        status = response.status_code
        raise IntegrationError(
            "NOAA",
            "NOAA could not provide a forecast for these coordinates.",
            503 if status == 429 or status >= 500 else 400
        ) from error

    try:
        return response.json()
    except ValueError as error:
        raise IntegrationError(
            "NOAA",
            "NOAA returned an invalid weather response."
        ) from error


def get_hourly_forecast(
    latitude,
    longitude,
    target_time,
    user_agent,
    timezone_name
):
    """
    Get the NOAA hourly forecast closest to target_time.

    NOAA first needs a /points lookup to discover the correct forecast URL
    for the supplied coordinates. We then request that hourly forecast.
    """
    headers = {
        "User-Agent": user_agent,
        "Accept": "application/geo+json",
    }

    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError) as error:
        raise ValueError("Weather coordinates must be valid numbers.") from error
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("Weather coordinates are outside the valid range.")

    points_url = f"{NOAA_BASE_URL}/points/{latitude},{longitude}"
    points_data = _get_json(points_url, headers)
    try:
        forecast_url = points_data.get("properties", {}).get("forecastHourly")
    except AttributeError as error:
        raise IntegrationError(
            "NOAA",
            "NOAA returned an invalid point response."
        ) from error

    if not forecast_url:
        raise IntegrationError(
            "NOAA",
            "NOAA did not provide an hourly forecast for these coordinates."
        )

    forecast_data = _get_json(forecast_url, headers)
    try:
        periods = forecast_data.get("properties", {}).get("periods", [])
    except AttributeError as error:
        raise IntegrationError(
            "NOAA",
            "NOAA returned an invalid hourly forecast."
        ) from error
    if not periods:
        raise IntegrationError("NOAA", "NOAA returned an empty hourly forecast.")

    if target_time.tzinfo is None:
        target_time = target_time.replace(tzinfo=ZoneInfo(timezone_name))

    try:
        parsed_periods = [
            (
                datetime.fromisoformat(period["startTime"]),
                datetime.fromisoformat(period["endTime"]),
                period,
            )
            for period in periods
        ]
    except (KeyError, TypeError, ValueError) as error:
        raise IntegrationError(
            "NOAA",
            "NOAA returned an invalid hourly forecast period."
        ) from error

    selected_period = None
    for start, end, period in parsed_periods:
        if start <= target_time < end:
            selected_period = period
            break

    if selected_period is None:
        selected_period = min(
            parsed_periods,
            key=lambda item: abs((item[0] - target_time).total_seconds())
        )[2]

    properties = selected_period
    precipitation = properties.get("probabilityOfPrecipitation", {}).get("value")
    wind_speed = properties.get("windSpeed", "")

    return {
        "forecast_time": properties.get("startTime"),
        "temperature": properties.get("temperature"),
        "temperature_unit": properties.get("temperatureUnit", "F"),
        "short_forecast": properties.get("shortForecast", "Forecast unavailable"),
        "precipitation_probability": precipitation,
        "wind_speed": wind_speed,
        "wind_direction": properties.get("windDirection", ""),
        "is_daytime": properties.get("isDaytime"),
    }


def calculate_weather_buffer(forecast):
    """
    Estimate extra travel time from the forecast.

    These are simple, transparent starter rules for the class project.
    They are not official NOAA travel-delay predictions.
    """
    description = forecast.get("short_forecast", "").lower()
    precipitation = forecast.get("precipitation_probability")
    wind_text = forecast.get("wind_speed", "")

    buffer_minutes = 0
    reasons = []

    if any(word in description for word in ("thunderstorm", "thunder")):
        buffer_minutes = max(buffer_minutes, 20)
        reasons.append("Thunderstorms are forecast")
    elif any(word in description for word in ("snow", "sleet", "ice", "freezing")):
        buffer_minutes = max(buffer_minutes, 20)
        reasons.append("Snow or icy conditions are forecast")
    elif any(word in description for word in ("rain", "shower", "drizzle")):
        buffer_minutes = max(buffer_minutes, 10)
        reasons.append("Rain is forecast")

    if precipitation is not None and precipitation >= 60:
        if buffer_minutes == 0:
            buffer_minutes = 10
        reasons.append(f"{precipitation}% chance of precipitation")

    try:
        first_wind_number = int(wind_text.split()[0])
        if first_wind_number >= 25:
            buffer_minutes = max(buffer_minutes, 10)
            reasons.append(f"Strong winds are forecast ({wind_text})")
    except (ValueError, IndexError, AttributeError):
        pass

    if not reasons:
        reasons.append("No major weather-related delay detected")

    return buffer_minutes, reasons
