"""Draw the project cards, tool tiles and link buttons used in README.md.

Run this by hand after changing a project, a tool or a colour:
    python3 scripts/cards.py
Icons come from assets/icons. Output goes to assets/cards, assets/tools and
assets/links, each in a light and a dark version. Standard library only.
"""
import math
import re
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT = '-apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif'

# Same sunrise and moonlight as scripts/ridge.py.
THEMES = {
    "light": dict(top="#DCE7F5", low="#FBEAE4", edge="#C9D6E8", ink="#1D2D45", soft="#4C5F7C",
                  line="#8FA6C6", rock="#7088A8", lit="#E9877C", sun="#F2703D", panel="#FFFFFF",
                  tile="#EEF3FA", glint="#FFFFFF", glint_opacity=.95),
    "dark": dict(top="#1B2A57", low="#0C1433", edge="#2B3B6B", ink="#EEF3FF", soft="#A9B8DE",
                 line="#4F64A0", rock="#5E75B5", lit="#F5B0A4", sun="#FF8A57", panel="#24356A",
                 tile="#16213F", glint="#AFC3FF", glint_opacity=.22),
}

TOOLS = [
    ("typescript", "TypeScript"), ("javascript", "JavaScript"), ("python", "Python"),
    ("kotlin", "Kotlin"), ("cplusplus", "C++"), ("react", "React"), ("nextjs", "Next.js"),
    ("tailwindcss", "Tailwind"), ("nodejs", "Node.js"), ("express", "Express"),
    ("nestjs", "NestJS"), ("fastapi", "FastAPI"), ("langchain", "LangChain"),
    ("langgraph", "LangGraph"), ("postgresql", "PostgreSQL"), ("mysql", "MySQL"),
    ("mongodb", "MongoDB"), ("redis", "Redis"), ("docker", "Docker"), ("nginx", "Nginx"),
    ("aws", "AWS"), ("azure", "Azure"),
]
LINKS = [("linkedin", "LinkedIn", 124), ("facebook", "Facebook", 128)]


def suna(c):
    """A sun over the grooves of a record, playing."""
    grooves = "".join(
        f'<circle cx="207" cy="132" r="{r}" fill="none" stroke="{c["line"]}" stroke-width="1.6" '
        f'stroke-dasharray="{r * .9:.0f} {r * .16:.0f}" opacity="{1.05 - r / 230:.2f}" '
        f'class="spin" style="animation-duration:{16 + r / 6:.0f}s"/>'
        for r in range(56, 206, 15))
    css = """.spin { animation: spin 20s linear infinite; transform-origin: 207px 132px }
      .sun { animation: beat 2.4s ease-in-out infinite alternate; transform-origin: 207px 132px }"""
    frames = "@keyframes spin { to { transform: rotate(360deg) } } @keyframes beat { to { transform: scale(1.07) } }"
    return f'{grooves}<circle class="sun" cx="207" cy="132" r="40" fill="{c["sun"]}"/>', css, frames


def kharcha(c):
    """Three accounts flowing into one ledger."""
    paths = ["M-10 30C120 30 130 72 262 72", "M-10 72H262", "M-10 114C120 114 130 72 262 72"]
    lines = "".join(f'<path d="{p}" fill="none" stroke="{c["line"]}" stroke-width="1.6"/>' for p in paths)
    coins = "".join(
        f'<circle class="coin" r="6" cx="{x}" cy="{y}" fill="{c["lit"] if (i + n) % 2 else c["rock"]}" '
        f'style="offset-path:path(\'{paths[i]}\');offset-distance:{22 + n * 27 + i * 6}%;animation-delay:{-(n * 1.7 + i * .55):.2f}s"/>'
        for i in range(3) for n, (x, y) in enumerate([(0, 0)] * 3))
    rows = "".join(
        f'<path d="M282 {43 + i * 15}h{w}" stroke="{c["soft"]}" stroke-width="4" stroke-linecap="round" opacity=".45"/>'
        f'<path class="row" d="M{368 - v} {43 + i * 15}h{v}" stroke="{c["lit"]}" stroke-width="4" '
        f'stroke-linecap="round" style="animation-delay:{i * .35:.2f}s"/>'
        for i, (w, v) in enumerate(((34, 22), (46, 14), (28, 30), (40, 18), (32, 26))))
    css = """.coin { animation: flow 5.1s linear infinite }
      .row { animation: post 5.1s ease-in-out infinite; transform-box: fill-box; transform-origin: right }"""
    frames = ("@keyframes flow { from { offset-distance: 0% } to { offset-distance: 100% } }"
              "@keyframes post { 0%, 100% { transform: scaleX(.55) } 50% { transform: scaleX(1) } }")
    return (f'{lines}{coins}<rect x="262" y="22" width="124" height="100" rx="10" fill="{c["panel"]}" '
            f'stroke="{c["edge"]}"/>{rows}'), css, frames


def agentos(c):
    """A workflow with a run passing through it."""
    wires = ["M92 72C130 72 122 40 160 40", "M92 72C130 72 122 104 160 104",
             "M238 40C276 40 268 72 306 72", "M238 104C276 104 268 72 306 72"]
    out = "".join(f'<path d="{w}" fill="none" stroke="{c["line"]}" stroke-width="1.8"/>'
                  f'<path class="run" d="{w}" fill="none" stroke="{c["lit"]}" stroke-width="3" pathLength="100" '
                  f'stroke-linecap="round" style="animation-delay:{(i // 2) * .9:.1f}s"/>' for i, w in enumerate(wires))
    for i, (x, y, w) in enumerate(((22, 72, 70), (160, 40, 78), (160, 104, 78), (306, 72, 82))):
        delay = (0, .8, .8, 1.8)[i]
        out += (f'<rect x="{x}" y="{y - 19}" width="{w}" height="38" rx="9" fill="{c["panel"]}" stroke="{c["edge"]}"/>'
                f'<circle cx="{x + 18}" cy="{y}" r="6" fill="{c["rock"]}"/>'
                f'<circle class="on" cx="{x + 18}" cy="{y}" r="6" fill="{c["lit"]}" style="animation-delay:{delay}s"/>'
                f'<path d="M{x + 32} {y}h{w - 46}" stroke="{c["soft"]}" stroke-width="4" stroke-linecap="round" opacity=".45"/>')
    css = """.run { stroke-dasharray: 26 200; animation: run 4.2s ease-in-out infinite backwards }
      .on { animation: on 4.2s ease-out infinite backwards }"""
    frames = ("@keyframes run { 0% { stroke-dashoffset: 27 } 24%, 100% { stroke-dashoffset: -101 } }"
              "@keyframes on { 0% { opacity: 0 } 8%, 45% { opacity: 1 } 70%, 100% { opacity: 0 } }")
    return out, css, frames


def netscope(c):
    """The 32 bits of an IPv4 address, with the subnet prefix sliding along."""
    cells = [(26 + i * 10.6 + (i // 8) * 8, i) for i in range(32)]
    def bits(fill, extra=""):
        return "".join(f'<rect x="{x:.1f}" y="{50 - 14 * abs(math.sin(i * 1.9)):.1f}" width="7.6" '
                       f'height="{44 + 28 * abs(math.sin(i * 1.9)):.1f}" rx="3.8" fill="{fill}"{extra}/>' for x, i in cells)
    ends = [cells[n - 1][0] + 9.1 for n in (24, 16, 8, 20)]
    css = f""".prefix {{ animation: prefix 12s cubic-bezier(.65, 0, .35, 1) infinite }}"""
    stops = "".join(f"{a}%, {b}% {{ transform: translateX({e - ends[0]:.1f}px) }}"
                    for (a, b), e in zip(((0, 17), (25, 42), (50, 67), (75, 92)), ends[:4]))
    frames = f"@keyframes prefix {{ {stops} 100% {{ transform: none }} }}"
    return (f'<clipPath id="p"><path class="prefix" d="M-400 0H{ends[0]:.1f}V150H-400z"/></clipPath>'
            f'{bits(c["line"], " opacity=\".6\"")}<g clip-path="url(#p)">{bits(c["lit"])}</g>'
            f'<path class="prefix" d="M{ends[0]:.1f} 22V122" stroke="{c["ink"]}" stroke-width="1.8" stroke-linecap="round"/>'
            ), css, frames


PROJECTS = [
    ("suna", "Suna", "Kotlin", suna,
     ("Music and video player for Android.", "Keeps playing with the screen off.")),
    ("agentos", "AgentOS", "TypeScript", agentos,
     ("Visual workflows for the apps you use,", "with AI steps and a history of every run.")),
    ("kharcha", "Kharcha", "Kotlin", kharcha,
     ("Offline expense tracker made for Nepal.", "Cash, eSewa and NIC ASIA in one ledger.")),
    ("netscope", "NetScope", "TypeScript, Python", netscope,
     ("A hands-on lab for learning networks:", "DNS, subnets and HTTP, step by step.")),
]


def card(c, title, stack, art, lines):
    shapes, css, frames = art(c)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 415 246" width="415" height="246">
<style>
text {{ font-family: {FONT} }}
@media (prefers-reduced-motion: no-preference) {{ {css} }}
{frames}
</style>
<linearGradient id="bg" x2="0" y2="1"><stop stop-color="{c['top']}"/><stop offset="1" stop-color="{c['low']}"/></linearGradient>
<clipPath id="card"><rect x="1" y="1" width="413" height="238" rx="14"/></clipPath>
<clipPath id="art"><path d="M0 0H415V144H0z"/></clipPath>
<g clip-path="url(#card)"><path fill="url(#bg)" d="M0 0H415V240H0z"/><g clip-path="url(#art)">{shapes}</g></g>
<rect x="1" y="1" width="413" height="238" rx="14" fill="none" stroke="{c['edge']}"/>
<text x="22" y="176" font-size="20" font-weight="600" fill="{c['ink']}">{escape(title)}</text>
<text x="393" y="176" font-size="14" text-anchor="end" fill="{c['soft']}">{escape(stack)}</text>
<text x="22" y="201" font-size="15" fill="{c['soft']}">{escape(lines[0])}</text>
<text x="22" y="222" font-size="15" fill="{c['soft']}">{escape(lines[1])}</text>
</svg>
"""


def icon(name, theme, x, y, size):
    path = ASSETS / "icons" / f"{name}-dark.svg"
    if theme == "light" or not path.exists():
        path = ASSETS / "icons" / f"{name}.svg"
    svg = re.sub(r"<title>.*?</title>", "", path.read_text(encoding="utf-8"))
    head, rest = re.search(r"<svg[^>]*>", svg).group(0), svg[re.search(r"<svg[^>]*>", svg).end():]
    head = re.sub(r'\s(?:width|height|role)="[^"]*"', "", head)
    return head.replace("<svg", f'<svg x="{x}" y="{y}" width="{size}" height="{size}"', 1) + rest.strip()


def glint(c, delay, reach):
    """A band of light that crosses every tile in turn, like the scene's sunrise."""
    return (f"""@media (prefers-reduced-motion: no-preference) {{ #g-band {{ animation: g 9s {delay:.2f}s ease-in-out infinite backwards }} }}
@keyframes g {{ from {{ transform: translateX(0) }} 14%, to {{ transform: translateX({reach}px) }} }}""",
            f'<linearGradient id="g-fill"><stop stop-color="{c["glint"]}" stop-opacity="0"/><stop offset=".5" '
            f'stop-color="{c["glint"]}" stop-opacity="{c["glint_opacity"]}"/><stop offset="1" '
            f'stop-color="{c["glint"]}" stop-opacity="0"/></linearGradient>')


def tile(c, theme, index, name, label):
    css, defs = glint(c, .4 + index * .11, 130)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 76 92" width="76" height="92">
<style>{css}</style>{defs}
<clipPath id="g-clip"><rect x="11" y="4" width="54" height="54" rx="14"/></clipPath>
<rect x="11" y="4" width="54" height="54" rx="14" fill="{c['tile']}"/>
<g clip-path="url(#g-clip)"><path id="g-band" d="M-34 4h30l-14 54h-30z" fill="url(#g-fill)"/></g>
<rect x="11.5" y="4.5" width="53" height="53" rx="13.5" fill="none" stroke="{c['edge']}"/>
{icon(name, theme, 24, 17, 28)}
<text x="38" y="76" text-anchor="middle" font-family='{FONT}' font-size="12" fill="{c['ink']}">{escape(label)}</text>
</svg>
"""


def button(c, theme, index, name, label, width):
    css, defs = glint(c, .1 + index * .15, width + 80)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 40" width="{width}" height="40">
<style>{css}</style>{defs}
<clipPath id="g-clip"><rect width="{width}" height="40" rx="12"/></clipPath>
<rect width="{width}" height="40" rx="12" fill="{c['tile']}"/>
<g clip-path="url(#g-clip)"><path id="g-band" d="M-44 0h34l-12 40h-34z" fill="url(#g-fill)"/></g>
<rect x=".5" y=".5" width="{width - 1}" height="39" rx="11.5" fill="none" stroke="{c['edge']}"/>
{icon(name, theme, 14, 11, 18)}
<text x="41" y="25.5" font-family='{FONT}' font-size="15" font-weight="500" fill="{c['ink']}">{escape(label)}</text>
</svg>
"""


def main():
    for folder in ("cards", "tools", "links"):
        (ASSETS / folder).mkdir(exist_ok=True)
    for theme, c in THEMES.items():
        for slug, title, stack, art, lines in PROJECTS:
            (ASSETS / "cards" / f"{slug}-{theme}.svg").write_text(card(c, title, stack, art, lines), encoding="utf-8")
        for i, (name, label) in enumerate(TOOLS):
            (ASSETS / "tools" / f"{name}-{theme}.svg").write_text(tile(c, theme, i, name, label), encoding="utf-8")
        for i, (name, label, width) in enumerate(LINKS):
            (ASSETS / "links" / f"{name}-{theme}.svg").write_text(button(c, theme, i, name, label, width), encoding="utf-8")


if __name__ == "__main__":
    main()
