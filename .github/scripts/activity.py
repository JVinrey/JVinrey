"""Draw the streak, the contributions of the last year and the languages of the public repositories.

Usage: python activity.py <user> <output folder>
Asks GitHub through `gh`, which is already installed on its runners and reads GH_TOKEN there.
"""
import json
import subprocess
import sys
from collections import Counter
from html import escape

from svgkit import BG, CYAN, LINE, MUTED, ORANGE, TEXT, write

BLUE_LABEL, PURPLE_LABEL = "#70a5fd", "#bf91f3"
LEVELS = ["#161a2a", "#0c3a66", "#0070b3", "#00b4ea", ORANGE]
MONTHS = "ene feb mar abr may jun jul ago sep oct nov dic".split()
CALENDAR = "contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}"


def ask(login, fields):
    query = "query($login:String!){user(login:$login){" + fields + "}}"
    answer = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}", "-f", f"login={login}"], capture_output=True, check=True)
    return json.loads(answer.stdout)["data"]["user"]


def days_of(calendar):
    return [day for week in calendar["weeks"] for day in week["contributionDays"]]


def load(login):
    user = ask(login, "createdAt contributionsCollection{" + CALENDAR + "} repositories(first:100,privacy:PUBLIC,isFork:false,ownerAffiliations:OWNER){nodes{primaryLanguage{name color}}}")
    today = days_of(user["contributionsCollection"]["contributionCalendar"])[-1]["date"]
    years = range(int(user["createdAt"][:4]), int(today[:4]) + 1)
    past = ask(login, " ".join(f'y{year}:contributionsCollection(from:"{year}-01-01T00:00:00Z",to:"{year}-12-31T23:59:59Z"){{{CALENDAR}}}' for year in years))
    user["days"] = [day for year in years for day in days_of(past[f"y{year}"]["contributionCalendar"]) if day["date"] <= today]
    return user


def streaks(days):
    """Return the current and the longest runs of days. Today only counts once it has contributions."""
    if not days[-1]["contributionCount"]:
        days = days[:-1]
    run, best = [], []
    for day in days:
        run = run + [day] if day["contributionCount"] else []
        if len(run) > len(best):
            best = run
    return run, best


def short(date, year=False):
    return f"{int(date[8:])} {MONTHS[int(date[5:7]) - 1]}" + (f" {date[:4]}" if year else "")


def span(run):
    return f"{short(run[0]['date'])} – {short(run[-1]['date'])}" if run else "Empieza hoy"


def thousands(number):
    return f"{number:,}".replace(",", ".")


FLAME = (
    f'<g class="flame"><path d="M12 0C13.4 5.4 20 8 20 15.4a8 8 0 0 1-16 0C4 11 7 9.6 7.6 6c1.7 1.4 2.4 3 2.4 4.8C12.2 8.4 12.8 4 12 0z" fill="{ORANGE}"/>'
    '<path class="core" d="M12.2 11.6c.6 2.4 3.4 3.2 3.4 6a3.5 3.5 0 0 1-7 0c0-2.4 2.6-3.4 3.6-6z" fill="#ffd27a"/></g>'
)


def streak_panel(width, small, user):
    """Total, current streak inside a ring with a flame, and longest streak."""
    current, best = streaks(user["days"])
    total = sum(day["contributionCount"] for day in user["days"])
    column, middle, ring = width / 3, width / 2, 40 if small else 48
    top = 30 + ring
    label, date = (13.5, 12) if small else (17, 14)
    sides = [
        (column / 2, thousands(total), "Contribuciones" if small else "Contribuciones totales", f"{short(user['createdAt'][:10], True)} – hoy"),
        (width - column / 2, str(len(best)), "Mejor racha", span(best)),
    ]
    body = "".join(
        f'<g class="up" style="animation-delay:{index * .3:.1f}s"><text class="t" x="{x:.0f}" y="{top + 12}" font-size="{30 if small else 40}" fill="{TEXT}" text-anchor="middle">{number}</text>'
        f'<text class="m" x="{x:.0f}" y="{top + 44}" font-size="{label}" fill="{BLUE_LABEL}" text-anchor="middle">{name}</text>'
        f'<text class="m" x="{x:.0f}" y="{top + 70}" font-size="{date}" fill="{MUTED}" text-anchor="middle">{when}</text></g>'
        for index, (x, number, name, when) in enumerate(sides)
    )
    length = 6.2832 * ring
    body += (
        f'<path d="M{column:.0f} 28v{top + ring + 34}M{column * 2:.0f} 28v{top + ring + 34}" stroke="{LINE}" stroke-width="1.5"/>'
        f'<circle class="halo" cx="{middle}" cy="{top}" r="{ring + 5}" fill="none" stroke="{CYAN}" stroke-width="10" opacity=".12"/>'
        f'<g mask="url(#gap)"><circle class="ring" cx="{middle}" cy="{top}" r="{ring}" fill="none" stroke="{CYAN}" stroke-width="6" stroke-dasharray="{length:.0f}" transform="rotate(-90 {middle} {top})"/></g>'
        f'<g transform="translate({middle - 15} {top - ring - 18}) scale(1.25)">{FLAME}</g>'
        f'<g class="up" style="animation-delay:.15s"><text class="t" x="{middle}" y="{top + 13}" font-size="{34 if small else 38}" fill="#fff" text-anchor="middle">{len(current)}</text></g>'
        f'<text class="m" x="{middle}" y="{top + ring + 32}" font-size="{label}" fill="{PURPLE_LABEL}" text-anchor="middle">Racha actual</text>'
        f'<text class="m" x="{middle}" y="{top + ring + 55}" font-size="{date}" fill="{MUTED}" text-anchor="middle">{span(current)}</text>'
    )
    css = (
        f"@keyframes ring{{from{{stroke-dashoffset:{length:.0f}}}}}.ring{{animation:ring 1.6s .2s both ease-out}}"
        "@keyframes halo{50%{opacity:.34}}.halo{animation:halo 2.4s infinite ease-in-out}"
        "@keyframes flame{0%,100%{transform:none}25%{transform:scale(1.06,.94) rotate(-3deg)}50%{transform:scale(.95,1.1)}75%{transform:scale(1.04,.97) rotate(3deg)}}.flame{transform-origin:12px 23px;animation:flame .9s infinite ease-in-out}"
        "@keyframes core{50%{transform:scale(.8,1.12)}}.core{transform-origin:12px 21px;animation:core .55s infinite ease-in-out}"
    )
    defs = f'<mask id="gap"><rect width="{width}" height="{top * 2 + 40}" fill="#fff"/><circle cx="{middle}" cy="{top - ring}" r="20" fill="#000"/></mask>'
    words = f"{thousands(total)} contribuciones totales. Racha actual de {len(current)} días, mejor racha de {len(best)} días."
    return body, css, defs, words, top + ring + 76


def level(count, limits):
    return 0 if not count else 1 + sum(count > limit for limit in limits)


def draw(out, name, width, shown, user):
    calendar = user["contributionsCollection"]["contributionCalendar"]
    active = sorted(day["contributionCount"] for day in days_of(calendar) if day["contributionCount"]) or [1]
    limits = [active[int(len(active) * share)] for share in (.3, .6, .88)]
    side, small = 26, width < 600
    weeks = calendar["weeks"][-shown:]
    pitch = (width - side * 2) / len(weeks)
    panel, panel_css, panel_defs, words, panel_end = streak_panel(width, small, user)
    cell, top = pitch * .8, panel_end + 66
    total = thousands(calendar["totalContributions"])
    body = (
        f'<rect x=".5" y=".5" width="{width - 1}" height="100%" rx="14" fill="{BG}"/>{panel}<path d="M{side} {panel_end}H{width - side}" stroke="{LINE}" stroke-width="1.5"/>'
        f'<text class="m" x="{side}" y="{panel_end + 30}" font-size="13.5" fill="{MUTED}"><tspan fill="{ORANGE}">{total}</tspan> contribuciones en el último año, en {len(active)} días</text>'
    )
    month = None
    for column, week in enumerate(weeks):
        x = side + column * pitch
        first = int(week["contributionDays"][0]["date"][5:7])
        if first != month and column < len(weeks) - 2 and (month is not None or column == 0):
            body += f'<text class="m" x="{x:.1f}" y="{top - 9}" font-size="12.5" fill="{MUTED}">{MONTHS[first - 1]}</text>'
        month = first
        cells = "".join(
            f'<rect x="{x:.1f}" y="{top + day["weekday"] * pitch:.1f}" width="{cell:.1f}" height="{cell:.1f}" rx="{cell * .24:.1f}" fill="{LEVELS[level(day["contributionCount"], limits)]}"/>'
            for day in week["contributionDays"]
        )
        body += f'<g class="week" style="animation-delay:{column * 1.1 / len(weeks):.2f}s">{cells}</g>'
    grid_end = top + pitch * 7
    body += f'<rect class="sweep" x="-90" y="{top - 4}" width="90" height="{pitch * 7 + 4:.0f}" fill="url(#glow)"/>'

    colors, count = {}, Counter()
    for repo in user["repositories"]["nodes"]:
        language = repo["primaryLanguage"]
        if language:
            count[language["name"]] += 1
            colors[language["name"]] = language["color"] or MUTED
    languages, repos = count.most_common(5), sum(count.values()) or 1
    bar, x, legend, start = grid_end + 24, side, "", side
    used = sum(amount for _, amount in languages) or 1
    body += f'<text class="m" x="{side}" y="{bar:.0f}" font-size="13.5" fill="{MUTED}">Lenguajes de mis proyectos públicos</text><g class="bar" style="transform-origin:{side}px 0">'
    for language, amount in languages:
        part = (width - side * 2) * amount / used
        body += f'<rect x="{x:.1f}" y="{bar + 13:.0f}" width="{part - 3:.1f}" height="9" rx="4.5" fill="{colors[language]}"/>'
        x += part
    body += "</g>"
    line = bar + 46
    for language, _ in languages:
        room = len(language) * 8 + 34
        if start + room > width - side:
            start, line = side, line + 22
        legend += f'<circle cx="{start + 5}" cy="{line - 4:.0f}" r="5" fill="{colors[language]}"/><text class="m" x="{start + 16}" y="{line:.0f}" font-size="14" fill="{TEXT}">{escape(language)}</text>'
        start += room
    height = int(line + 24)
    body += legend + f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="14" fill="none" stroke="{LINE}"/>'
    css = (
        panel_css + "@keyframes up{from{transform:translateY(12px);opacity:0}}.up{animation:up .7s both ease-out}"
        "@keyframes week{from{transform:translateY(-10px);opacity:0}}.week{animation:week .5s both ease-out}"
        "@keyframes bar{from{transform:scaleX(0)}}.bar{animation:bar 1.2s .5s both ease-out}"
        f"@keyframes sweep{{0%,30%{{transform:none}}75%,100%{{transform:translateX({width + 180}px)}}}}.sweep{{animation:sweep 6s 1.5s infinite ease-in-out}}"
    )
    defs = panel_defs + '<linearGradient id="glow"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".6" stop-color="#cfeeff" stop-opacity=".26"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    label = f"{words} {total} en el último año. Lenguajes: {', '.join(name for name, _ in languages)}."
    write(out, name, width, height, label, body, css, defs)


if __name__ == "__main__":
    data = load(sys.argv[1])
    draw(sys.argv[2], "activity.svg", 900, 53, data)
    draw(sys.argv[2], "activity-mobile.svg", 480, 26, data)
