import unittest
from datetime import datetime
from backend.services.decision_engine import build_daily_recommendation


class DecisionEngineTests(unittest.TestCase):
    def setUp(self):
        self.commute = {
            "duration_minutes": 40,
            "normal_duration_minutes": 32,
            "traffic_delay_minutes": 8,
        }
        self.arrival = datetime.fromisoformat("2026-11-16T09:00:00")

    def test_rain_adds_weather_buffer(self):
        forecast = {
            "short_forecast": "Rain showers",
            "precipitation_probability": 70,
            "wind_speed": "10 mph",
        }
        result = build_daily_recommendation(
            self.commute, forecast, self.arrival, "America/New_York"
        )
        self.assertEqual(result["weather_buffer_minutes"], 10)
        self.assertEqual(result["total_recommended_travel_minutes"], 50)
        self.assertEqual(result["traffic_delay_minutes"], 8)
        self.assertTrue(result["recommended_departure"].startswith("2026-11-16T08:10:00"))

    def test_clear_weather_adds_no_buffer(self):
        forecast = {
            "short_forecast": "Mostly sunny",
            "precipitation_probability": 0,
            "wind_speed": "5 mph",
        }
        result = build_daily_recommendation(
            self.commute, forecast, self.arrival, "America/New_York"
        )
        self.assertEqual(result["weather_buffer_minutes"], 0)
        self.assertEqual(result["total_recommended_travel_minutes"], 40)

    def test_snow_adds_twenty_minutes(self):
        forecast = {
            "short_forecast": "Light snow",
            "precipitation_probability": 80,
            "wind_speed": "10 mph",
        }
        result = build_daily_recommendation(
            self.commute, forecast, self.arrival, "America/New_York"
        )
        self.assertEqual(result["weather_buffer_minutes"], 20)

    def test_departure_duration_is_elapsed_time_across_spring_dst(self):
        arrival = datetime.fromisoformat("2027-03-14T03:30:00-04:00")
        result = build_daily_recommendation(
            self.commute,
            {"short_forecast": "Clear", "precipitation_probability": 0},
            arrival,
            "America/New_York",
        )

        self.assertEqual(
            result["recommended_departure"],
            "2027-03-14T01:50:00-05:00"
        )

    def test_departure_duration_is_elapsed_time_across_fall_dst(self):
        arrival = datetime.fromisoformat("2027-11-07T02:30:00-05:00")
        result = build_daily_recommendation(
            self.commute,
            {"short_forecast": "Clear", "precipitation_probability": 0},
            arrival,
            "America/New_York",
        )

        self.assertEqual(
            result["recommended_departure"],
            "2027-11-07T01:50:00-05:00"
        )


if __name__ == "__main__":
    unittest.main()
