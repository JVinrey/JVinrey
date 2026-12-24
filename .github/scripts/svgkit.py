"""Shared pieces of the profile images: colors, embedded fonts and the file writer.

GitHub shows each SVG as an image, so nothing external can load inside it: fonts are
embedded. Every animation starts from a readable still frame, which is what people who
ask for reduced motion see.
"""
import base64
import math
import re
import urllib.parse
import urllib.request
from functools import lru_cache
from html import escape
from pathlib import Path

BG, PANEL, LINE = "#0a0a0f", "#10121c", "#232842"
ORANGE, BLUE, CYAN = "#ff6b35", "#00aaff", "#00d4ff"
# Lightning.
VOLT, ICE = "#3aa8ff", "#86dcff"
TEXT, MUTED = "#e8ecf8", "#8f97b3"
BROWSER = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130.0 Safari/537.36"


@lru_cache(maxsize=None)
def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": BROWSER})
    return urllib.request.urlopen(request, timeout=30).read()


def font(family, weight, alias, chars):
    """Embed only the characters in use, so each file stays small."""
    text = urllib.parse.quote("".join(sorted(set(chars))))
    css = fetch(f"https://fonts.googleapis.com/css2?family={family.replace(' ', '+')}:wght@{weight}&text={text}").decode()
    data = base64.b64encode(fetch(re.search(r"url\((https:[^)]+)\)", css).group(1))).decode()
    return f"@font-face{{font-family:{alias};src:url(data:font/woff2;base64,{data}) format('woff2')}}"


def fonts(body):
    chars = re.sub(r"<[^>]+>", "", body)
    chars = chars.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&#x27;", "'")
    return font("Space Grotesk", 700, "Title", chars) + font("Share Tech Mono", 400, "Mono", chars)


BASE = """
.t{font-family:Title,'Segoe UI',sans-serif;font-weight:700}
.m{font-family:Mono,Consolas,monospace}
@keyframes twinkle{from{opacity:.12}to{opacity:.95}}
.st{animation:twinkle 3s infinite alternate ease-in-out}
"""
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def write(out, name, width, height, label, body, css="", defs="", radius=14, embed=True):
    frame = f'<clipPath id="frame"><rect width="{width}" height="{height}" rx="{radius}"/></clipPath>'
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(label)}">'
        f"<defs><style>{fonts(body) if embed else ''}{BASE}{css}{STILL}</style>{frame}{defs}</defs>"
        f'<g clip-path="url(#frame)">{body}</g></svg>'
    )
    path = Path(out) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(svg, encoding="utf-8", newline="\n")
    print(f"{name}: {len(svg) // 1024} KB")


# Two soft flickers and a long rest: far below the three flashes per second that can harm.
BOLT_CSS = "@keyframes bolt{0%,100%{opacity:0}1%{opacity:1}5%{opacity:.45}8%{opacity:1}20%{opacity:.85}30%{opacity:0}}.bolt{opacity:0;animation:bolt infinite}"


def bolt(rng, x1, y1, x2, y2, seconds, delay, width=2.2, branches=2):
    """A forked lightning bolt between two points."""
    points, spread = [(x1, y1), (x2, y2)], math.hypot(x2 - x1, y2 - y1) * .16
    for _ in range(4):
        split = []
        for (a, b), (c, d) in zip(points, points[1:]):
            split += [(a, b), ((a + c) / 2 + rng.uniform(-spread, spread), (b + d) / 2 + rng.uniform(-spread, spread) * .5)]
        points, spread = split + [points[-1]], spread * .52
    path = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in points)
    for _ in range(branches):
        x, y = points[rng.randint(3, len(points) - 4)]
        side = rng.choice([-1, 1])
        path += f"M{x:.1f} {y:.1f}"
        for _ in range(4):
            x, y = x + side * rng.uniform(4, 15), y + rng.uniform(3, 15)
            path += f"L{x:.1f} {y:.1f}"
    return (
        f'<g class="bolt" fill="none" stroke-linejoin="round" style="animation-duration:{seconds}s;animation-delay:{delay}s">'
        f'<path d="{path}" stroke="{VOLT}" stroke-opacity=".16" stroke-width="{width * 9}"/><path d="{path}" stroke="{VOLT}" stroke-opacity=".45" stroke-width="{width * 4}"/><path d="{path}" stroke="{ICE}" stroke-width="{width * 1.7}"/><path d="{path}" stroke="#fff" stroke-width="{width * .7}"/></g>'
    )
