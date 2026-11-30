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
# @anto-cldl - IS.3 - Programmation Client-Serveur (Présentation API) | JsonPlaceHolderAPI.py
# >>> Documentation : https://jsonplaceholder.typicode.com/#guide


def build_url(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}/{path.lstrip('/')}"


def print_result(title: str, data: object) -> None:
    AntoUtils.print_colored(f">>> [ {title} ]  <<<")
    print("")
    print(f"[Data] | {data}")
    print()


@dataclass
class PostsClient:
    base_url: str = "https://jsonplaceholder.typicode.com"
    timeout: int = 10

    def get_json(self, path: str, params: dict | None = None) -> dict | list:
        res = requests.get(build_url(self.base_url, path), params=params, timeout=self.timeout)
        res.raise_for_status()
        return res.json()

    def fetch_posts(self, limit: int = 5, user_id: int | None = None) -> list[dict]:
        params = {"userId": user_id} if user_id is not None else None
        posts = self.get_json("/posts", params=params)
        return posts[:limit] if isinstance(posts, list) else []


def format_post_preview(post: dict) -> dict:
    body_clean = " ".join(str(post.get("body", "")).splitlines())
    return {
        "id": post.get("id"),
        "user_id": post.get("userId"),
        "title": post.get("title"),
        "excerpt": f"{body_clean[:90]}..." if len(body_clean) > 90 else body_clean,
    }


def main() -> None:
    client = PostsClient()
    AntoUtils.cls()

    posts = client.fetch_posts(limit=5)
    previews = [format_post_preview(post) for post in posts]
    print_result("Posts Preview", previews)
    AntoUtils.print_separator(); print("\n")

    user_posts = [format_post_preview(post) for post in client.fetch_posts(limit=3, user_id=1)]
    print_result("User 1 Posts", user_posts)


if __name__ == "__main__":
    main()