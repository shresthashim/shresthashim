"""Draw the tool tiles and link buttons used in README.md.

Run this by hand after changing a tool, a link or a colour:
    python3 scripts/tiles.py
Icons come from assets/icons. Output goes to assets/tools and assets/links. Standard library only.

Each SVG holds both palettes and follows the page's colour scheme. GitHub does
not switch <picture> sources inside a link, so the files switch themselves.
"""
import re
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT = '-apple-system, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif'

# Same sunrise and moonlight as scripts/ridge.py.
THEMES = {
    "light": dict(tile="#EEF3FA", edge="#C9D6E8", ink="#1D2D45", glint="#FFFFFF", glint_opacity=.95),
    "dark": dict(tile="#16213F", edge="#2B3B6B", ink="#EEF3FF", glint="#AFC3FF", glint_opacity=.22),
}

C = {key: f"var(--{key})" for key in THEMES["light"]}


def palette():
    light, dark = ("".join(f"--{k}:{v};" for k, v in THEMES[t].items()) for t in ("light", "dark"))
    return (f":root {{ {light} }} .dark {{ display: none }} "
            f"@media (prefers-color-scheme: dark) {{ :root {{ {dark} }} "
            f".dark {{ display: inline }} .light {{ display: none }} }}")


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


def icon(name, x, y, size):
    def load(path, cls):
        svg = re.sub(r"<title>.*?</title>", "", path.read_text(encoding="utf-8"))
        # Both versions share one document, so keep their gradient ids apart.
        svg = re.sub(r'\bid="([^"]+)"', rf'id="{cls}-\1"', svg)
        svg = re.sub(r"url\(#([^)]+)\)", rf"url(#{cls}-\1)", svg)
        svg = re.sub(r'href="#([^"]+)"', rf'href="#{cls}-\1"', svg)
        tag = re.search(r"<svg[^>]*>", svg)
        head = re.sub(r'\s(?:width|height|role)="[^"]*"', "", tag.group(0))
        head = head.replace("<svg", f'<svg class="{cls}" x="{x}" y="{y}" width="{size}" height="{size}"', 1)
        return head + svg[tag.end():].strip()

    light, dark = (ASSETS / "icons" / f"{name}{end}.svg" for end in ("", "-dark"))
    return load(light, "light") + load(dark, "dark") if dark.exists() else load(light, "icon")


def glint(c, delay, reach):
    """A band of light that crosses every tile in turn, like the scene's sunrise."""
    return (f"""@media (prefers-reduced-motion: no-preference) {{ #g-band {{ animation: g 9s {delay:.2f}s ease-in-out infinite backwards }} }}
@keyframes g {{ from {{ transform: translateX(0) }} 14%, to {{ transform: translateX({reach}px) }} }}""",
            f'<linearGradient id="g-fill"><stop stop-color="{c["glint"]}" stop-opacity="0"/><stop offset=".5" '
            f'stop-color="{c["glint"]}" stop-opacity="{c["glint_opacity"]}"/><stop offset="1" '
            f'stop-color="{c["glint"]}" stop-opacity="0"/></linearGradient>')


def tile(c, index, name, label):
    css, defs = glint(c, .4 + index * .11, 150)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 76 84" width="76" height="84">
<style>{palette()}
{css}</style>{defs}
<clipPath id="g-clip"><rect x="2" y="2" width="72" height="76" rx="14"/></clipPath>
<rect x="2" y="2" width="72" height="76" rx="14" fill="{c['tile']}"/>
<g clip-path="url(#g-clip)"><path id="g-band" d="M-44 2h32l-18 76h-32z" fill="url(#g-fill)"/></g>
<rect x="2.5" y="2.5" width="71" height="75" rx="13.5" fill="none" stroke="{c['edge']}"/>
{icon(name, 24, 15, 28)}
<text x="38" y="64" text-anchor="middle" font-family='{FONT}' font-size="11" fill="{c['ink']}">{escape(label)}</text>
</svg>
"""


def button(c, index, name, label, width):
    css, defs = glint(c, .1 + index * .15, width + 80)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 40" width="{width}" height="40">
<style>{palette()}
{css}</style>{defs}
<clipPath id="g-clip"><rect width="{width}" height="40" rx="12"/></clipPath>
<rect width="{width}" height="40" rx="12" fill="{c['tile']}"/>
<g clip-path="url(#g-clip)"><path id="g-band" d="M-44 0h34l-12 40h-34z" fill="url(#g-fill)"/></g>
<rect x=".5" y=".5" width="{width - 1}" height="39" rx="11.5" fill="none" stroke="{c['edge']}"/>
{icon(name, 14, 11, 18)}
<text x="41" y="25.5" font-family='{FONT}' font-size="15" font-weight="500" fill="{c['ink']}">{escape(label)}</text>
</svg>
"""


def main():
    for folder in ("tools", "links"):
        (ASSETS / folder).mkdir(exist_ok=True)
    for i, (name, label) in enumerate(TOOLS):
        (ASSETS / "tools" / f"{name}.svg").write_text(tile(C, i, name, label), encoding="utf-8")
    for i, (name, label, width) in enumerate(LINKS):
        (ASSETS / "links" / f"{name}.svg").write_text(button(C, i, name, label, width), encoding="utf-8")


if __name__ == "__main__":
    main()
