from django.shortcuts import render
from django.conf import settings
from django.core.cache import cache
from .forms import CityForm
import requests
import random
import json
from datetime import datetime, timedelta
from hashlib import sha256


def fetch_weather_for_city(city_name: str):
    api_key = getattr(settings, 'WEATHER_API_KEY', '')
    if not api_key:
        raise RuntimeError('Missing OpenWeather API key. Set OPENWEATHER_API_KEY env var.')

    params = {
        'q': city_name,
        'appid': api_key,
        'units': 'metric'
    }
    resp = requests.get('https://api.openweathermap.org/data/2.5/weather', params=params, timeout=10)
    if resp.status_code == 404:
        raise ValueError('City not found')
    if resp.status_code != 200:
        raise requests.HTTPError('Weather service returned an error', response=resp)
    try:
        data = resp.json()
        condition = data['weather'][0]
        return {
            'city': data.get('name', city_name),
            'temp': round(data['main']['temp']),
            'condition': condition['description'].title(),
            'humidity': data['main']['humidity'],
            'wind_speed': data['wind']['speed'],
            'icon': condition.get('icon', ''),
        }
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OverflowError) as exc:
        raise RuntimeError(
            'The weather service returned invalid data. Please try again later.'
        ) from exc


def weather_view(request):
    form = CityForm(request.GET or None)
    weather_data = None
    error_message = None
    use_mock = False
    theme = 'default'
    hourly_labels = []
    hourly_temps = []

    if form.is_valid():
        city = form.cleaned_data['city'].strip()

        # helper to build mock payload and a 6-hour series
        def build_mock(city_name: str):
            mock_conditions = [
                ('Clear', '01d'),
                ('Clouds', '02d'),
                ('Rain', '10d'),
                ('Drizzle', '09d'),
                ('Thunderstorm', '11d'),
                ('Snow', '13d'),
                ('Mist', '50d'),
            ]
            cond, icon = random.choice(mock_conditions)
            temp = random.randint(-5, 40)
            humidity = random.randint(20, 100)
            wind_speed = round(random.uniform(0, 15), 1)
            payload = {
                'city': city_name or 'Sample City',
                'temp': temp,
                'condition': cond,
                'humidity': humidity,
                'wind_speed': wind_speed,
                'icon': icon,
            }
            now = datetime.now()
            labels = [(now + timedelta(hours=i)).strftime('%H:%M') for i in range(6)]
            temps = [temp + random.randint(-3, 3) for _ in range(6)]
            return payload, labels, temps

        use_mock = bool(form.cleaned_data.get('mock')) or not bool(getattr(settings, 'WEATHER_API_KEY', ''))

        if use_mock:
            weather_data, hourly_labels, hourly_temps = build_mock(city)
        else:
            city_digest = sha256(city.casefold().encode('utf-8')).hexdigest()
            cache_key = f'weather:{city_digest}'
            weather_data = cache.get(cache_key)
            if not weather_data:
                try:
                    weather_data = fetch_weather_for_city(city)
                    cache.set(cache_key, weather_data, timeout=300)
                except RuntimeError as e:
                    error_message = str(e)
                except ValueError:
                    error_message = 'Could not find that city. Please try another.'
                except requests.HTTPError:
                    error_message = 'The weather service is unavailable. Please try again later.'
                except requests.RequestException:
                    error_message = 'Network error while contacting the weather service.'

    # derive theme from condition
    condition_text = (weather_data or {}).get('condition', '').lower()
    if 'rain' in condition_text or 'drizzle' in condition_text or 'thunder' in condition_text:
        theme = 'rainy'
    elif 'snow' in condition_text:
        theme = 'snowy'
    elif 'cloud' in condition_text or 'overcast' in condition_text or 'mist' in condition_text or 'fog' in condition_text:
        theme = 'cloudy'
    elif condition_text:
        theme = 'sunny'

    if form.has_error('city'):
        form.fields['city'].widget.attrs.update({
            'aria-invalid': 'true',
            'aria-describedby': 'city-errors',
        })

    context = {
        'form': form,
        'weather': weather_data,
        'use_mock': use_mock,
        'error': error_message,
        'theme': theme,
        'hourly_labels_json': json.dumps(hourly_labels),
        'hourly_temps_json': json.dumps(hourly_temps),
    }
    return render(request, 'weather/home.html', context)

# Create your views here.
