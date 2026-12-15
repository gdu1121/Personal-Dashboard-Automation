import os
from dotenv import load_dotenv

# Load values from the .env file in the project root.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()
WEATHER_LATITUDE = os.getenv("WEATHER_LATITUDE", "").strip()
WEATHER_LONGITUDE = os.getenv("WEATHER_LONGITUDE", "").strip()
WEATHER_LOCATION_NAME = os.getenv("WEATHER_LOCATION_NAME", "Destination").strip()
NOAA_USER_AGENT = os.getenv(
    "NOAA_USER_AGENT",
    "PersonalDailyDashboard/1.0 (student project)"
).strip()
TIME_ZONE = os.getenv("TIME_ZONE", "America/New_York").strip()
FLASK_DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
