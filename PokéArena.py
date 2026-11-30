from __future__ import annotations

import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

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
# @anto-cldl - IS.3 - Programmation Client-Serveur (Présentation API) | PokéArena.py
# >>> Documentation : https://pokeapi.co/v2


try:
    import AntoUtils
except ImportError:
    import os

    class AntoUtils:
        @staticmethod
        def cls() -> None:
            os.system("cls" if os.name == "nt" else "clear")

        @staticmethod
        def print_colored(text: str) -> None:
            print(f"\033[96m{text}\033[0m")

        @staticmethod
        def print_separator() -> None:
            print("-" * 60)

TEXT_DELAY = 0.45
BASE_LEVEL = 50
MAX_POKEMON_ID = 1025

PLAYER_POOL = ("pikachu", "charizard", "blastoise", "venusaur", "gengar", "snorlax", "lucario", "jolteon")
ENEMY_POOL = ("eevee", "machamp", "arcanine", "lapras", "scizor", "dragonite", "gyarados", "alakazam",
              "garchomp", "tyranitar", "metagross", "salamence", "togekiss", "gardevoir")

DIFFICULTIES = {
    "1": ("Facile", -5, 0.50),
    "2": ("Normal", 0, 0.25),
    "3": ("Difficile", +5, 0.05),
}

USE_COLOR = sys.stdout.isatty()

def color(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if USE_COLOR else text


def build_url(base_url: str, path: str) -> str:
    return f"{base_url.rstrip('/')}/{path.lstrip('/')}"


def print_result(title: str, data: object) -> None:
    AntoUtils.print_colored(f">>> [ {title} ]  <<<")
    print("")
    print(f"[Data] | {data}")
    print()


def say(message: str, delay: float = TEXT_DELAY) -> None:
    print(f"  {message}")
    if delay:
        time.sleep(delay)


def separator() -> None:
    AntoUtils.print_separator()
    print()


def hp_bar(hp: int, max_hp: int, width: int = 20) -> str:
    ratio = hp / max_hp if max_hp else 0
    filled = round(ratio * width)
    code = "92" if ratio > 0.5 else "93" if ratio > 0.2 else "91"
    bar = color("█" * filled, code) + "░" * (width - filled)
    return f"[{bar}] {hp:>3}/{max_hp}"


def ask_choice(prompt: str, valid: set[str]) -> str:
    while True:
        raw = input(prompt).strip().lower()
        if raw in valid:
            return raw
        print(f"  Choix invalide. Options : {', '.join(sorted(valid))}")


def ask_yes_no(prompt: str, default: bool = True) -> bool:
    suffix = "[O/n]" if default else "[o/N]"
    raw = input(f"{prompt} {suffix} : ").strip().lower()
    if not raw:
        return default
    return raw in ("o", "oui", "y", "yes")

@dataclass
class Move:
    name: str
    type: str
    power: int
    accuracy: int  # 0-100 ; 100 = ne rate jamais
    damage_class: str  # "physical" | "special"
    pp: int
    max_pp: int
    priority: int = 0
    recoil: bool = False  # utilisé pour Lutte


STRUGGLE_TEMPLATE = dict(name="Lutte", type="normal", power=50, accuracy=100,
                         damage_class="physical", pp=1, max_pp=1, priority=0, recoil=True)


@dataclass
class Fighter:
    name: str
    slug: str
    types: list[str]
    level: int
    max_hp: int
    hp: int
    attack: int
    defense: int
    sp_attack: int
    sp_defense: int
    speed: int
    moves: list[Move] = field(default_factory=list)
    potions: int = 2

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def heal(self, amount: int) -> int:
        before = self.hp
        self.hp = min(self.max_hp, self.hp + amount)
        return self.hp - before

    def restore(self, potions: int = 2) -> None:
        self.hp = self.max_hp
        self.potions = potions
        for move in self.moves:
            move.pp = move.max_pp

    def usable_moves(self) -> list[Move]:
        return [m for m in self.moves if m.pp > 0]


@dataclass
class Action:
    kind: str
    move: Move | None = None

    @property
    def priority(self) -> int:
        if self.kind == "potion":
            return 100
        return self.move.priority if self.move else 0

@dataclass
class PokeArenaClient:
    base_url: str = "https://pokeapi.co/api/v2"
    timeout: int = 10

    def __post_init__(self) -> None:
        self._cache: dict[str, dict | list] = {}
        self._session = requests.Session()
        retry = Retry(total=3, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504))
        self._session.mount("https://", HTTPAdapter(max_retries=retry, pool_maxsize=16))
        self._session.headers.update({"Accept": "application/json"})

    def get_json(self, path_or_url: str) -> dict | list:
        url = path_or_url if path_or_url.startswith("http") else build_url(self.base_url, path_or_url)
        if url in self._cache:
            return self._cache[url]
        res = self._session.get(url, timeout=self.timeout)
        res.raise_for_status()
        data = res.json()
        self._cache[url] = data
        return data

    def _safe_get(self, url: str) -> dict | None:
        try:
            data = self.get_json(url)
            return data if isinstance(data, dict) else None
        except requests.RequestException:
            return None

    @staticmethod
    def _fr_name(names: list[dict], fallback: str) -> str:
        for entry in names:
            if entry.get("language", {}).get("name") == "fr":
                return entry["name"]
        return fallback.replace("-", " ").title()

    def type_label(self, type_slug: str) -> str:
        data = self._safe_get(build_url(self.base_url, f"/type/{type_slug}"))
        return self._fr_name(data.get("names", []), type_slug) if data else type_slug.title()

    def type_multiplier(self, move_type: str, defender_types: list[str]) -> float:
        data = self._safe_get(build_url(self.base_url, f"/type/{move_type}"))
        if not data:
            return 1.0
        rel = data["damage_relations"]
        double = {t["name"] for t in rel["double_damage_to"]}
        half = {t["name"] for t in rel["half_damage_to"]}
        none = {t["name"] for t in rel["no_damage_to"]}
        mult = 1.0
        for t in defender_types:
            if t in none:
                mult *= 0.0
            elif t in double:
                mult *= 2.0
            elif t in half:
                mult *= 0.5
        return mult

    def _parse_move(self, data: dict) -> Move | None:
        power = data.get("power")
        if not power or power > 130:
            return None
        category = ((data.get("meta") or {}).get("category") or {}).get("name")
        if category not in (None, "damage"):  # on garde les attaques "simples"
            return None
        damage_class = data.get("damage_class", {}).get("name")
        if damage_class not in ("physical", "special"):
            return None
        pp = int(data.get("pp") or 10)
        return Move(
            name=self._fr_name(data.get("names", []), data["name"]),
            type=data["type"]["name"],
            power=int(power),
            accuracy=int(data.get("accuracy") or 100),
            damage_class=damage_class,
            pp=pp,
            max_pp=pp,
            priority=int(data.get("priority", 0)),
        )

    def pick_moves(self, payload: dict, types: list[str]) -> list[Move]:
        urls = [m["move"]["url"] for m in payload.get("moves", [])]
        random.shuffle(urls)
        with ThreadPoolExecutor(max_workers=8) as pool:
            raw = list(pool.map(self._safe_get, urls[:28]))
        candidates = [m for m in (self._parse_move(r) for r in raw if r) if m]

        chosen: list[Move] = []
        stab = [m for m in candidates if m.type in types]
        if stab:
            chosen.append(max(stab, key=lambda m: m.power * m.accuracy))
        for move in candidates:
            if len(chosen) >= 4:
                break
            if move not in chosen and move.type not in {c.type for c in chosen}:
                chosen.append(move)
        for move in candidates:
            if len(chosen) >= 4:
                break
            if move not in chosen:
                chosen.append(move)

        if not chosen:
            chosen.append(Move("Charge", "normal", 40, 100, "physical", 35, 35))
        return chosen

    def fetch_fighter(self, name_or_id: str | int, level: int = BASE_LEVEL, potions: int = 2) -> Fighter:
        slug = str(name_or_id).strip().lower()
        payload = self.get_json(f"/pokemon/{slug}")
        if not isinstance(payload, dict):
            raise ValueError(f"Payload invalide pour {slug}")

        stats = {e["stat"]["name"]: int(e["base_stat"]) for e in payload.get("stats", [])}
        types = [e["type"]["name"] for e in payload.get("types", [])]

        def stat(key: str) -> int:
            return (2 * stats.get(key, 50) + 31) * level // 100 + 5

        max_hp = (2 * stats.get("hp", 50) + 31) * level // 100 + level + 10

        display = str(payload.get("name", slug)).replace("-", " ").title()
        species_url = payload.get("species", {}).get("url")
        if species_url:
            species = self._safe_get(species_url)
            if species:
                display = self._fr_name(species.get("names", []), display)

        return Fighter(
            name=display,
            slug=str(payload.get("name", slug)),
            types=types,
            level=level,
            max_hp=max_hp,
            hp=max_hp,
            attack=stat("attack"),
            defense=stat("defense"),
            sp_attack=stat("special-attack"),
            sp_defense=stat("special-defense"),
            speed=stat("speed"),
            moves=self.pick_moves(payload, types),
            potions=potions,
        )

@dataclass
class DamageResult:
    damage: int
    critical: bool
    effectiveness: float


def compute_damage(attacker: Fighter, defender: Fighter, move: Move, effectiveness: float) -> DamageResult:
    if move.damage_class == "special":
        atk, dfn = attacker.sp_attack, defender.sp_defense
    else:
        atk, dfn = attacker.attack, defender.defense

    base = (((2 * attacker.level / 5 + 2) * move.power * (atk / max(1, dfn))) / 50) + 2
    critical = random.random() < 1 / 16
    stab = 1.5 if move.type in attacker.types else 1.0
    jitter = random.uniform(0.85, 1.0)

    damage = int(base * (1.5 if critical else 1.0) * stab * effectiveness * jitter)
    if effectiveness > 0:
        damage = max(1, damage)
    return DamageResult(damage, critical, effectiveness)


def expected_score(client: PokeArenaClient, attacker: Fighter, defender: Fighter, move: Move) -> float:
    """Score utilisé par l'IA : dégâts moyens attendus (sans aléatoire)."""
    eff = client.type_multiplier(move.type, defender.types)
    atk, dfn = ((attacker.sp_attack, defender.sp_defense) if move.damage_class == "special"
                else (attacker.attack, defender.defense))
    stab = 1.5 if move.type in attacker.types else 1.0
    return move.power * (move.accuracy / 100) * stab * eff * (atk / max(1, dfn))


def fighter_line(label: str, f: Fighter) -> str:
    types = "/".join(t.title() for t in f.types)
    return f"{label:<6} {f.name} Niv.{f.level} ({types})\n         {hp_bar(f.hp, f.max_hp)}   Potions : {f.potions}"

def prompt_fighter_choice(client: PokeArenaClient) -> Fighter:
    print_result("Sélection", ", ".join(PLAYER_POOL))
    print("  (nom anglais, ID, 'a' = aléatoire parmi tous les Pokémon, Entrée = aléatoire dans la liste)\n")
    while True:
        choice = input("Choisis ton Pokémon : ").strip().lower()
        if choice == "a":
            target: str | int = random.randint(1, MAX_POKEMON_ID)
        else:
            target = choice if choice else random.choice(PLAYER_POOL)
        try:
            print("  Chargement…")
            return client.fetch_fighter(target, level=BASE_LEVEL, potions=2)
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else "?"
            msg = "Pokémon introuvable" if status == 404 else f"Erreur HTTP {status}"
            print_result("Erreur", f"{msg} : '{target}'")
        except requests.RequestException as exc:
            print_result("Erreur réseau", f"Impossible de charger '{target}' : {exc}")


def choose_player_action(client: PokeArenaClient, player: Fighter, enemy: Fighter) -> Action:
    usable = player.usable_moves()
    if not usable:
        say("Plus de PP ! Ton Pokémon utilise Lutte…")
        return Action("move", Move(**STRUGGLE_TEMPLATE))

    print("  Actions :")
    for i, move in enumerate(player.moves, start=1):
        eff = client.type_multiplier(move.type, enemy.types)
        hint = (color("  ▲ super efficace", "92") if eff > 1 else
                color("  ▼ peu efficace", "93") if 0 < eff < 1 else
                color("  ✖ aucun effet", "91") if eff == 0 else "")
        stab = "★" if move.type in player.types else " "
        cls = "Spé" if move.damage_class == "special" else "Phy"
        status = "" if move.pp > 0 else color(" (épuisée)", "91")
        print(f"   [{i}] {stab} {move.name:<18} {client.type_label(move.type):<10} {cls}  "
              f"Puiss {move.power:<3} Préc {move.accuracy:>3}%  PP {move.pp}/{move.max_pp}{status}{hint}")
    print(f"   [P] Potion (+{player.max_hp // 2} PV) x{player.potions}      [F] Abandonner\n")

    valid = {str(i) for i, m in enumerate(player.moves, start=1) if m.pp > 0} | {"f"}
    if player.potions > 0 and player.hp < player.max_hp:
        valid.add("p")

    while True:
        raw = ask_choice("Ton choix : ", valid | {"p"})
        if raw == "p" and "p" not in valid:
            print("  Impossible : plus de potion ou PV déjà au maximum.")
            continue
        break

    if raw == "f":
        return Action("forfeit")
    if raw == "p":
        return Action("potion")
    return Action("move", player.moves[int(raw) - 1])


def choose_enemy_action(client: PokeArenaClient, enemy: Fighter, player: Fighter, random_chance: float) -> Action:
    if enemy.potions > 0 and enemy.hp < enemy.max_hp * 0.3 and random.random() < 0.6:
        return Action("potion")
    usable = enemy.usable_moves()
    if not usable:
        return Action("move", Move(**STRUGGLE_TEMPLATE))
    if random.random() < random_chance:
        return Action("move", random.choice(usable))
    return Action("move", max(usable, key=lambda m: expected_score(client, enemy, player, m)))

def perform_action(client: PokeArenaClient, actor: Fighter, target: Fighter, action: Action) -> None:
    if action.kind == "potion":
        actor.potions -= 1
        healed = actor.heal(actor.max_hp // 2)
        say(color(f"{actor.name} utilise une potion et récupère {healed} PV !", "92"))
        return

    move = action.move
    assert move is not None
    if not move.recoil:
        move.pp -= 1

    say(f"{actor.name} utilise {color(move.name, '1')} !")

    if random.random() * 100 >= move.accuracy:
        say(color(f"{actor.name} rate son attaque !", "90"))
        return

    eff = 1.0 if move.recoil else client.type_multiplier(move.type, target.types)
    result = compute_damage(actor, target, move, eff)

    if eff == 0:
        say(f"Ça n'affecte pas {target.name}…")
        return

    target.hp = max(0, target.hp - result.damage)
    if result.critical:
        say(color("Coup critique !", "93"), delay=0.2)
    if eff > 1:
        say(color("C'est super efficace !", "92"), delay=0.2)
    elif eff < 1:
        say(color("Ce n'est pas très efficace…", "93"), delay=0.2)
    say(f"{target.name} perd {result.damage} PV.")

    if move.recoil and actor.alive:
        recoil = max(1, actor.max_hp // 4)
        actor.hp = max(0, actor.hp - recoil)
        say(f"{actor.name} se blesse et perd {recoil} PV.")


def run_battle(client: PokeArenaClient, player: Fighter, enemy: Fighter, ai_random_chance: float) -> str:
    """Retourne 'win', 'lose' ou 'forfeit'."""
    turn = 1
    while player.alive and enemy.alive:
        AntoUtils.print_colored(f">>> [ Tour {turn} ] <<<\n")
        print(fighter_line("Toi", player))
        print()
        print(fighter_line("Rival", enemy))
        print()

        player_action = choose_player_action(client, player, enemy)
        if player_action.kind == "forfeit":
            return "forfeit"
        enemy_action = choose_enemy_action(client, enemy, player, ai_random_chance)

        queue = [(player, enemy, player_action), (enemy, player, enemy_action)]
        queue.sort(key=lambda t: (-t[2].priority, -t[0].speed, random.random()))

        print()
        for actor, target, action in queue:
            if not (player.alive and enemy.alive):
                break
            perform_action(client, actor, target, action)

        separator()
        turn += 1

    return "win" if player.alive else "lose"



def choose_difficulty() -> tuple[str, int, float]:
    print_result("Difficulté", "[1] Facile   [2] Normal   [3] Difficile")
    key = ask_choice("Difficulté [1/2/3] : ", set(DIFFICULTIES))
    return DIFFICULTIES[key]


def load_enemy(client: PokeArenaClient, level: int) -> Fighter:
    for _ in range(5):
        try:
            return client.fetch_fighter(random.choice(ENEMY_POOL), level=level, potions=1)
        except requests.RequestException:
            continue
    raise RuntimeError("Impossible de charger un adversaire (réseau ?).")


def main() -> None:
    client = PokeArenaClient()
    AntoUtils.cls()
    AntoUtils.print_colored(">>> [ POKÉ ARENA ] <<<\n")

    diff_label, level_offset, ai_random = choose_difficulty()
    separator()

    player = prompt_fighter_choice(client)
    separator()

    streak = 0
    best_streak = 0

    while True:
        enemy_level = max(5, BASE_LEVEL + level_offset + streak * 2)
        try:
            enemy = load_enemy(client, enemy_level)
        except RuntimeError as exc:
            print_result("Erreur", str(exc))
            return

        print_result(f"Duel #{streak + 1} ({diff_label})",
                     {"toi": f"{player.name} Niv.{player.level}", "adversaire": f"{enemy.name} Niv.{enemy.level}"})
        separator()

        outcome = run_battle(client, player, enemy, ai_random)

        if outcome == "win":
            streak += 1
            best_streak = max(best_streak, streak)
            print_result("Victoire", f"{player.name} a battu {enemy.name} ! Série en cours : {streak}")
            player.restore()
            if ask_yes_no("Combat suivant ?"):
                separator()
                continue
        else:
            msg = "Tu as abandonné." if outcome == "forfeit" else f"{player.name} est K.O. !"
            print_result("Défaite", f"{msg} Série finale : {streak}")

        print_result("Bilan", {"meilleure série": best_streak})
        if not ask_yes_no("Rejouer avec un nouveau Pokémon ?"):
            break
        streak = 0
        separator()
        player = prompt_fighter_choice(client)
        separator()

    print("\n  Merci d'avoir joué !")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n\n  À bientôt !")