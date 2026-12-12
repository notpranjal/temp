from unittest.mock import patch

from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import reverse

from .views import weather_view


class WeatherResultsTests(SimpleTestCase):
    def setUp(self):
        self.requests = RequestFactory()

    @override_settings(WEATHER_API_KEY="")
    def test_missing_api_key_shows_labeled_sample_weather(self):
        with patch("weather.views.fetch_weather_for_city") as fetch:
            request = self.requests.get(reverse("home"), {"city": "Chennai"})
            response = weather_view(request)

        self.assertContains(response, "<h2>Chennai</h2>", html=True)
        self.assertContains(response, "Sample weather data")
        fetch.assert_not_called()

    @override_settings(WEATHER_API_KEY="test-key")
    def test_mock_option_shows_labeled_sample_weather(self):
        with patch("weather.views.fetch_weather_for_city") as fetch:
            request = self.requests.get(
                reverse("home"), {"city": "Chennai", "mock": "on"}
            )
            response = weather_view(request)

        self.assertContains(response, "Sample weather data")
        self.assertContains(response, "Sample temperatures")
        fetch.assert_not_called()

    @override_settings(
        WEATHER_API_KEY="test-key",
        CACHES={"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}},
    )
    def test_live_weather_omits_sample_label(self):
        weather = {
            "city": "Chennai",
            "temp": 30,
            "condition": "Clear",
            "humidity": 75,
            "wind_speed": 4,
            "icon": "01d",
        }
        with patch("weather.views.fetch_weather_for_city", return_value=weather) as fetch:
            request = self.requests.get(reverse("home"), {"city": "Chennai"})
            response = weather_view(request)

        self.assertContains(response, "<h2>Chennai</h2>", html=True)
        self.assertNotContains(response, "Sample weather data")
        fetch.assert_called_once_with("Chennai")
