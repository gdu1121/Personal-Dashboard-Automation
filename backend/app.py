from datetime import datetime, timedelta, timezone as utc_timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import Flask, jsonify, render_template, request

from backend import config
from backend.services.errors import IntegrationError
from backend.services.weather_service import get_hourly_forecast
from backend.services.route_service import get_commute_estimate
from backend.services.decision_engine import build_daily_recommendation

PROJECT_ROOT = config.PROJECT_ROOT
FRONTEND_FOLDER = PROJECT_ROOT + "/frontend"

app = Flask(
    __name__,
    static_folder=FRONTEND_FOLDER,
    static_url_path="",
    template_folder=FRONTEND_FOLDER
)


@app.get("/")
def home():
    return render_template("index.html", time_zone=config.TIME_ZONE)


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "message": "Dashboard backend is running.",
        "time_zone": config.TIME_ZONE,
    })


@app.get("/api/date")
def current_date():
    try:
        timezone = ZoneInfo(config.TIME_ZONE)
    except ZoneInfoNotFoundError:
        return jsonify({"error": f"Unknown time zone: {config.TIME_ZONE}"}), 500

    current_time = datetime.now(timezone)
    return jsonify({
        "current_date": current_time.strftime("%A, %B %d, %Y"),
        "current_time": current_time.strftime("%I:%M %p").lstrip("0"),
        "time_zone": config.TIME_ZONE,
    })


@app.post("/api/dashboard")
def dashboard():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Submit commute details as a JSON object."}), 400

    origin = str(data.get("origin", "")).strip()
    destination = str(data.get("destination", "")).strip()
    arrival_text = str(data.get("arrival_time", "")).strip()
    travel_mode = str(data.get("travel_mode", "DRIVE")).upper().strip()

    if not origin or not destination or not arrival_text:
        return jsonify({
            "error": "Please enter a starting location, destination, and arrival time."
        }), 400

    allowed_modes = {"DRIVE", "TRANSIT", "WALK", "BICYCLE"}
    if travel_mode not in allowed_modes:
        return jsonify({"error": "Choose a supported transportation method."}), 400

    if not config.GOOGLE_MAPS_API_KEY:
        return jsonify({
            "error": (
                "Google Routes API key is missing. Add GOOGLE_MAPS_API_KEY "
                "to your .env file."
            )
        }), 503

    if not config.WEATHER_LATITUDE or not config.WEATHER_LONGITUDE:
        return jsonify({
            "error": (
                "Weather coordinates are missing. Add WEATHER_LATITUDE and "
                "WEATHER_LONGITUDE to your .env file."
            )
        }), 503

    try:
        timezone = ZoneInfo(config.TIME_ZONE)
        arrival_time = datetime.fromisoformat(arrival_text)
        if arrival_time.tzinfo is None:
            arrival_time = arrival_time.replace(tzinfo=timezone, fold=0)
            round_trip = arrival_time.astimezone(
                ZoneInfo("UTC")
            ).astimezone(timezone).replace(tzinfo=None)
            if round_trip != datetime.fromisoformat(arrival_text):
                raise ValueError(
                    "That arrival time does not exist in the configured time zone."
                )
        else:
            arrival_time = arrival_time.astimezone(timezone)

        current_time = datetime.now(timezone)
        if arrival_time.astimezone(utc_timezone.utc) <= current_time.astimezone(
            utc_timezone.utc
        ):
            raise ValueError("Arrival time must be in the future.")

        commute = get_commute_estimate(
            origin,
            destination,
            travel_mode,
            config.GOOGLE_MAPS_API_KEY,
            arrival_time
        )

        estimated_departure = (
            arrival_time.astimezone(utc_timezone.utc)
            - timedelta(minutes=commute["duration_minutes"])
        ).astimezone(timezone)

        forecast = get_hourly_forecast(
            config.WEATHER_LATITUDE,
            config.WEATHER_LONGITUDE,
            estimated_departure,
            config.NOAA_USER_AGENT,
            config.TIME_ZONE
        )

        recommendation = build_daily_recommendation(
            commute,
            forecast,
            arrival_time,
            config.TIME_ZONE
        )

        return jsonify({
            "current_date": current_time.strftime("%A, %B %d, %Y"),
            "current_time": current_time.strftime("%I:%M %p").lstrip("0"),
            "time_zone": config.TIME_ZONE,
            "weather_location": config.WEATHER_LOCATION_NAME,
            "weather": forecast,
            "commute": commute,
            "decision": recommendation,
        })

    except ZoneInfoNotFoundError:
        return jsonify({"error": f"Unknown time zone: {config.TIME_ZONE}"}), 500
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    except IntegrationError as error:
        app.logger.warning("%s integration failed: %s", error.service, error)
        return jsonify({
            "error": str(error),
            "service": error.service,
        }), error.status_code
    except Exception:
        app.logger.exception("Unexpected dashboard request failure")
        return jsonify({
            "error": "The dashboard encountered an unexpected error. Please try again."
        }), 500


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=config.FLASK_DEBUG
    )
