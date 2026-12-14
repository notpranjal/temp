from unittest.mock import patch

from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import reverse

from .views import weather_view


CHART_SCRIPT = "https://cdn.jsdelivr.net/npm/chart.js"


class WeatherResultsTests(SimpleTestCase):
    def setUp(self):
        self.requests = RequestFactory()

    @override_settings(STATIC_URL="/test-static/")
    def test_stylesheet_uses_the_configured_static_url(self):
        response = weather_view(self.requests.get(reverse("home")))

        self.assertContains(
            response, '<link rel="stylesheet" href="/test-static/css/styles.css">',
            html=True,
        )

    def test_initial_page_does_not_load_the_chart(self):
        response = weather_view(self.requests.get(reverse("home")))

        self.assertNotContains(response, CHART_SCRIPT)
        self.assertNotContains(response, '<canvas id="tempChart"')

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
        self.assertContains(response, CHART_SCRIPT)
        self.assertContains(response, '<canvas id="tempChart"')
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
        self.assertNotContains(response, CHART_SCRIPT)
        self.assertNotContains(response, '<canvas id="tempChart"')
        fetch.assert_called_once_with("Chennai")
