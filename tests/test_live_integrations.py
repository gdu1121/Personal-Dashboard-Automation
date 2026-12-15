import os
import unittest
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from backend import config
from backend.services.route_service import get_commute_estimate
from backend.services.weather_service import get_hourly_forecast


@unittest.skipUnless(
    os.getenv("RUN_LIVE_API_TESTS") == "1",
    "Set RUN_LIVE_API_TESTS=1 to call the configured live APIs."
)
class LiveIntegrationTests(unittest.TestCase):
    def test_noaa_hourly_forecast(self):
        timezone = ZoneInfo(config.TIME_ZONE)
        forecast = get_hourly_forecast(
            config.WEATHER_LATITUDE,
            config.WEATHER_LONGITUDE,
            datetime.now(timezone) + timedelta(hours=3),
            config.NOAA_USER_AGENT,
            config.TIME_ZONE,
        )

        self.assertTrue(forecast["forecast_time"])
        self.assertTrue(forecast["short_forecast"])

    def test_google_future_driving_route(self):
        timezone = ZoneInfo(config.TIME_ZONE)
        route = get_commute_estimate(
            "White House, Washington, DC",
            "Lincoln Memorial, Washington, DC",
            "DRIVE",
            config.GOOGLE_MAPS_API_KEY,
            datetime.now(timezone) + timedelta(hours=3),
        )

        self.assertEqual(route["traffic_estimate_type"], "forecast")
        self.assertGreater(route["duration_minutes"], 0)


if __name__ == "__main__":
    unittest.main()
