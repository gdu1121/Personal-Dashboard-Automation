import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from backend import config
from backend.app import app
from backend.services.errors import IntegrationError


class DashboardAppTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()
        self.timezone_name = "America/New_York"
        self.timezone = ZoneInfo(self.timezone_name)
        self.arrival = (datetime.now(self.timezone) + timedelta(days=2)).replace(
            hour=12, minute=0, second=0, microsecond=0
        )
        self.payload = {
            "origin": "Origin",
            "destination": "Destination",
            "arrival_time": self.arrival.strftime("%Y-%m-%dT%H:%M"),
            "travel_mode": "DRIVE",
        }

    @patch("backend.app.get_hourly_forecast")
    @patch("backend.app.get_commute_estimate")
    def test_naive_input_uses_configured_timezone(
        self, get_commute, get_forecast
    ):
        get_commute.return_value = {
            "duration_minutes": 30,
            "normal_duration_minutes": 30,
            "traffic_delay_minutes": 0,
            "traffic_estimate_type": "forecast",
        }
        get_forecast.return_value = {
            "short_forecast": "Clear",
            "precipitation_probability": 0,
            "wind_speed": "5 mph",
        }

        with patch.object(config, "TIME_ZONE", self.timezone_name):
            response = self.client.post("/api/dashboard", json=self.payload)

        self.assertEqual(response.status_code, 200)
        requested_arrival = get_commute.call_args.args[4]
        self.assertEqual(requested_arrival.tzinfo.key, self.timezone_name)
        self.assertEqual(response.get_json()["time_zone"], self.timezone_name)
        self.assertIn(self.timezone_name, self.client.get("/").get_data(as_text=True))

    @patch("backend.app.get_commute_estimate")
    def test_nonexistent_dst_wall_time_is_rejected(self, get_commute):
        payload = dict(self.payload, arrival_time="2026-03-08T02:30")
        with patch.object(config, "TIME_ZONE", self.timezone_name):
            response = self.client.post("/api/dashboard", json=payload)

        self.assertEqual(response.status_code, 400)
        self.assertIn("does not exist", response.get_json()["error"])
        get_commute.assert_not_called()

    @patch("backend.app.get_hourly_forecast")
    @patch("backend.app.get_commute_estimate")
    def test_repeated_dst_wall_time_uses_first_occurrence(
        self, get_commute, get_forecast
    ):
        get_commute.return_value = {
            "duration_minutes": 30,
            "normal_duration_minutes": 30,
            "traffic_delay_minutes": 0,
            "traffic_estimate_type": "forecast",
        }
        get_forecast.return_value = {
            "short_forecast": "Clear",
            "precipitation_probability": 0,
            "wind_speed": "5 mph",
        }
        payload = dict(self.payload, arrival_time="2027-11-07T01:30")

        with patch.object(config, "TIME_ZONE", self.timezone_name):
            response = self.client.post("/api/dashboard", json=payload)

        self.assertEqual(response.status_code, 200)
        requested_arrival = get_commute.call_args.args[4]
        self.assertEqual(requested_arrival.fold, 0)

    @patch("backend.app.get_commute_estimate")
    def test_non_object_json_is_rejected(self, get_commute):
        response = self.client.post("/api/dashboard", json=["invalid"])

        self.assertEqual(response.status_code, 400)
        get_commute.assert_not_called()

    @patch("backend.app.get_commute_estimate")
    def test_unexpected_error_is_logged_without_leaking_details(
        self, get_commute
    ):
        get_commute.side_effect = RuntimeError("private upstream detail")

        with patch.object(config, "TIME_ZONE", self.timezone_name):
            with self.assertLogs("backend.app", level="ERROR"):
                response = self.client.post("/api/dashboard", json=self.payload)

        self.assertEqual(response.status_code, 500)
        self.assertNotIn("private upstream detail", response.get_data(as_text=True))

    @patch("backend.app.get_commute_estimate")
    def test_integration_errors_are_returned_safely(self, get_commute):
        get_commute.side_effect = IntegrationError(
            "Google Routes API", "Google Routes API timed out.", 504
        )

        with patch.object(config, "TIME_ZONE", self.timezone_name):
            response = self.client.post("/api/dashboard", json=self.payload)

        self.assertEqual(response.status_code, 504)
        self.assertEqual(response.get_json()["service"], "Google Routes API")


if __name__ == "__main__":
    unittest.main()
