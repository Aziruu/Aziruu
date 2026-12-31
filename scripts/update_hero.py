import datetime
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

# Crisp custom Pop-Art SVG weather icons (36x28 view area)
WEATHER_ICONS = {
    "sun": (
        '<circle cx="18" cy="14" r="6.5" fill="#ffe07d" stroke="#24202a" stroke-width="2"/>'
        '<g stroke="#ffe07d" stroke-width="2" stroke-linecap="round">'
        '<line x1="18" y1="2.5" x2="18" y2="5"/><line x1="18" y1="23" x2="18" y2="25.5"/>'
        '<line x1="6.5" y1="14" x2="9" y2="14"/><line x1="27" y1="14" x2="29.5" y2="14"/>'
        '<line x1="9.8" y1="5.8" x2="11.6" y2="7.6"/><line x1="24.4" y1="20.4" x2="26.2" y2="22.2"/>'
        '<line x1="26.2" y1="5.8" x2="24.4" y2="7.6"/><line x1="11.6" y1="20.4" x2="9.8" y2="22.2"/>'
        "</g>"
    ),
    "moon": (
        '<path d="M23.5 17.5C19.5 17.5 16.2 14.2 16.2 10.2C16.2 8.4 16.9 6.7 18 5.4'
        'C13.4 5.8 9.8 9.6 9.8 14.3C9.8 19.3 13.8 23.3 18.8 23.3C22.4 23.3 25.5 21.1 26.9 18'
        'C25.8 17.7 24.7 17.5 23.5 17.5Z" fill="#ffe07d" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
        '<circle cx="25.5" cy="8.5" r="1.5" fill="#b9dcff"/>'
    ),
    "partly": (
        '<circle cx="24" cy="9.5" r="5" fill="#ffe07d" stroke="#24202a" stroke-width="1.8"/>'
        '<path d="M8 23H24C27 23 29.5 20.8 29.5 18C29.5 15.4 27.4 13.2 24.8 13'
        'C23.9 9.9 21.1 7.8 17.8 7.8C13.8 7.8 10.5 11 10.5 14.8C7.9 15.2 6 17.3 6 19.8'
        'C6 21.6 7 23 8 23Z" fill="#e6f4ff" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
    ),
    "cloud": (
        '<path d="M9 22H25C28.3 22 31 19.5 31 16.4C31 13.5 28.7 11.1 25.8 10.9'
        'C24.8 7.5 21.7 5 18 5C13.6 5 10 8.5 10 12.8C7.2 13.2 5 15.6 5 18.4'
        'C5 20.4 6.8 22 9 22Z" fill="#e6f4ff" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
    ),
    "rain": (
        '<path d="M9 18.5H25C28 18.5 30.5 16.3 30.5 13.5C30.5 10.9 28.4 8.8 25.7 8.6'
        'C24.8 5.5 21.9 3.5 18.5 3.5C14.4 3.5 11 6.7 11 10.6C8.3 11 6.2 13.1 6.2 15.6'
        'C6.2 17.3 7.5 18.5 9 18.5Z" fill="#b9dcff" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
        '<g stroke="#53a8e8" stroke-width="2" stroke-linecap="round">'
        '<line x1="12" y1="21.5" x2="10.5" y2="25.5"/>'
        '<line x1="18" y1="21.5" x2="16.5" y2="25.5"/>'
        '<line x1="24" y1="21.5" x2="22.5" y2="25.5"/>'
        "</g>"
    ),
    "storm": (
        '<path d="M9 18H25C28 18 30.5 15.8 30.5 13C30.5 10.4 28.4 8.3 25.7 8.1'
        'C24.8 5 21.9 3 18.5 3C14.4 3 11 6.2 11 10.1C8.3 10.5 6.2 12.6 6.2 15.1'
        'C6.2 16.8 7.5 18 9 18Z" fill="#cbd5e1" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
        '<polygon points="18.5,16 14.5,22 17.8,22 16.2,27 22.5,20.2 19,20.2" fill="#ffe07d" stroke="#24202a" stroke-width="1.3" stroke-linejoin="round"/>'
    ),
    "fog": (
        '<path d="M9 16.5H25C27.8 16.5 30 14.5 30 12C30 9.6 28 7.7 25.5 7.5'
        'C24.6 4.8 22 3 18.8 3C15 3 11.8 5.9 11.8 9.5C9.2 9.9 7.2 11.8 7.2 14'
        'C7.2 15.4 8 16.5 9 16.5Z" fill="#e6f4ff" stroke="#24202a" stroke-width="2" stroke-linejoin="round"/>'
        '<line x1="8" y1="20.5" x2="28" y2="20.5" stroke="#b9dcff" stroke-width="2" stroke-linecap="round"/>'
        '<line x1="11" y1="24.5" x2="25" y2="24.5" stroke="#b9dcff" stroke-width="2" stroke-linecap="round"/>'
    ),
}


def wmo_condition(code: int, is_day: bool):
    if code == 0:
        return ("sun", "Clear") if is_day else ("moon", "Clear")
    if code in (1, 2):
        return ("partly", "Partly") if is_day else ("cloud", "Cloudy")
    if code == 3:
        return ("cloud", "Cloudy")
    if code in (45, 48):
        return ("fog", "Foggy")
    if code in (51, 53, 55, 56, 57):
        return ("rain", "Drizzle")
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return ("rain", "Rainy")
    if code in (95, 96, 99):
        return ("storm", "Storm")
    return ("cloud", "Cloudy")


def fetch_weather_and_time():
    wib_tz = datetime.timezone(datetime.timedelta(hours=7))
    now_wib = datetime.datetime.now(wib_tz)
    hh = now_wib.strftime("%H")
    mm = now_wib.strftime("%M")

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
    icon_key, label = wmo_condition(code, is_day)
    return hh, mm, f"{temp}°C", label, WEATHER_ICONS[icon_key]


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


def replace_weather_icon(svg: str, inner_svg: str) -> str:
    pattern = r"(<!-- WEATHER_ICON_START -->)(.*?)(<!-- WEATHER_ICON_END -->)"
    updated, count = re.subn(
        pattern,
        lambda m: f"{m.group(1)}\n        {inner_svg}\n        {m.group(3)}",
        svg,
        count=1,
        flags=re.DOTALL,
    )
    if count == 0:
        raise RuntimeError(f"WEATHER_ICON markers not found in {HERO_PATH}")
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
        hh, mm, temp_str, cond_str, icon_svg = fetch_weather_and_time()
        updated_svg = replace_svg_text(updated_svg, "clock-hh", hh)
        updated_svg = replace_svg_text(updated_svg, "clock-mm", mm)
        updated_svg = replace_svg_text(updated_svg, "weather-temp", temp_str)
        updated_svg = replace_svg_text(updated_svg, "weather-cond", cond_str)
        updated_svg = replace_weather_icon(updated_svg, icon_svg)
        print(f"Synced digital clock & weather: {hh}:{mm} WIB | {temp_str} {cond_str}")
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
