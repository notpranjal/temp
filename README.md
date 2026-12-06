## Simple Django Weather App

A minimal Django 4.x app that fetches current weather by city using OpenWeatherMap.

### Setup

1. Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Set your OpenWeather API key (PowerShell):

```powershell
$env:OPENWEATHER_API_KEY = "YOUR_API_KEY_HERE"
```

To persist it across sessions on Windows, add it to your user environment variables or set it in a `.env` loader of your choice.

4. Run migrations and start the server:

```bash
python manage.py migrate
python manage.py runserver
```

5. Open `http://127.0.0.1:8000/` and search for a city.

### Notes
- Caches each city result for 5 minutes using in-memory cache.
- Handles invalid city names, network errors, and missing API key.
- Basic CSS is included in `static/css/styles.css`.



Tip: pick a valid city name, for example "Chennai".

Made with Django.
