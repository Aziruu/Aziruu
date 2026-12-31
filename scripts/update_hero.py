import html
import json
import os
import re
import sys
import urllib.request

USERNAME = os.environ.get("GH_USERNAME", "Aziruu")
TOKEN = os.environ.get("GH_TOKEN", "").strip()
HERO_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "hero.svg")

# Weather coordinates (Cianjur, West Java — displayed as "INDONESIA" on the card)
WEATHER_LAT = -6.8168
WEATHER_LON = 107.1425

# Rich Pop-Art mini vector art weather scenes (inside 220x47 sky canvas: y=21..68)
WEATHER_SCENES = {
    "clear_day": (
        '<rect x="0" y="21" width="220" height="47" fill="#c9e9ff"/>'
        '<path d="M0 57 Q45 48 95 57 T220 55 L220 68 L0 68 Z" fill="#a8dcff"/>'
        '<circle cx="42" cy="44" r="13" fill="#ffe07d" stroke="#24202a" stroke-width="2.2"/>'
        '<g stroke="#f5b82e" stroke-width="2" stroke-linecap="round">'
        '<line x1="42" y1="25" x2="42" y2="28"/><line x1="42" y1="60" x2="42" y2="63"/>'
        '<line x1="23" y1="44" x2="26" y2="44"/><line x1="58" y1="44" x2="61" y2="44"/>'
        '<line x1="29" y1="31" x2="31" y2="33"/><line x1="53" y1="55" x2="55" y2="57"/>'
        '<line x1="55" y1="31" x2="53" y2="33"/><line x1="31" y1="55" x2="29" y2="57"/>'
        "</g>"
        '<g class="cdrift">'
        '<path d="M78 58H116C120 58 123 55.2 123 51.8C123 48.6 120.4 46 117.2 45.8'
        'C116 42 112.5 39.2 108.2 39.2C103.2 39.2 99 43 98.8 47.8'
        'C95.4 48.2 93 50.8 93 54C93 56.2 94.8 58 97 58Z" fill="#ffffff" stroke="#24202a" stroke-width="1.8" stroke-linejoin="round"/>'
        "</g>"
    ),
    "clear_night": (
        '<rect x="0" y="21" width="220" height="47" fill="#d9d6ff"/>'
        '<path d="M0 58 Q55 50 115 58 T220 56 L220 68 L0 68 Z" fill="#c3bef5"/>'
        '<path d="M51 49C43 49 36.5 42.6 36.5 34.8C36.5 31.6 37.6 28.7 39.4 26.4'
        'C31.2 27.3 25 34.2 25 42.5C25 51.5 32.3 58.8 41.4 58.8C48.2 58.8 54 54.7 56.5 48.8'
        'C54.8 49 53 49 51 49Z" fill="#ffe07d" stroke="#24202a" stroke-width="2.2" stroke-linejoin="round"/>'
        '<polygon class="stw" points="82,30 84,35 89,37 84,39 82,44 80,39 75,37 80,35" fill="#ffe07d" stroke="#24202a" stroke-width="1.3"/>'
        '<circle class="stw" cx="106" cy="48" r="2.6" fill="#ffffff" stroke="#24202a" stroke-width="1.2"/>'
        '<circle cx="67" cy="54" r="2" fill="#ffbfd3" stroke="#24202a" stroke-width="1"/>'
    ),
    "partly_day": (
        '<rect x="0" y="21" width="220" height="47" fill="#d2edff"/>'
        '<path d="M0 58 Q60 50 120 58 T220 56 L220 68 L0 68 Z" fill="#b6e0ff"/>'
        '<circle cx="88" cy="36" r="11" fill="#ffe07d" stroke="#24202a" stroke-width="2"/>'
        '<g class="cdrift">'
        '<path d="M22 59H92C98.5 59 104 54.2 104 48.2C104 42.6 99.5 38 93.8 37.6'
        'C91.8 31.2 85.8 26.8 78.6 26.8C70.2 26.8 63.2 33.4 63 41.6'
        'C57.2 42.2 53 46.8 53 52.2C53 56 56 59 59.8 59Z" fill="#ffffff" stroke="#24202a" stroke-width="2.2" stroke-linejoin="round"/>'
        '<path d="M16 61H56C60.5 61 64 57.8 64 53.8C64 50 61 47 57.2 46.8'
        'C55.8 42.5 51.8 39.5 47 39.5C41.5 39.5 37 43.8 36.8 49.2'
        'C33 49.6 30 52.6 30 56.2C30 58.8 32 61 34.5 61Z" fill="#eef7ff" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
        "</g>"
    ),
    "cloudy_night": (
        '<rect x="0" y="21" width="220" height="47" fill="#dfdcfc"/>'
        '<path d="M0 58 Q60 50 120 58 T220 56 L220 68 L0 68 Z" fill="#cbc7f5"/>'
        '<path d="M98 37C93.5 37 89.8 33.4 89.8 29C89.8 27.3 90.4 25.8 91.3 24.5'
        'C86.5 25 82.8 29 82.8 33.8C82.8 39 87 43.2 92.2 43.2C96.2 43.2 99.6 40.8 101 37.3'
        'C100 37.1 99 37 98 37Z" fill="#ffe07d" stroke="#24202a" stroke-width="1.8" stroke-linejoin="round"/>'
        '<polygon class="stw" points="24,28 25.8,32.2 30,34 25.8,35.8 24,40 22.2,35.8 18,34 22.2,32.2" fill="#ffe07d" stroke="#24202a" stroke-width="1.2"/>'
        '<circle class="stw" cx="118" cy="31" r="2.2" fill="#ffffff" stroke="#24202a" stroke-width="1.1"/>'
        '<g class="cdrift">'
        '<path d="M28 60H100C106.5 60 111.5 55.4 111.5 49.6C111.5 44.2 107.2 39.8 101.6 39.4'
        'C99.6 33.2 93.8 29 86.8 29C78.6 29 72 35.4 71.8 43.2'
        'C66.2 43.8 62 48.2 62 53.5C62 57.1 65 60 68.8 60Z" fill="#ffffff" stroke="#24202a" stroke-width="2.2" stroke-linejoin="round"/>'
        '<path d="M18 62H60C64.5 62 68 58.8 68 54.8C68 51.2 65 48.2 61.2 48'
        'C59.8 43.8 55.8 41 51 41C45.5 41 41 45.2 40.8 50.4'
        'C37 50.8 34 53.8 34 57.2C34 59.8 36 62 38.5 62Z" fill="#eef6ff" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
        "</g>"
    ),
    "cloudy_day": (
        '<rect x="0" y="21" width="220" height="47" fill="#d9eeff"/>'
        '<path d="M0 58 Q60 50 120 58 T220 56 L220 68 L0 68 Z" fill="#c0e2ff"/>'
        '<g class="cdrift">'
        '<path d="M28 59H102C108.5 59 113.5 54.4 113.5 48.6C113.5 43.2 109.2 38.8 103.6 38.4'
        'C101.6 32.2 95.8 28 88.8 28C80.6 28 74 34.4 73.8 42.2'
        'C68.2 42.8 64 47.2 64 52.5C64 56.1 67 59 70.8 59Z" fill="#ffffff" stroke="#24202a" stroke-width="2.2" stroke-linejoin="round"/>'
        '<path d="M18 61H60C64.5 61 68 57.8 68 53.8C68 50.2 65 47.2 61.2 47'
        'C59.8 42.8 55.8 40 51 40C45.5 40 41 44.2 40.8 49.4'
        'C37 49.8 34 52.8 34 56.2C34 58.8 36 61 38.5 61Z" fill="#f0f8ff" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
        "</g>"
    ),
    "rain": (
        '<rect x="0" y="21" width="220" height="47" fill="#cfe6ff"/>'
        '<g stroke="#3d95cf" stroke-width="2.2" stroke-linecap="round">'
        '<line class="rdrop1" x1="36" y1="53" x2="32" y2="62"/>'
        '<line class="rdrop2" x1="56" y1="53" x2="52" y2="62"/>'
        '<line class="rdrop3" x1="76" y1="53" x2="72" y2="62"/>'
        '<line class="rdrop1" x1="96" y1="53" x2="92" y2="62"/>'
        "</g>"
        '<g class="cdrift">'
        '<path d="M24 51H104C110 51 115 46.8 115 41.5C115 36.6 111 32.6 105.8 32.2'
        'C104 26.8 98.8 23 92.5 23C85 23 79 28.8 78.8 36'
        'C73.6 36.5 69.8 40.5 69.8 45.2C69.8 48.5 72.5 51 75.8 51Z" fill="#b9dcff" stroke="#24202a" stroke-width="2.2" stroke-linejoin="round"/>'
        '<path d="M18 52H68C72.8 52 76.5 48.5 76.5 44.2C76.5 40.2 73.2 37 69.2 36.8'
        'C67.6 32.2 63.4 29 58.2 29C52.2 29 47.4 33.6 47.2 39.4'
        'C43 39.8 39.8 43 39.8 46.8C39.8 49.7 42 52 44.8 52Z" fill="#eef7ff" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
        "</g>"
    ),
    "storm": (
        '<rect x="0" y="21" width="220" height="47" fill="#d3d1f0"/>'
        '<g stroke="#53a8e8" stroke-width="2" stroke-linecap="round">'
        '<line class="rdrop1" x1="34" y1="53" x2="30" y2="62"/>'
        '<line class="rdrop2" x1="94" y1="53" x2="90" y2="62"/>'
        "</g>"
        '<polygon points="68,46 58,58 65,58 62,67 76,54 69,54" fill="#ffe07d" stroke="#24202a" stroke-width="1.6" stroke-linejoin="round"/>'
        '<g class="cdrift">'
        '<path d="M22 50H104C110 50 115 45.8 115 40.5C115 35.6 111 31.6 105.8 31.2'
        'C104 25.8 98.8 22 92.5 22C85 22 79 27.8 78.8 35'
        'C73.6 35.5 69.8 39.5 69.8 44.2C69.8 47.5 72.5 50 75.8 50Z" fill="#c7cde0" stroke="#24202a" stroke-width="2.2" stroke-linejoin="round"/>'
        "</g>"
    ),
    "fog": (
        '<rect x="0" y="21" width="220" height="47" fill="#e8f1f8"/>'
        '<g class="cdrift">'
        '<path d="M26 48H98C103.5 48 108 44 108 39C108 34.4 104.2 30.8 99.4 30.4'
        'C97.8 25.8 93 22.5 87.4 22.5C80.8 22.5 75.4 27.6 75.2 34'
        'C70.6 34.5 67 38 67 42.4C67 45.5 69.5 48 72.6 48Z" fill="#ffffff" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
        "</g>"
        '<line x1="22" y1="54" x2="112" y2="54" stroke="#9eb8d0" stroke-width="2.6" stroke-linecap="round"/>'
        '<line x1="34" y1="61" x2="100" y2="61" stroke="#b8cde0" stroke-width="2.6" stroke-linecap="round"/>'
    ),
}


def wmo_scene(code: int, is_day: bool):
    phase = "DAY" if is_day else "NIGHT"
    if code == 0:
        return ("clear_day" if is_day else "clear_night"), "Clear", phase
    if code in (1, 2):
        return ("partly_day" if is_day else "cloudy_night"), ("Partly" if is_day else "Cloudy"), phase
    if code == 3:
        return ("cloudy_day" if is_day else "cloudy_night"), "Cloudy", phase
    if code in (45, 48):
        return "fog", "Foggy", phase
    if code in (51, 53, 55, 56, 57):
        return "rain", "Drizzle", phase
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return "rain", "Rainy", phase
    if code in (95, 96, 99):
        return "storm", "Storm", phase
    return ("cloudy_day" if is_day else "cloudy_night"), "Cloudy", phase


def fetch_weather():
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={WEATHER_LAT}&longitude={WEATHER_LON}"
        f"&current=temperature_2m,weather_code,is_day&timezone=Asia%2FJakarta"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "aziruu-profile-updater"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    cur = data.get("current") or {}
    temp = round(float(cur.get("temperature_2m", 24)))
    code = int(cur.get("weather_code", 0))
    is_day = bool(cur.get("is_day", 1))
    scene_key, label, phase = wmo_scene(code, is_day)
    return f"{temp}°C", label, phase, WEATHER_SCENES[scene_key]


def graphql_fetch(username: str, token: str):
    query = """
    query($login: String!) {
      user(login: $login) {
        bio
        status {
          message
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "aziruu-profile-updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    user = (data.get("data") or {}).get("user") or {}
    bio = (user.get("bio") or "").strip()
    status = ((user.get("status") or {}).get("message") or "").strip()
    return bio, status


def rest_fetch_bio(username: str, token: str):
    headers = {"User-Agent": "aziruu-profile-updater"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"https://api.github.com/users/{username}", headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return (data.get("bio") or "").strip()


def truncate(text: str, max_len: int) -> str:
    text = " ".join(text.split())
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def replace_svg_text(svg: str, element_id: str, new_text: str) -> str:
    escaped = html.escape(new_text, quote=False)
    pattern = rf'(<(?:text|tspan)\b[^>]*\bid="{re.escape(element_id)}"[^>]*>)(.*?)(</(?:text|tspan)>)'
    updated, count = re.subn(pattern, rf"\g<1>{escaped}\g<3>", svg, count=1, flags=re.DOTALL)
    if count == 0:
        raise RuntimeError(f'Element id="{element_id}" not found in {HERO_PATH}')
    return updated


def replace_weather_scene(svg: str, inner_svg: str) -> str:
    pattern = r"(<!-- WEATHER_SCENE_START -->)(.*?)(<!-- WEATHER_SCENE_END -->)"
    updated, count = re.subn(
        pattern,
        lambda m: f"{m.group(1)}\n        {inner_svg}\n        {m.group(3)}",
        svg,
        count=1,
        flags=re.DOTALL,
    )
    if count == 0:
        raise RuntimeError(f"WEATHER_SCENE markers not found in {HERO_PATH}")
    return updated


def main():
    bio, status = "", ""
    if TOKEN:
        try:
            bio, status = graphql_fetch(USERNAME, TOKEN)
        except Exception as exc:
            print(f"GraphQL fetch warning: {exc}", file=sys.stderr)

    if not bio:
        try:
            bio = rest_fetch_bio(USERNAME, TOKEN)
        except Exception as exc:
            print(f"REST fetch warning: {exc}", file=sys.stderr)

    with open(HERO_PATH, "r", encoding="utf-8") as f:
        original_svg = f.read()

    updated_svg = original_svg
    if bio:
        formatted_bio = f"“{truncate(bio, 72)}”"
        updated_svg = replace_svg_text(updated_svg, "bio-text", formatted_bio)
        print(f"Synced bio: {formatted_bio}")

    if status:
        formatted_status = truncate(status, 26)
        updated_svg = replace_svg_text(updated_svg, "status-text", formatted_status)
        print(f"Synced status: {formatted_status}")

    try:
        temp_str, cond_str, phase_str, scene_svg = fetch_weather()
        updated_svg = replace_svg_text(updated_svg, "weather-temp", temp_str)
        updated_svg = replace_svg_text(updated_svg, "weather-cond", cond_str)
        updated_svg = replace_svg_text(updated_svg, "weather-phase", phase_str)
        updated_svg = replace_weather_scene(updated_svg, scene_svg)
        print(f"Synced weather scene: {phase_str} | {temp_str} {cond_str}")
    except Exception as exc:
        print(f"Weather fetch warning: {exc}", file=sys.stderr)

    if updated_svg != original_svg:
        with open(HERO_PATH, "w", encoding="utf-8") as f:
            f.write(updated_svg)
        print("Updated assets/hero.svg")
    else:
        print("No changes to assets/hero.svg")


if __name__ == "__main__":
    main()
