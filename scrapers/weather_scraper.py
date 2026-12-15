"""
RoamAI - Worldwide Weather Scraper

Fetches current weather and forecasts using Open-Meteo.
No API key required.
"""

import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"


def get_city_coordinates(city):
    """Find latitude and longitude for a city."""

    params = {
        "name": city,
        "count": 1,
        "language": "en",
        "format": "json"
    }

    try:
        response = requests.get(
            GEOCODING_URL,
            params=params,
            timeout=20
        )

        response.raise_for_status()
        results = response.json().get("results", [])

        if not results:
            return None

        location = results[0]

        return {
            "name": location.get("name"),
            "country": location.get("country"),
            "latitude": location.get("latitude"),
            "longitude": location.get("longitude")
        }

    except (requests.RequestException, ValueError) as error:
        print(f"Weather location error: {error}")
        return None


def get_weather(city):
    """
    Fetch current weather and a daily forecast for a city.
    """

    location = get_city_coordinates(city)

    if not location:
        return None

    params = {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "apparent_temperature,"
            "is_day,"
            "precipitation,"
            "weather_code,"
            "wind_speed_10m"
        ),
        "daily": (
            "weather_code,"
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_probability_max,"
            "sunrise,"
            "sunset"
        ),
        "timezone": "auto",
        "forecast_days": 7
    }

    try:
        response = requests.get(
            WEATHER_URL,
            params=params,
            timeout=20
        )

        response.raise_for_status()
        data = response.json()

        return {
            "location": location,
            "current_weather": data.get("current", {}),
            "daily_forecast": data.get("daily", {}),
            "units": {
                "temperature": data.get("current_units", {}),
                "daily": data.get("daily_units", {})
            },
            "source": "Open-Meteo"
        }

    except (requests.RequestException, ValueError) as error:
        print(f"Weather API error: {error}")
        return None


def get_weather_description(weather_code):
    """
    Convert WMO weather codes into readable descriptions.
    """

    descriptions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snowfall",
        73: "Moderate snowfall",
        75: "Heavy snowfall",
        80: "Rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        95: "Thunderstorm",
        96: "Thunderstorm with hail",
        99: "Severe thunderstorm with hail"
    }

    try:
        return descriptions.get(
            int(weather_code),
            "Weather information unavailable"
        )
    except (TypeError, ValueError):
        return "Weather information unavailable"