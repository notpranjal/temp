import warnings
from unittest.mock import patch

from django.core.cache import CacheKeyWarning, caches
from django.test import RequestFactory, SimpleTestCase, override_settings
from django.urls import reverse
from requests import Response
from requests.exceptions import Timeout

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


    @override_settings(
        WEATHER_API_KEY="test-key",
        CACHES={"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}},
    )
    def test_reports_city_not_found_separately_from_weather_service_errors(self):
        cases = (
            (404, "Could not find that city. Please try another."),
            (401, "The weather service is unavailable. Please try again later."),
            (429, "The weather service is unavailable. Please try again later."),
            (503, "The weather service is unavailable. Please try again later."),
        )
        for status, message in cases:
            with self.subTest(status=status):
                upstream = Response()
                upstream.status_code = status
                request = self.requests.get(reverse("home"), {"city": "Chennai"})
                with patch("weather.views.requests.get", return_value=upstream):
                    response = weather_view(request)

                self.assertContains(response, message)
                self.assertNotContains(response, "<h2>Chennai</h2>", html=True)

    @override_settings(
        WEATHER_API_KEY="test-key",
        CACHES={"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}},
    )
    def test_invalid_weather_response_displays_service_error(self):
        invalid_bodies = (
            b"not JSON",
            b"{}",
            b"[]",
            b'{"weather": []}',
            b'{"weather": [{"description": "clear"}], "main": {"temp": "invalid"}}',
        )
        for body in invalid_bodies:
            with self.subTest(body=body):
                upstream = Response()
                upstream.status_code = 200
                upstream._content = body
                request = self.requests.get(reverse("home"), {"city": "Chennai"})
                with patch("weather.views.requests.get", return_value=upstream):
                    response = weather_view(request)

                self.assertContains(
                    response,
                    "The weather service returned invalid data. Please try again later.",
                )
                self.assertNotContains(response, "Could not find that city")

    @override_settings(
        WEATHER_API_KEY="test-key",
        CACHES={
            "default": {
                "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                "LOCATION": "weather-results-cache-test",
            }
        },
    )
    def test_live_cache_is_case_insensitive_and_excludes_sample_data(self):
        test_cache = caches["default"]
        test_cache.clear()
        self.addCleanup(test_cache.clear)
        live_weather = {
            "city": "New Delhi",
            "temp": 30,
            "condition": "Clear",
            "humidity": 75,
            "wind_speed": 4,
            "icon": "01d",
        }
        with patch(
            "weather.views.fetch_weather_for_city", return_value=live_weather
        ) as fetch, warnings.catch_warnings():
            warnings.simplefilter("error", CacheKeyWarning)
            sample_request = self.requests.get(
                reverse("home"), {"city": "New Delhi", "mock": "on"}
            )
            sample = weather_view(sample_request)
            self.assertContains(sample, "Sample weather data")
            fetch.assert_not_called()

            for city in ("New Delhi", "new delhi"):
                request = self.requests.get(reverse("home"), {"city": city})
                response = weather_view(request)
                self.assertContains(response, "<h2>New Delhi</h2>", html=True)
                self.assertNotContains(response, "Sample weather data")

        fetch.assert_called_once_with("New Delhi")


    @override_settings(
        WEATHER_API_KEY="test-key",
        CACHES={"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}},
    )
    def test_snow_with_clouds_uses_snowy_theme(self):
        weather = {"city": "Chennai", "condition": "Snow and Clouds"}
        with patch("weather.views.fetch_weather_for_city", return_value=weather):
            response = weather_view(self.requests.get(reverse("home"), {"city": "Chennai"}))

        self.assertContains(response, 'class="theme-snowy"')


    @override_settings(
        WEATHER_API_KEY="test-key",
        CACHES={"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}},
    )
    def test_city_whitespace_is_normalized_before_lookup(self):
        weather = {"city": "New Delhi", "condition": "Clear"}
        with patch("weather.views.fetch_weather_for_city", return_value=weather) as fetch:
            response = weather_view(
                self.requests.get(reverse("home"), {"city": " New   Delhi "})
            )

        self.assertContains(response, "<h2>New Delhi</h2>", html=True)
        fetch.assert_called_once_with("New Delhi")

    @override_settings(
        WEATHER_API_KEY="test-key",
        CACHES={"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}},
    )
    def test_weather_timeout_displays_network_error(self):
        request = self.requests.get(reverse("home"), {"city": "Chennai"})
        with patch("weather.views.requests.get", side_effect=Timeout):
            response = weather_view(request)

        self.assertContains(response, "Network error while contacting the weather service.")
        self.assertNotContains(response, "Could not find that city")


    @override_settings(WEATHER_API_KEY="")
    def test_city_length_limit_is_displayed_with_the_field(self):
        request = self.requests.get(reverse("home"), {"city": "a" * 81})
        response = weather_view(request)

        self.assertContains(response, 'id="city-errors"')
        self.assertContains(response, "at most 80 characters")
        self.assertContains(response, 'aria-describedby="city-errors"')
        self.assertNotContains(response, "Sample weather data")


    @override_settings(
        WEATHER_API_KEY="test-key",
        CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache",
                            "LOCATION": "weather-unicode-cache-test"}},
    )
    def test_unicode_casefolded_city_searches_share_cache(self):
        test_cache = caches["default"]
        test_cache.clear()
        self.addCleanup(test_cache.clear)
        weather = {"city": "Straße", "condition": "Clear"}
        with patch("weather.views.fetch_weather_for_city", return_value=weather) as fetch:
            for city in ("Straße", "STRASSE"):
                response = weather_view(self.requests.get(reverse("home"), {"city": city}))
                self.assertContains(response, "<h2>Straße</h2>", html=True)

        fetch.assert_called_once_with("Straße")


    @override_settings(WEATHER_API_KEY="test-key")
    def test_successful_weather_response_is_normalized(self):
        from .views import fetch_weather_for_city

        upstream = Response()
        upstream.status_code = 200
        upstream._content = (
            b'{"name":"Chennai","weather":[{"description":"light rain","icon":"10d"}],'
            b'"main":{"temp":28.6,"humidity":82},"wind":{"speed":3.5}}'
        )
        with patch("weather.views.requests.get", return_value=upstream) as get:
            weather = fetch_weather_for_city("Chennai")

        self.assertEqual(weather, {
            "city": "Chennai", "temp": 29, "condition": "Light Rain",
            "humidity": 82, "wind_speed": 3.5, "icon": "10d",
        })
        get.assert_called_once_with(
            "https://api.openweathermap.org/data/2.5/weather",
            params={"q": "Chennai", "appid": "test-key", "units": "metric"},
            timeout=10,
        )


    @override_settings(WEATHER_API_KEY="test-key")
    def test_weather_response_defaults_missing_name_and_icon(self):
        from .views import fetch_weather_for_city

        upstream = Response()
        upstream.status_code = 200
        upstream._content = (
            b'{"weather":[{"description":"clear sky"}],'
            b'"main":{"temp":20,"humidity":50},"wind":{"speed":2}}'
        )
        with patch("weather.views.requests.get", return_value=upstream):
            weather = fetch_weather_for_city("Chennai")

        self.assertEqual(weather["city"], "Chennai")
        self.assertEqual(weather["icon"], "")


    @override_settings(
        WEATHER_API_KEY="test-key",
        CACHES={"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}},
    )
    def test_weather_icon_is_decorative(self):
        weather = {"city": "Chennai", "condition": "Clear", "icon": "01d"}
        with patch("weather.views.fetch_weather_for_city", return_value=weather):
            response = weather_view(self.requests.get(reverse("home"), {"city": "Chennai"}))

        self.assertContains(response, '<img alt="" src="https://openweathermap.org/img/wn/01d@2x.png">', html=True)
        self.assertContains(response, "Clear")


    @override_settings(
        WEATHER_API_KEY="test-key",
        CACHES={"default": {"BACKEND": "django.core.cache.backends.dummy.DummyCache"}},
    )
    def test_weather_service_errors_are_announced(self):
        with patch("weather.views.requests.get", side_effect=Timeout):
            response = weather_view(self.requests.get(reverse("home"), {"city": "Chennai"}))

        self.assertContains(
            response,
            '<div class="error" role="alert">Network error while contacting the weather service.</div>',
            html=True,
        )


    @override_settings(WEATHER_API_KEY="")
    def test_sample_chart_has_accessible_name(self):
        response = weather_view(self.requests.get(reverse("home"), {"city": "Chennai"}))

        self.assertContains(
            response,
            '<canvas id="tempChart" height="140" role="img" aria-label="Sample temperature trend"></canvas>',
            html=True,
        )
