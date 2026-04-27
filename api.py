import requests
from datetime import datetime, timedelta, timezone

BASE_URL = "https://api.weather.gov/points/"
HEADERS = {
    "User-Agent": "(myweatherapp.com, contact@myweatherapp.com)",
    "Accept": "application/geo+json",
}


def retrieve_location_data(lat=39.7456, lon=-97.0892):
    # consider retries and timeout in case there's some kind of error
    response = requests.get(BASE_URL+f"{lat},{lon}", headers=HEADERS)
    json_response = response.json()
    forecast_url = json_response.get("properties", {}).get("forecastHourly", {})
    forecast = requests.get(forecast_url, headers=HEADERS)
    json_forecast = forecast.json()

    temperature_records = [
        {
            "startTime": datetime.fromisoformat(temp["startTime"]).astimezone(timezone.utc),
            "endTime": datetime.fromisoformat(temp["endTime"]).astimezone(timezone.utc),
            "temperature": temp["temperature"]} for temp in json_forecast["properties"]["periods"]
            if within_72h_comp(datetime.fromisoformat(temp["endTime"]).astimezone(timezone.utc))
    ]
    return temperature_records


def within_72h_comp(endtime):
    now = datetime.now(timezone.utc) + timedelta(hours=72)
    return endtime <= now