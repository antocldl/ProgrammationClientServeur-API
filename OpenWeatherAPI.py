from dataclasses import dataclass
import os
import AntoUtils
import requests

#          /$$$$$$                           /$$                                 /$$       /$$ /$$
#        /$$$__  $$$                        | $$                                | $$      | $$| $$
#       /$$_/  \_  $$   /$$$$$$  /$$$$$$$  /$$$$$$    /$$$$$$           /$$$$$$$| $$  /$$$$$$$| $$
#      /$$/ /$$$$$  $$ |____  $$| $$__  $$|_  $$_/   /$$__  $$ /$$$$$$ /$$_____/| $$ /$$__  $$| $$
#     | $$ /$$  $$| $$  /$$$$$$$| $$  \ $$  | $$    | $$  \ $$|______/| $$      | $$| $$  | $$| $$
#     | $$| $$\ $$| $$ /$$__  $$| $$  | $$  | $$ /$$| $$  | $$        | $$      | $$| $$  | $$| $$
#     | $$|  $$$$$$$$/|  $$$$$$$| $$  | $$  |  $$$$/|  $$$$$$/        |  $$$$$$$| $$|  $$$$$$$| $$
#     |  $$\________/  \_______/|__/  |__/   \___/   \______/          \_______/|__/ \_______/|__/
#      \  $$$   /$$$
#       \_  $$$$$$_/
#         \______/
#
# @anto-cldl - IS.3 - Programmation Client-Serveur (Présentation API) | OpenWeatherAPI.py
# >>> Documentation : https://openweathermap.org/api/one-call-4?collection=one_call_api


def build_url(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}/{path.lstrip('/')}"


def print_result(title: str, data: object) -> None:
    AntoUtils.print_colored(f">>> [ {title} ]  <<<")
    print("")
    print(f"[Data] | {data}")
    print()


@dataclass
class WeatherClient:
    api_key: str
    base_url: str = "https://api.openweathermap.org/data/2.5"
    units: str = "metric"
    lang: str = "fr"
    timeout: int = 10

    def get_json(self, path: str, params: dict | None = None) -> dict | list:
        query = {"appid": self.api_key, "units": self.units, "lang": self.lang}
        if params:
            query.update(params)
        res = requests.get(build_url(self.base_url, path), params=query, timeout=self.timeout)
        res.raise_for_status()
        return res.json()

    def fetch_weather_by_city(self, city: str) -> dict:
        data = self.get_json("/weather", params={"q": city})
        return data if isinstance(data, dict) else {}


def format_weather_summary(payload: dict) -> dict:
    main_block = payload.get("main") or {}
    weather_list = payload.get("weather") or []
    wind_block = payload.get("wind") or {}
    sys_block = payload.get("sys") or {}
    description = weather_list[0].get("description") if weather_list else None
    return {
        "city": payload.get("name"),
        "country": sys_block.get("country"),
        "description": description,
        "temp_c": main_block.get("temp"),
        "feels_like_c": main_block.get("feels_like"),
        "humidity_pct": main_block.get("humidity"),
        "wind_ms": wind_block.get("speed"),
    }


def main() -> None:
    api_key = "3ad9cc2703e46e2562fa8aca6cf69eb7"
    AntoUtils.cls()

    if not api_key:
        print_result("Erreur Config", "OPENWEATHER_API_KEY manquante dans l'environnement.")
        return

    looking_for = "LONDON,GB"

    client = WeatherClient(api_key=api_key)
    raw = client.fetch_weather_by_city(looking_for)
    print_result(f"Météo {looking_for}", format_weather_summary(raw))
    AntoUtils.print_separator(); print("\n")


if __name__ == "__main__":
    main()