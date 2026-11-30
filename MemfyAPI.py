from dataclasses import dataclass
from platform import system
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
# @anto-cldl - IS.3 - Programmation Client-Serveur (Présentation API) | MemfyAPI.py
# >>> Documentation : anto-cldl.be/memfyapi
# >>> >>> Note : La documentation a été rédigée par IA en tant que complément, je ne l'avais pas rédigée parce que bah, j'en avais pas besoin.


def build_url(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}/{path.lstrip('/')}"


def print_result(title: str, data: object) -> None:
    AntoUtils.print_colored(f">>> [ {title} ]  <<<")
    print("")
    print(f"[Data] | {data}")
    print()


@dataclass
class MemfyClient:
    base_url: str
    bearer_token: str | None = None
    timeout: int = 15

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.bearer_token:
            headers["Authorization"] = f"Bearer {self.bearer_token}"
        return headers

    def get_json(self, path: str) -> dict | list:
        res = requests.get(build_url(self.base_url, path), headers=self._headers(), timeout=self.timeout)
        res.raise_for_status()
        return res.json()

    def post_json(self, path: str, payload: dict) -> dict | list:
        res = requests.post(
            build_url(self.base_url, path),
            json=payload,
            headers=self._headers(),
            timeout=self.timeout,
        )
        res.raise_for_status()
        return res.json()

    def stream_post(self, path: str, payload: dict):
        with requests.post(
            build_url(self.base_url, path),
            json=payload,
            headers=self._headers(),
            stream=True,
            timeout=self.timeout,
        ) as res:
            res.raise_for_status()
            for chunk in res.iter_content(chunk_size=None, decode_unicode=True):
                if chunk:
                    yield chunk


def ensure_auth(client: MemfyClient, username: str, email: str, password: str) -> dict:
    try:
        data = client.post_json("/auth/register", {"username": username, "email": email, "password": password})
    except requests.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 409:
            data = client.post_json("/auth/login", {"username": username, "password": password})
        else:
            raise
    if isinstance(data, dict) and data.get("token"):
        client.bearer_token = data["token"]
    return data


def main() -> None:
    client = MemfyClient(base_url="https://dab8-91-183-3-167.ngrok-free.app")

    AntoUtils.cls()

    print_result("Auth", ensure_auth(client, "anto_demo", "anto.demo@student.hel.be", "Password123!"))
    AntoUtils.print_separator(); print("\n")
    print_result("Health", client.get_json("/health"))
    AntoUtils.print_separator(); print("\n")
    print_result("Suggestions", client.get_json("/suggestions"))
    AntoUtils.print_separator(); print("\n")
    print_result("Me", client.get_json("/auth/me"))
    AntoUtils.print_separator(); print("\n")

    AntoUtils.print_colored(f">>> [ Réponse de Memfy ]  <<<")
    print("")
    for token in client.stream_post(
        "/chat",
        {"question": "Quelles sont les règles d'absence à la HEL ?", "session_id": "demo-memfy"},
    ):
        print(token, end="", flush=True)
    print()


if __name__ == "__main__":
    main()