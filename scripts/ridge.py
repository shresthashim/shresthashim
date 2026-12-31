"""Draw the last year of GitHub contributions as a mountain ridge.

Each week is one point on the ridge. Heights use a log scale so that quiet
weeks stay visible next to very busy ones. Peaks that reach the
snowline, drawn in pink, are weeks with SNOWLINE or more contributions.

Writes assets/ridge-light.svg and assets/ridge-dark.svg, and refreshes the
text between the ridge markers in README.md. Standard library only.
"""
import json
import math
import os
import re
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER = os.environ.get("GITHUB_USER", "shresthashim")
WIDTH, HEIGHT, BASE, TOP = 840, 230, 196, 14
SNOWLINE = 20

THEMES = {
    "light": dict(lit="#7F93AD", shade="#566A86", snow_lit="#F7B9A8",
                  snow_shade="#DE8A86", text="#59636E"),
    "dark": dict(lit="#5A6E8C", shade="#3A4A63", snow_lit="#FFD0BF",
                 snow_shade="#E79A92", text="#9198A1"),
}

QUERY = """query($user: String!) { user(login: $user) { contributionsCollection {
  contributionCalendar { totalContributions weeks { contributionDays {
    date contributionCount } } } } } }"""


def fetch():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"user": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    calendar = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [
        (date.fromisoformat(week["contributionDays"][0]["date"]),
         sum(day["contributionCount"] for day in week["contributionDays"]))
        for week in calendar["weeks"]
    ]
    return calendar["totalContributions"], weeks


def draw(weeks, theme):
    peak = max(max(count for _, count in weeks), SNOWLINE * 2)
    step = WIDTH / (len(weeks) - 1)

    def height(count):
        return BASE - 6 - (BASE - 6 - TOP) * math.log1p(count) / math.log1p(peak)

    points = [(i * step, height(count)) for i, (_, count) in enumerate(weeks)]
    snow = height(SNOWLINE)

    outline = f"M0 {BASE}" + "".join(f"L{x:.1f} {y:.1f}" for x, y in points) + f"L{WIDTH} {BASE}z"

    # Every local maximum becomes a mountain with a lit west face and a shaded
    # east face. The faces overlap their neighbours and are clipped to the
    # outline, so the outline itself stays true to the data.
    tops = [
        i for i, (_, y) in enumerate(points)
        if (i == 0 or y < points[i - 1][1])
        and (i == len(points) - 1 or y <= points[i + 1][1])
        and y < BASE - 6
    ]
    faces = []
    for n, i in enumerate(tops):
        x, y = points[i]
        left = points[tops[n - 1]][0] if n else 0
        right = points[tops[n + 1]][0] if n + 1 < len(tops) else WIDTH
        drop = BASE - y
        foot = x + min(drop * 0.22, step * 1.5)
        spine = (f"L{x - drop * .05:.1f} {y + drop * .3:.1f}"
                 f"L{x + drop * .13:.1f} {y + drop * .58:.1f}L{foot:.1f} {BASE}")
        west = f"M{x:.1f} 0V{y:.1f}{spine}H{left:.1f}V0z"
        reach = points[i + 1:tops[n + 1]] if n + 1 < len(tops) else points[i + 1:]
        valley = max(reach, key=lambda p: p[1], default=(x, y))
        run = min(BASE - valley[1], (right - valley[0]) * .8)
        east = (f"M{x:.1f} 0V{y:.1f}{spine}H{valley[0] + run:.1f}"
                f"L{valley[0]:.1f} {valley[1]:.1f}V0z")
        faces.append((west, east))

    # The snow edge sits exactly on the snowline at each week and dips between
    # weeks only beside a snowy one, so every snowy point is a real one.
    edge = []
    for i, (x, _) in enumerate(points):
        edge.append(f"L{x:.1f} {snow:.1f}")
        if i + 1 < len(points) and max(weeks[i][1], weeks[i + 1][1]) >= SNOWLINE:
            edge.append(f"L{x + step / 2:.1f} {snow + 11:.1f}")
    snowfield = "M0 0" + "".join(edge) + "V0z"

    def mountains(lit, shade):
        parts = [f'<path fill="{lit}" d="M0 0H{WIDTH}V{BASE}H0z"/>']
        # Right to left, so each shaded face falls in front of the next mountain.
        for west, east in reversed(faces):
            parts.append(f'<path fill="{lit}" d="{west}"/><path fill="{shade}" d="{east}"/>')
        return "".join(parts)

    labels, last_x = [], -100
    for i, (start, _) in enumerate(weeks):
        x = i * step
        new_month = i == 0 or start.month != weeks[i - 1][0].month
        if i and new_month and start.month % 3 == 1 and x - last_x > 90 and x < WIDTH - 40:
            labels.append(f'<text x="{x:.1f}" y="{BASE + 26}">{start:%b}</text>')
            last_x = x

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}">
<style>
text {{ font: 17px -apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {theme['text']} }}
@media (prefers-reduced-motion: no-preference) {{
  #dawn {{ animation: dawn 2.4s .3s ease-out backwards }}
}}
@keyframes dawn {{ from {{ transform: translateX(-{WIDTH}px) }} }}
</style>
<clipPath id="ridge"><path d="{outline}"/></clipPath>
<clipPath id="snow"><path d="{snowfield}"/></clipPath>
<clipPath id="light"><path id="dawn" d="M0 0H{WIDTH}V{HEIGHT}H0z"/></clipPath>
<g clip-path="url(#ridge)">
{mountains(theme['lit'], theme['shade'])}
<g clip-path="url(#light)"><g clip-path="url(#snow)">
{mountains(theme['snow_lit'], theme['snow_shade'])}
</g></g>
</g>
{"".join(labels)}
</svg>
"""


def update_readme(total, weeks):
    busy = sum(count >= SNOWLINE for _, count in weeks)
    alt = (f"Mountain ridge drawn from {total:,} GitHub contributions over the "
           f"last year, one point per week. {busy} weeks reach the pink snowline of {SNOWLINE} or more.")
    block = f"""<!-- ridge:start -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/ridge-dark.svg">
  <img src="assets/ridge-light.svg" width="100%" alt="{alt}">
</picture>

<sub>My last year on GitHub: {total:,} contributions, one point per week. Pink peaks are weeks with {SNOWLINE} or more.</sub>
<!-- ridge:end -->"""
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")
    text, found = re.subn(r"<!-- ridge:start -->.*?<!-- ridge:end -->",
                          lambda _: block, text, flags=re.S)
    if found != 1:
        raise SystemExit("README.md needs exactly one pair of ridge markers")
    path.write_text(text, encoding="utf-8")


def main():
    total, weeks = fetch()
    for name, theme in THEMES.items():
        (ROOT / "assets" / f"ridge-{name}.svg").write_text(draw(weeks, theme), encoding="utf-8")
    update_readme(total, weeks)


if __name__ == "__main__":
    main()
