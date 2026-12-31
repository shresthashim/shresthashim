"""Draw three years of GitHub contributions as mountains above Phewa Lake.

Each ridge is one year and each point on it is one week. The latest year is in
front. All three share one log scale, so quiet weeks stay visible next to very
busy ones. Peaks that catch the light are weeks with SNOWLINE or more
contributions.

Writes assets/ridge-light.svg and assets/ridge-dark.svg, and refreshes the
text between the ridge markers in README.md. Standard library only.
"""
import json
import math
import os
import random
import re
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER = os.environ.get("GITHUB_USER", "shresthashim")
YEARS = 3
SNOWLINE = 20
WIDTH, HEIGHT = 840, 322
SHORE = 225          # where the land meets the lake
RISE = 147           # height of the busiest possible week
LIFT = (0, 33, 60)   # how far each older ridge sits above the shore

THEMES = {
    # Sunrise
    "light": dict(
        sky=("#8FB4DC", "#D9D3E4", "#FFD9C2"), orb="#FFF6E3", glow="#FFE3B0", glow_opacity=.95,
        orb_at=(330, 74, 20),
        ridges=(("#7088A8", "#4A6080"), ("#94A8C6", "#8197B8"), ("#B9C3DA", "#ADB9D3")),
        caps=(("#FFD3C2", "#EE9A90"), ("#FBD0C8", "#EDB6B4"), ("#F8D9D6", "#EFC9CA")),
        water=("#C9CFE3", "#6F8FB5"), mist="#FFF3EC", ripple="#FFFFFF", boat="#2E3F58",
        text="#22344E", stars=False),
    # Moonlight
    "dark": dict(
        sky=("#070D22", "#16234A", "#3E4C80"), orb="#F4F1E6", glow="#A9BCF0", glow_opacity=.55,
        orb_at=(330, 60, 17),
        ridges=(("#2C3D66", "#182444"), ("#34477A", "#2B3C69"), ("#41548A", "#394B7E")),
        caps=(("#EAF1FF", "#9FB6E6"), ("#B4C6EE", "#8DA3D6"), ("#8FA4D8", "#7D92C8")),
        water=("#2B3A6A", "#0A1330"), mist="#A9BBEA", ripple="#CFDCFF", boat="#050A1A",
        text="#C3D0F2", stars=True),
}


def fetch():
    today = datetime.now(timezone.utc).replace(microsecond=0)
    fields = """{ contributionCalendar { totalContributions weeks {
        contributionDays { date contributionCount } } } }"""
    parts = [f"y0: contributionsCollection {fields}"]
    for n in range(1, YEARS):
        end = today - timedelta(days=364 * n)
        start = end - timedelta(days=364)
        parts.append(f'y{n}: contributionsCollection(from: "{start:%Y-%m-%dT%H:%M:%SZ}", '
                     f'to: "{end:%Y-%m-%dT%H:%M:%SZ}") {fields}')
    query = "query($user: String!) { user(login: $user) { " + " ".join(parts) + " } }"
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"user": USER}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    years = []
    for n in range(YEARS):
        calendar = body["data"]["user"][f"y{n}"]["contributionCalendar"]
        years.append((calendar["totalContributions"], [
            (date.fromisoformat(week["contributionDays"][0]["date"]),
             sum(day["contributionCount"] for day in week["contributionDays"]))
            for week in calendar["weeks"]
        ]))
    return years


class Ridge:
    """Geometry for one year of weeks."""

    def __init__(self, weeks, peak, lift):
        self.base = SHORE - lift
        self.step = WIDTH / (len(weeks) - 1)

        def height(count):
            return self.base - 5 - RISE * math.log1p(count) / math.log1p(peak)

        self.points = [(i * self.step, height(count)) for i, (_, count) in enumerate(weeks)]
        # The first and last weeks run on past the frame, so the reflection can
        # sway without showing its edges.
        self.outline = (f"M-12 {SHORE}V{self.points[0][1]:.1f}"
                        + "".join(f"L{x:.1f} {y:.1f}" for x, y in self.points)
                        + f"H{WIDTH + 12}V{SHORE}z")

        # The snow edge sits exactly on the snowline at each week and dips only
        # beside a snowy one, so every snowy point is a real one.
        snow, edge, rng = height(SNOWLINE), [], random.Random(lift)
        for i, (x, _) in enumerate(self.points):
            edge.append(f"L{x:.1f} {snow:.1f}")
            if i + 1 < len(weeks) and max(weeks[i][1], weeks[i + 1][1]) >= SNOWLINE:
                edge.append(f"L{x + self.step * rng.uniform(.3, .7):.1f} {snow + rng.uniform(5, 16):.1f}")
        self.snow = f"M-12 -20V{snow:.1f}" + "".join(edge) + f"H{WIDTH + 12}V-20z"

    def faces(self):
        """A lit west face and a shaded east face for every local maximum.

        Faces overlap and are clipped to the outline, so the outline itself
        stays true to the data.
        """
        points, step, base = self.points, self.step, self.base
        tops = [
            i for i, (_, y) in enumerate(points)
            if (i == 0 or y < points[i - 1][1])
            and (i == len(points) - 1 or y <= points[i + 1][1])
            and y < base - 5
        ]
        faces = []
        for n, i in enumerate(tops):
            x, y = points[i]
            left = points[tops[n - 1]][0] if n else 0
            last = n + 1 == len(tops)
            right = WIDTH if last else points[tops[n + 1]][0]
            drop = SHORE - y
            foot = x + min(drop * .22, step * 1.5)
            spine = (f"L{x - drop * .05:.1f} {y + drop * .3:.1f}"
                     f"L{x + drop * .13:.1f} {y + drop * .58:.1f}L{foot:.1f} {SHORE}")
            reach = points[i + 1:] if last else points[i + 1:tops[n + 1]]
            valley = max(reach, key=lambda p: p[1], default=(x, y))
            run = min(SHORE - valley[1], (right - valley[0]) * .8)
            faces.append((
                f"M{x:.1f} -20V{y:.1f}{spine}H{left:.1f}V-20z",
                f"M{x:.1f} -20V{y:.1f}{spine}H{valley[0] + run:.1f}"
                f"L{valley[0]:.1f} {valley[1]:.1f}V-20z",
            ))
        # Right to left, so each shaded face falls in front of the next mountain.
        return faces[::-1]


def draw(years, theme):
    peak = max([SNOWLINE * 2] + [count for _, weeks in years for _, count in weeks])
    ridges = [Ridge(weeks, peak, LIFT[n]) for n, (_, weeks) in enumerate(years)]
    rng = random.Random(8091)  # fixed, so only new data changes the picture
    defs, land, mirror = [], [], []

    for n in reversed(range(len(ridges))):
        ridge, (lit, shade), (cap, cap_shade) = ridges[n], theme["ridges"][n], theme["caps"][n]
        defs.append(f'<clipPath id="r{n}"><path d="{ridge.outline}"/></clipPath>'
                    f'<clipPath id="s{n}"><path d="{ridge.snow}"/></clipPath>')
        faces = ridge.faces()
        # One set of shapes, painted twice: once as rock, once as lit snow.
        defs.append(f'<g id="f{n}"><path class="w" d="M0 -20H{WIDTH}V{SHORE}H0z"/>' + "".join(
            f'<path class="w" d="{west}"/><path class="e" d="{east}"/>'
            for west, east in faces) + "</g>")
        land.append(
            f'<g class="ridge k{n}"><g clip-path="url(#r{n})">'
            f'<use href="#f{n}" style="--w:{lit};--e:{shade}"/>'
            f'<g clip-path="url(#s{n})"><g clip-path="url(#dawn)">'
            f'<use href="#f{n}" style="--w:{cap};--e:{cap_shade}"/></g></g></g></g>')
        if n:
            y = ridges[n - 1].base - 26
            land.append(f'<g class="mist m{n}"><ellipse cx="{230 if n == 1 else 560}" cy="{y}" rx="330" ry="30"/>'
                        f'<ellipse cx="{690 if n == 1 else 90}" cy="{y + 12}" rx="280" ry="24"/></g>')
        mirror.append(f'<path fill="{lit}" d="{ridge.outline}"/><g clip-path="url(#r{n})">'
                      f'<path fill="{cap}" d="{ridge.snow}"/></g>')

    stars = ""
    if theme["stars"]:
        groups = [[], [], []]
        for i in range(84):
            x, y = rng.uniform(6, WIDTH - 6), 150 * rng.random() ** 1.5 + 6
            if math.hypot(x - theme["orb_at"][0], y - theme["orb_at"][1]) > 44:
                groups[i % 3].append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rng.choice((.7, .9, 1.3))}"/>')
        stars = "".join(f'<g class="stars t{i}">{"".join(g)}</g>' for i, g in enumerate(groups))

    # The reflection is cut into bands that sway out of step, like slow water.
    # A still copy sits underneath, so no seams show between them.
    bands, top = [], SHORE
    for i, size in enumerate((5, 7, 9, 11, 14, 18, 36)):
        defs.append(f'<clipPath id="b{i}"><path d="M-20 {top}H{WIDTH + 20}V{top + size + .5}H-20z"/></clipPath>')
        bands.append(f'<g clip-path="url(#b{i})"><use href="#mirror" class="sway" '
                     f'style="--d:{1.2 + i * .75:.2f}px;animation-delay:{-i * 1.3:.1f}s"/></g>')
        top += size

    ripples = []
    for i in range(26):
        depth = rng.random() ** .8
        y, length = SHORE + 6 + depth * 84, 14 + depth * 60
        x = rng.uniform(0, WIDTH - length)
        ripples.append(f'<path class="rip q{i % 4}" d="M{x:.0f} {y:.0f}h{length:.0f}" '
                       f'stroke-width="{.7 + depth:.1f}"/>')
    ox, oy, radius = theme["orb_at"]
    glints = "".join(
        f'<path class="rip q{i % 4}" d="M{ox - w / 2 + rng.uniform(-5, 5):.0f} {SHORE + 6 + i * 7}h{w}" '
        f'stroke="{theme["orb"]}" stroke-width="2.2"/>'
        for i, w in enumerate((10, 22, 16, 30, 20, 38, 26, 44, 30, 40, 24, 32)))

    labels, last_x = [], -100
    weeks = years[0][1]
    for i, (start, _) in enumerate(weeks):
        x = i * ridges[0].step
        if (i and start.month != weeks[i - 1][0].month and start.month % 3 == 1
                and x - last_x > 90 and 8 < x < WIDTH - 50):
            labels.append(f'<text x="{x:.0f}" y="{HEIGHT - 11}">{start:%b}</text>')
            last_x = x

    # Cubic falloff, so the glow has no visible rim.
    glow = "".join(
        f'<stop offset="{t / 8}" stop-color="{theme["glow"]}" '
        f'stop-opacity="{theme["glow_opacity"] * (1 - t / 8) ** 3:.3f}"/>' for t in range(9))
    top_sky, mid_sky, low_sky = theme["sky"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}">
<style>
.w {{ fill: var(--w) }} .e {{ fill: var(--e) }}
.mist {{ fill: url(#mist) }}
.stars {{ fill: #fff; opacity: .8 }}
.rip {{ stroke: {theme['ripple']}; stroke-linecap: round; opacity: .3; transform-box: fill-box; transform-origin: center }}
text {{ font: 15px -apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; fill: {theme['text']}; opacity: .8 }}
@media (prefers-reduced-motion: no-preference) {{
  .ridge {{ animation: rise 1.8s cubic-bezier(.16, 1, .3, 1) backwards }}
  .k1 {{ animation-delay: .15s }} .k0 {{ animation-delay: .3s }}
  #orb {{ animation: orb 3.2s cubic-bezier(.16, 1, .3, 1) backwards }}
  #sweep {{ animation: sweep 2.8s 1.1s cubic-bezier(.45, 0, .2, 1) backwards }}
  #lake {{ animation: fade 2.4s .6s ease-out backwards }}
  .m1 {{ animation: drift 26s ease-in-out infinite alternate }}
  .m2 {{ animation: drift 38s ease-in-out infinite alternate-reverse }}
  .sway {{ animation: sway 7s ease-in-out infinite alternate }}
  .rip {{ animation: ripple 5s ease-in-out infinite alternate }}
  .q1 {{ animation-delay: -1.4s }} .q2 {{ animation-delay: -2.9s }} .q3 {{ animation-delay: -4.1s }}
  .stars {{ animation: twinkle 4s ease-in-out infinite alternate }}
  .t1 {{ animation-delay: -1.7s }} .t2 {{ animation-delay: -3.1s }}
  #boat {{ animation: row 70s ease-in-out infinite alternate }}
  #hull {{ animation: bob 3.6s ease-in-out infinite alternate }}
}}
@keyframes rise {{ from {{ transform: translateY(70px) }} }}
@keyframes orb {{ from {{ transform: translateY(120px) }} }}
@keyframes sweep {{ from {{ transform: translateX(-{WIDTH + 60}px) }} }}
@keyframes fade {{ from {{ opacity: 0 }} }}
@keyframes drift {{ from {{ transform: translateX(-60px) }} to {{ transform: translateX(60px) }} }}
@keyframes sway {{ from {{ transform: translateX(calc(var(--d) * -1)) }} to {{ transform: translateX(var(--d)) }} }}
@keyframes ripple {{ from {{ opacity: .06; transform: scaleX(.6) }} to {{ opacity: .42; transform: scaleX(1.15) }} }}
@keyframes twinkle {{ from {{ opacity: .3 }} to {{ opacity: .95 }} }}
@keyframes row {{ from {{ transform: translateX(0) }} to {{ transform: translateX(-190px) }} }}
@keyframes bob {{ from {{ transform: translateY(-.7px) }} to {{ transform: translateY(.9px) }} }}
</style>
<defs>
<linearGradient id="sky" x2="0" y2="1"><stop stop-color="{top_sky}"/><stop offset=".55" stop-color="{mid_sky}"/><stop offset="1" stop-color="{low_sky}"/></linearGradient>
<linearGradient id="water" x2="0" y2="1"><stop stop-color="{theme['water'][0]}"/><stop offset="1" stop-color="{theme['water'][1]}"/></linearGradient>
<linearGradient id="depth" x2="0" y2="1"><stop stop-color="{theme['water'][1]}" stop-opacity=".12"/><stop offset="1" stop-color="{theme['water'][1]}" stop-opacity=".92"/></linearGradient>
<radialGradient id="glow">{glow}</radialGradient>
<radialGradient id="mist"><stop stop-color="{theme['mist']}" stop-opacity=".5"/><stop offset=".5" stop-color="{theme['mist']}" stop-opacity=".2"/><stop offset="1" stop-color="{theme['mist']}" stop-opacity="0"/></radialGradient>
<clipPath id="card"><rect width="{WIDTH}" height="{HEIGHT}" rx="14"/></clipPath>
<clipPath id="above"><path d="M0 0H{WIDTH}V{SHORE}H0z"/></clipPath>
<clipPath id="dawn"><path id="sweep" d="M-60 -20H{WIDTH}L{WIDTH + 60} {SHORE}H-60z"/></clipPath>
{"".join(defs)}
<g id="mirror" transform="translate(0 {SHORE * 1.62:.0f}) scale(1 -.62)">{"".join(mirror)}</g>
</defs>
<g clip-path="url(#card)">
<path fill="url(#sky)" d="M0 0H{WIDTH}V{SHORE}H0z"/>
{stars}
<g clip-path="url(#above)">
<g id="orb"><circle cx="{ox}" cy="{oy}" r="290" fill="url(#glow)"/><circle cx="{ox}" cy="{oy}" r="{radius}" fill="{theme['orb']}"/></g>
{"".join(land)}
</g>
<path fill="url(#water)" d="M0 {SHORE}H{WIDTH}V{HEIGHT}H0z"/>
<g id="lake"><use href="#mirror"/>{"".join(bands)}
<path fill="url(#depth)" d="M0 {SHORE}H{WIDTH}V{HEIGHT}H0z"/>
{"".join(ripples)}{glints}</g>
<g transform="translate(0 -88)"><g id="boat"><g id="hull" fill="{theme['boat']}"><path d="M560 352q26 11 62 0l-7 9q-23 5-46 0z"/><path d="M596 354l1-13q3-4 6 0l2 13z"/><circle cx="600" cy="336" r="3.4"/><path d="M604 343l17 17" stroke="{theme['boat']}" stroke-width="1.5"/></g></g></g>
{"".join(labels)}
</g>
</svg>
"""


def update_readme(years):
    total, weeks = years[0]
    busy = sum(count >= SNOWLINE for _, count in weeks)
    alt = (f"Three mountain ridges reflected in a lake, drawn from three years of GitHub "
           f"contributions. The front ridge is the last year: {total:,} contributions, "
           f"with {busy} weeks of {SNOWLINE} or more.")
    block = f"""<!-- ridge:start -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/ridge-dark.svg">
  <img src="assets/ridge-light.svg" width="100%" alt="{alt}">
</picture>

<sub>These mountains are my last three years on GitHub, one point per week. The front ridge is the latest: {total:,} contributions. Peaks catch the light in weeks with {SNOWLINE} or more.</sub>
<!-- ridge:end -->"""
    path = ROOT / "README.md"
    text, found = re.subn(r"<!-- ridge:start -->.*?<!-- ridge:end -->",
                          lambda _: block, path.read_text(encoding="utf-8"), flags=re.S)
    if found != 1:
        raise SystemExit("README.md needs exactly one pair of ridge markers")
    path.write_text(text, encoding="utf-8")


def main():
    years = fetch()
    for name, theme in THEMES.items():
        (ROOT / "assets" / f"ridge-{name}.svg").write_text(draw(years, theme), encoding="utf-8")
    update_readme(years)
    print("contributions, latest year first:", [total for total, _ in years])


if __name__ == "__main__":
    main()
