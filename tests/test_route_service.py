import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch

from backend.services.route_service import get_commute_estimate


def route_response(duration, static_duration=None):
    route = {"duration": duration}
    if static_duration is not None:
        route["staticDuration"] = static_duration
    response = Mock()
    response.json.return_value = {"routes": [route]}
    response.raise_for_status.return_value = None
    return response


class RouteServiceTests(unittest.TestCase):
    @patch("backend.services.route_service.requests.post")
    def test_driving_requests_future_traffic_for_estimated_departure(self, post):
        post.side_effect = [
            route_response("1800s"),
            route_response("2400s", "1800s"),
        ]
        arrival = datetime.now(timezone.utc) + timedelta(hours=2)

        result = get_commute_estimate(
            "Origin", "Destination", "DRIVE", "test-key", arrival
        )

        future_request = post.call_args_list[1].kwargs["json"]
        expected_departure = (arrival - timedelta(minutes=30)).isoformat(
            timespec="seconds"
        )
        self.assertEqual(future_request["departureTime"], expected_departure)
        self.assertEqual(future_request["routingPreference"], "TRAFFIC_AWARE")
        self.assertEqual(result["traffic_estimate_type"], "forecast")
        self.assertEqual(result["duration_minutes"], 40)
        self.assertEqual(result["traffic_delay_minutes"], 10)

    @patch("backend.services.route_service.requests.post")
    def test_driving_beyond_forecast_window_uses_typical_duration(self, post):
        post.return_value = route_response("1800s")
        arrival = datetime.now(timezone.utc) + timedelta(days=8)

        result = get_commute_estimate(
            "Origin", "Destination", "DRIVE", "test-key", arrival
        )

        self.assertEqual(post.call_count, 1)
        self.assertEqual(result["traffic_estimate_type"], "typical")
        self.assertEqual(result["duration_minutes"], 30)

    @patch("backend.services.route_service.requests.post")
    def test_transit_uses_requested_arrival_time(self, post):
        post.return_value = route_response("1800s")
        arrival = datetime.now(timezone.utc) + timedelta(hours=2)

        get_commute_estimate(
            "Origin", "Destination", "TRANSIT", "test-key", arrival
        )

        body = post.call_args.kwargs["json"]
        self.assertEqual(
            body["arrivalTime"], arrival.isoformat(timespec="seconds")
        )
        self.assertNotIn("departureTime", body)


if __name__ == "__main__":
    unittest.main()
