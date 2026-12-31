import datetime
import json
import os
import sys
import urllib.request

USERNAME = os.environ.get("GH_USERNAME", "Aziruu")
TOKEN = os.environ.get("GH_TOKEN", "").strip()
STATS_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "stats.svg")

# Fallback seed data (exact snapshot from Aziruu's GitHub profile for offline/initial render)
SEED_TOTAL = 1075
SEED_CURRENT = 0
SEED_LONGEST = 17
SEED_LAST_31 = [3, 7, 3, 12, 1, 3, 1, 2, 8, 0, 0, 5, 0, 3, 0, 1, 3, 1, 3, 0, 0, 5, 0, 0, 0, 0, 0, 0, 1, 0, 0]


def make_seed_weeks():
    """Generate a realistic 52-week contribution calendar matching the user's seed snapshot."""
    today = datetime.date.today()
    # Align to Sunday of 52 weeks ago
    start = today - datetime.timedelta(days=today.weekday() + 1 + 51 * 7)
    weeks = []
    # Deterministic pattern with bursts in Mar, May, Aug-Nov + exact last 31 days
    last31_start = today - datetime.timedelta(days=30)
    idx31 = 0
    for w in range(52):
        days = []
        for d in range(7):
            cur = start + datetime.timedelta(days=w * 7 + d)
            if cur >= last31_start and idx31 < len(SEED_LAST_31):
                cnt = SEED_LAST_31[idx31]
                idx31 += 1
            elif cur > today:
                cnt = 0
            else:
                # Subtle realistic activity bursts
                h = (w * 37 + d * 17) % 19
                if w in (9, 10, 11, 18, 19, 20, 34, 35, 36, 37, 41, 42, 43, 46, 47):
                    cnt = [0, 1, 2, 3, 5, 8, 0, 2, 4, 1, 0, 3, 6, 1, 0, 2, 4, 1, 0][h]
                else:
                    cnt = [0, 0, 0, 1, 0, 0, 2, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 2, 0][h]
            days.append((cur.isoformat(), cnt))
        weeks.append(days)
    return weeks


def fetch_contribution_stats(username: str, token: str):
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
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

    cal = (
        ((data.get("data") or {}).get("user") or {})
        .get("contributionsCollection", {})
        .get("contributionCalendar")
    )
    if not cal:
        raise RuntimeError("No contributionCalendar returned from GraphQL")

    total = int(cal.get("totalContributions", 0))
    weeks = []
    days = []
    for week in cal.get("weeks", [])[-52:]:
        w_days = []
        for day in week.get("contributionDays", []):
            item = (day["date"], int(day["contributionCount"]))
            w_days.append(item)
            days.append(item)
        weeks.append(w_days)
    days.sort(key=lambda x: x[0])

    longest = 0
    run = 0
    for _, cnt in days:
        if cnt > 0:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 0

    today_str = datetime.date.today().isoformat()
    current = 0
    for d_str, cnt in reversed(days):
        if d_str > today_str:
            continue
        if cnt > 0:
            current += 1
        elif d_str == today_str:
            continue
        else:
            break

    last_31 = [cnt for _, cnt in days[-31:]]
    if len(last_31) < 31:
        last_31 = [0] * (31 - len(last_31)) + last_31

    return total, current, longest, last_31, weeks


def smooth_path(points):
    if not points:
        return ""
    d = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    for i in range(1, len(points)):
        x0, y0 = points[i - 1]
        x1, y1 = points[i]
        cx = (x0 + x1) / 2.0
        d.append(f"C {cx:.1f} {y0:.1f}, {cx:.1f} {y1:.1f}, {x1:.1f} {y1:.1f}")
    return " ".join(d)


def heat_color(cnt: int) -> str:
    if cnt <= 0:
        return "#dfeaf2"
    if cnt <= 2:
        return "#9fd8ff"
    if cnt <= 4:
        return "#53a8e8"
    if cnt <= 7:
        return "#4ab883"
    return "#f0627f"


def render_svg(total: int, current: int, longest: int, last_31: list[int], weeks: list) -> str:
    # --- 1) 52-WEEK CONTRIBUTION HEATMAP (generous vertical padding) ---
    hm_x0 = 70.0
    hm_y0 = 224.0
    cell = 11.0
    gap = 3.5
    step_x = cell + gap
    step_y = cell + gap

    heatmap_rects = []
    month_labels = []
    last_month = None
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    for wi, week in enumerate(weeks[-52:]):
        wx = hm_x0 + wi * step_x
        if week:
            first_date = week[0][0]
            try:
                m = int(first_date.split("-")[1])
                if m != last_month and wi < 50:
                    month_labels.append(
                        f'<text x="{wx:.1f}" y="{hm_y0 - 10:.1f}" class="pop" '
                        f'font-size="9.5" font-weight="800" fill="#3a4a5e">{month_names[m - 1]}</text>'
                    )
                    last_month = m
            except Exception:
                pass
        for di, (_, cnt) in enumerate(week[:7]):
            wy = hm_y0 + di * step_y
            heatmap_rects.append(
                f'<rect x="{wx:.1f}" y="{wy:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                f'rx="2.6" fill="{heat_color(cnt)}"/>'
            )

    day_labels = [
        (1, "Mon"),
        (3, "Wed"),
        (5, "Fri"),
    ]
    day_label_svg = "".join(
        f'<text x="{hm_x0 - 10:.1f}" y="{hm_y0 + di * step_y + 9:.1f}" text-anchor="end" '
        f'class="pop" font-size="9.5" font-weight="800" fill="#3a4a5e">{lbl}</text>'
        for di, lbl in day_labels
    )

    legend_colors = ["#dfeaf2", "#9fd8ff", "#53a8e8", "#4ab883", "#f0627f"]
    legend_svg = [
        '<text x="720" y="196" text-anchor="end" class="pop" font-size="9.5" font-weight="800" fill="#3a4a5e">Less</text>'
    ]
    for i, col in enumerate(legend_colors):
        legend_svg.append(
            f'<rect x="{726 + i * 14}" y="187" width="10" height="10" rx="2.4" fill="{col}" stroke="#24202a" stroke-width="0.8"/>'
        )
    legend_svg.append(
        '<text x="802" y="196" class="pop" font-size="9.5" font-weight="800" fill="#3a4a5e">More</text>'
    )

    # --- 2) 31-DAY LINE CHART (generous vertical padding) ---
    gx0, gx1 = 62.0, 822.0
    gy_top, gy_bot = 406.0, 502.0
    max_val = max(max(last_31), 4)
    step = 2 if max_val <= 8 else (4 if max_val <= 16 else ((max_val + 3) // 4))
    y_max = ((max_val + step - 1) // step) * step

    n = len(last_31)
    dx = (gx1 - gx0) / max(n - 1, 1)
    points = []
    for i, val in enumerate(last_31):
        x = gx0 + i * dx
        y = gy_bot - (val / y_max) * (gy_bot - gy_top)
        points.append((x, y))

    line_d = smooth_path(points)
    area_d = f"{line_d} L {gx1:.1f} {gy_bot:.1f} L {gx0:.1f} {gy_bot:.1f} Z"

    grid_lines = []
    for k in range(5):
        frac = k / 4.0
        y = gy_bot - frac * (gy_bot - gy_top)
        label_val = int(round(frac * y_max))
        grid_lines.append(
            f'<line x1="{gx0:.1f}" y1="{y:.1f}" x2="{gx1:.1f}" y2="{y:.1f}" '
            f'stroke="#d5d2eb" stroke-width="1" stroke-dasharray="3 4"/>'
        )
        grid_lines.append(
            f'<text x="{gx0 - 10:.1f}" y="{y + 4:.1f}" text-anchor="end" '
            f'class="pop" font-size="10.5" font-weight="800" fill="#4a4458">{label_val}</text>'
        )

    peak_idx = max(range(n), key=lambda i: last_31[i])
    dots = []
    for i, (x, y) in enumerate(points):
        if i == peak_idx and last_31[i] > 0:
            dots.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#ffe07d" stroke="#24202a" stroke-width="2"/>'
            )
        elif last_31[i] > 0:
            dots.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="#f0627f" stroke="#24202a" stroke-width="1.6"/>'
            )
        else:
            dots.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="#53a8e8" fill-opacity="0.5"/>'
            )

    x_ticks = []
    for i in range(0, n, 5):
        x = gx0 + i * dx
        x_ticks.append(
            f'<text x="{x:.1f}" y="{gy_bot + 16:.1f}" text-anchor="middle" '
            f'class="pop" font-size="10" font-weight="800" fill="#4a4458">D{i + 1}</text>'
        )
    if (n - 1) % 5 != 0:
        x_ticks.append(
            f'<text x="{gx1:.1f}" y="{gy_bot + 16:.1f}" text-anchor="middle" '
            f'class="pop" font-size="10" font-weight="800" fill="#4a4458">D{n}</text>'
        )

    total_fmt = f"{total:,}"
    curr_unit = "day" if current == 1 else "days"
    long_unit = "day" if longest == 1 else "days"

    return f'''<svg width="880" height="572" viewBox="0 0 880 572" fill="none" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <pattern id="statsStripes" width="20" height="20" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
      <rect width="20" height="20" fill="#f7fbff"/>
      <rect width="10" height="20" fill="#e6f4ff"/>
    </pattern>
    <pattern id="washiRose" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)">
      <rect width="8" height="8" fill="#ffbfd3"/>
      <rect width="4" height="8" fill="#ffe1eb"/>
    </pattern>
    <linearGradient id="areaGrad" x1="0" y1="{gy_top}" x2="0" y2="{gy_bot}" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#53a8e8" stop-opacity="0.42"/>
      <stop offset="100%" stop-color="#53a8e8" stop-opacity="0.03"/>
    </linearGradient>
    <clipPath id="statsClip">
      <rect x="6" y="6" width="862" height="554" rx="18"/>
    </clipPath>
  </defs>

  <style>
    .pop {{ font-family: 'Trebuchet MS', 'Segoe UI', system-ui, sans-serif; }}
  </style>

  <!-- Outer Hard Comic Shadow -->
  <rect x="12" y="12" width="862" height="554" rx="18" fill="#24202a"/>

  <g clip-path="url(#statsClip)">
    <rect x="6" y="6" width="862" height="554" fill="url(#statsStripes)"/>

    <!-- Top-Right Rose Washi Tape + Sparkle -->
    <g transform="translate(788, 10) rotate(14)">
      <rect width="74" height="15" fill="url(#washiRose)" stroke="#24202a" stroke-width="2"/>
    </g>
    <polygon points="758,28 761,35 768,38 761,41 758,48 755,41 748,38 755,35" fill="#ffe07d" stroke="#24202a" stroke-width="1.6"/>

    <!-- Section Header -->
    <g transform="translate(30, 24)">
      <rect x="3" y="3" width="156" height="30" rx="10" fill="#24202a"/>
      <rect x="0" y="0" width="156" height="30" rx="10" fill="#53a8e8" stroke="#24202a" stroke-width="2.6"/>
      <text x="78" y="20" text-anchor="middle" class="pop" font-size="13.5" font-weight="900" fill="#ffffff">GitHub Stats</text>
      <text x="174" y="20" class="pop" font-size="13" font-weight="800" fill="#24202a">Contributions, heatmap &amp; 31-day activity</text>
    </g>

    <!-- TOP ROW: 3 COLORFUL PASTEL STAT CARDS -->
    <g transform="translate(30, 72)">
      <rect x="4" y="4" width="258" height="82" rx="14" fill="#24202a"/>
      <rect x="0" y="0" width="258" height="82" rx="14" fill="#e6f4ff" stroke="#24202a" stroke-width="3"/>
      <rect x="0" y="0" width="258" height="24" rx="11" fill="#53a8e8" stroke="#24202a" stroke-width="2.5"/>
      <text x="129" y="16" text-anchor="middle" class="pop" font-size="11.5" font-weight="900" fill="#ffffff">TOTAL CONTRIBUTIONS</text>
      <text x="129" y="62" text-anchor="middle" class="pop" font-size="28" font-weight="900" fill="#1d4f7a">{total_fmt}</text>
    </g>

    <g transform="translate(308, 72)">
      <rect x="4" y="4" width="258" height="82" rx="14" fill="#24202a"/>
      <rect x="0" y="0" width="258" height="82" rx="14" fill="#fff8db" stroke="#24202a" stroke-width="3"/>
      <rect x="0" y="0" width="258" height="24" rx="11" fill="#ffe07d" stroke="#24202a" stroke-width="2.5"/>
      <text x="129" y="16" text-anchor="middle" class="pop" font-size="11.5" font-weight="900" fill="#24202a">CURRENT STREAK</text>
      <text x="129" y="62" text-anchor="middle" class="pop" font-size="28" font-weight="900" fill="#24202a">{current} <tspan font-size="15" fill="#7c5d10">{curr_unit}</tspan></text>
    </g>

    <g transform="translate(586, 72)">
      <rect x="4" y="4" width="258" height="82" rx="14" fill="#24202a"/>
      <rect x="0" y="0" width="258" height="82" rx="14" fill="#ffeef4" stroke="#24202a" stroke-width="3"/>
      <rect x="0" y="0" width="258" height="24" rx="11" fill="#f0627f" stroke="#24202a" stroke-width="2.5"/>
      <text x="129" y="16" text-anchor="middle" class="pop" font-size="11.5" font-weight="900" fill="#ffffff">LONGEST STREAK</text>
      <text x="129" y="62" text-anchor="middle" class="pop" font-size="28" font-weight="900" fill="#b8294a">{longest} <tspan font-size="15" fill="#6b3446">{long_unit}</tspan></text>
    </g>

    <!-- MIDDLE PANEL: 52-WEEK CONTRIBUTION HEATMAP (Soft Mint Card) -->
    <g>
      <rect x="34" y="178" width="814" height="164" rx="14" fill="#24202a"/>
      <rect x="30" y="174" width="814" height="164" rx="14" fill="#f2fbf7" stroke="#24202a" stroke-width="3"/>
      <rect x="46" y="184" width="154" height="20" rx="6" fill="#4ab883" stroke="#24202a" stroke-width="1.8"/>
      <text x="123" y="197.5" text-anchor="middle" class="pop" font-size="10" font-weight="900" fill="#ffffff">CONTRIBUTION GRAPH</text>

      {"".join(legend_svg)}
      {"".join(month_labels)}
      {day_label_svg}
      {"".join(heatmap_rects)}
    </g>

    <!-- BOTTOM PANEL: 31-DAY ACTIVITY LINE CHART (Soft Lavender-Ice Card) -->
    <g>
      <rect x="34" y="366" width="814" height="168" rx="14" fill="#24202a"/>
      <rect x="30" y="362" width="814" height="168" rx="14" fill="#f5f3ff" stroke="#24202a" stroke-width="3"/>
      <rect x="46" y="373" width="132" height="20" rx="6" fill="#ffbfd3" stroke="#24202a" stroke-width="1.8"/>
      <text x="112" y="386.5" text-anchor="middle" class="pop" font-size="10" font-weight="900" fill="#24202a">ACTIVITY · LAST 31D</text>

      {"".join(grid_lines)}
      <path d="{area_d}" fill="url(#areaGrad)"/>
      <path d="{line_d}" fill="none" stroke="#53a8e8" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
      {"".join(dots)}
      {"".join(x_ticks)}
    </g>
  </g>

  <rect x="6" y="6" width="862" height="554" rx="18" stroke="#24202a" stroke-width="3.5"/>
</svg>
'''


def main():
    total, current, longest, last_31, weeks = (
        SEED_TOTAL,
        SEED_CURRENT,
        SEED_LONGEST,
        SEED_LAST_31,
        make_seed_weeks(),
    )
    if TOKEN:
        try:
            total, current, longest, last_31, weeks = fetch_contribution_stats(USERNAME, TOKEN)
            print(f"Fetched live GitHub stats: total={total}, current={current}, longest={longest}")
        except Exception as exc:
            print(f"Live stats fetch warning (keeping seed/existing): {exc}", file=sys.stderr)
            if os.path.exists(STATS_PATH):
                print("Keeping existing assets/stats.svg")
                return
    else:
        print("No GH_TOKEN set — rendering assets/stats.svg with seed data.")

    svg = render_svg(total, current, longest, last_31, weeks)
    with open(STATS_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Wrote {STATS_PATH}")


if __name__ == "__main__":
    main()
