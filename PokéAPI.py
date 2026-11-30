from dataclasses import dataclass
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
# @anto-cldl - IS.3 - Programmation Client-Serveur (Présentation API) | PokéAPI.py
# >>> Documentation : https://pokeapi.co/v2


def build_url(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}/{path.lstrip('/')}"


def print_result(title: str, data: object) -> None:
    AntoUtils.print_colored(f">>> [ {title} ]  <<<")
    print("")
    print(f"[Data] | {data}")
    print()


@dataclass
class PokeApiClient:
    base_url: str = "https://pokeapi.co/api/v2"
    timeout: int = 10

    def get_json(self, path: str) -> dict | list:
        res = requests.get(
            build_url(self.base_url, path),
            headers={"Accept": "application/json"},
            timeout=self.timeout,
        )
        res.raise_for_status()
        return res.json()

    def fetch_pokemon_raw(self, name_or_id: str | int) -> dict:
        slug = str(name_or_id).strip().lower()
        data = self.get_json(f"/pokemon/{slug}")
        return data if isinstance(data, dict) else {}


def format_pokemon_summary(payload: dict) -> dict:
    types = [entry["type"]["name"] for entry in payload.get("types", [])]
    stats = {entry["stat"]["name"]: entry["base_stat"] for entry in payload.get("stats", [])}
    return {
        "id": payload.get("id"),
        "name": payload.get("name"),
        "types": types,
        "height_dm": payload.get("height"),
        "weight_hg": payload.get("weight"),
        "stats": stats,
    }


def main() -> None:
    client = PokeApiClient()
    AntoUtils.cls()

    for target in ("pikachu", "charizard"):
        summary = format_pokemon_summary(client.fetch_pokemon_raw(target))
        print_result(f"Pokémon : {summary.get('name', target)}", summary)
        AntoUtils.print_separator(); print("\n")


if __name__ == "__main__":
    main()