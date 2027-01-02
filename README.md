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

3. Skip this step to try the app with sample data. For live weather, set your OpenWeather API key in PowerShell.

```powershell
$env:OPENWEATHER_API_KEY = "YOUR_API_KEY_HERE"
```

To persist it across sessions on Windows, add it to your user environment variables or set it in a `.env` loader of your choice.

4. Run migrations and start the server:

```bash
python manage.py migrate
python manage.py runserver
```

5. Open [the app](http://127.0.0.1:8000/), enter a city such as Chennai, and click **Get Weather**.

### Try sample weather

Without an API key, the app automatically shows **Sample weather data** and a chart of simulated temperatures. If you already have a key, select **Use sample data** before clicking **Get Weather** to try the same demo without calling OpenWeatherMap.

### Notes
- Caches live weather for each city in memory for 5 minutes.
- Handles invalid city names and network errors.
- Basic CSS is included in `static/css/styles.css`.

Made with Django.
