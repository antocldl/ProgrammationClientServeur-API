import ctypes
import os
import shutil
import subprocess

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
# @anto-cldl - IS.3 - Programmation Client-Serveur (Présentation API) | AntoGraphicalUtils.py


def _get_windows_console_width() -> int | None:
    if os.name != "nt":
        return None
    try:
        handle = ctypes.windll.kernel32.GetStdHandle(-11)
        info = ctypes.create_string_buffer(22)
        if ctypes.windll.kernel32.GetConsoleScreenBufferInfo(handle, info):
            left = int.from_bytes(info.raw[10:12], "little", signed=True)
            right = int.from_bytes(info.raw[14:16], "little", signed=True)
            width = right - left + 1
            return width if width > 0 else None
    except Exception:
        return None
    return None


def get_terminal_width(
    default: int = 80,
    max_width: int | None = None,
    margin: int = 1,
) -> int:
    columns = shutil.get_terminal_size(fallback=(0, 24)).columns
    if columns <= 0:
        columns = _get_windows_console_width() or default

    usable = max(20, columns - max(0, margin))
    if max_width is not None:
        usable = min(usable, max_width)
    return usable


def _build_separator_line(width: int, glyph: str, label: str) -> str:
    if not label:
        return glyph * width

    text = f" {label.strip()} "
    if len(text) >= width:
        return text.strip()[:width]

    remaining = width - len(text)
    left = remaining // 2
    right = remaining - left
    return f"{glyph * left}{text}{glyph * right}"


def print_separator(
    char: str = "─",
    label: str = "",
    default_width: int = 80,
    max_width: int | None = None,
    margin: int = 1,
    padding_lines: int = 1,
) -> None:
    width = get_terminal_width(default=default_width, max_width=max_width, margin=margin)
    glyph = char[:1] or "─"
    line = _build_separator_line(width, glyph, label)
    pad = "\n" * max(0, padding_lines)
    print(f"{pad}{line}{pad}", end="")

def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    cleaned = hex_color.lstrip("#")
    return tuple(int(cleaned[i : i + 2], 16) for i in (0, 2, 4))


def color_text(text: str, hex_color: str = "#fcfe4d", reset: bool = True) -> str:
    r, g, b = hex_to_rgb(hex_color)
    seq = f"\033[38;2;{r};{g};{b}m{text}"
    return f"{seq}\033[0m" if reset else seq


def print_colored(text: str, hex_color: str = "#fcfe4d") -> None:
    print(color_text(text, hex_color=hex_color))


def cls(use_ansi: bool = False) -> None:
    if use_ansi:
        print("\033[2J\033[H", end="", flush=True)
        return

    command = ["cmd", "/c", "cls"] if os.name == "nt" else ["clear"]
    subprocess.run(command, check=False)