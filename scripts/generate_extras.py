"""Build the skyline, contribution snake and commit-time chart from public data."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from generate_activity import PALETTES, ROOT, level

ASSETS = ROOT / "assets"
MYT = timezone(timedelta(hours=8))


def calendar():
    tree = ET.parse(ASSETS / "activity-fixed-light.svg")
    days = {date.fromisoformat(n.get("data-date")): int(n.get("data-count"))
            for n in tree.findall(".//*[@data-date]")}
    if len(days) != 365 or (max(days) - min(days)).days != 364:
        raise ValueError("Incomplete calendar")
    return days


def commit_times():
    url = ("https://api.github.com/search/commits?q=author%3APepper161+is%3Apublic"
           "&sort=author-date&order=desc&per_page=100")
    with urlopen(Request(url, headers={"User-Agent": "Pepper161-profile"}), timeout=25) as resp:
        data = json.load(resp)
    if data["incomplete_results"] or len(data["items"]) != 100:
        raise ValueError("Incomplete search results")
    return [datetime.fromisoformat(i["commit"]["author"]["date"]).astimezone(MYT)
            for i in data["items"]]


def frame(width, height, title, body, theme):
    bg, edge, fg, _, _ = PALETTES[theme]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}"><title>{title}</title>'
           f'<rect x=".5" y=".5" width="{width-1}" height="{height-1}" rx="10" '
           f'fill="{bg}" stroke="{edge}"/>'
           f'<g fill="{fg}" font-family="Segoe UI,system-ui,sans-serif">')
    return svg + "\n".join(body) + "</g></svg>\n"


def habits(times, theme):
    _, _, _, muted, _ = PALETTES[theme]
    accent = "#087e85" if theme == "light" else "#49d9c3"
    body = ['<text x="19" y="30" font-size="18" font-weight="600">Commit rhythm</text>',
            f'<text x="320" y="29" text-anchor="end" fill="{muted}" font-size="11">UTC+8</text>']
    hours = Counter(t.hour for t in times)
    for hour in range(24):
        x = 20 + hour * 12.55
        h = max(2, round(57 * hours[hour] / max(hours.values())))
        color = accent if hours[hour] else muted
        body.append(f'<rect x="{x:.1f}" y="{104-h}" width="9" height="{h}" rx="2" fill="{color}"/>')
        if hour % 4 == 0:
            body.append(f'<text x="{x:.1f}" y="119" font-size="10" fill="{muted}">{hour:02d}</text>')
    days = Counter(t.weekday() for t in times)
    for i, name in enumerate("Mon Tue Wed Thu Fri Sat Sun".split()):
        x = 40 + 43*i
        color = accent if days[i] == max(days.values()) else "inherit"
        body.append(f'<g text-anchor="middle" fill="{color}"><text x="{x}" y="154" font-size="17" '
                    f'font-weight="600">{days[i]}</text><text x="{x}" y="172" font-size="11">{name}</text></g>')
    return frame(340, 200, "Last 100 public commits by hour and weekday", body, theme)


def skyline(days, theme):
    _, _, _, muted, _ = PALETTES[theme]
    tops = ["#dce7ee", "#82decf", "#48cbbd", "#55b4fc", "#ffc465"]
    if theme == "dark":
        tops[0] = "#293849"
    body = ['<text x="26" y="33" font-size="19" font-weight="600">Contribution skyline</text>',
            f'<text x="832" y="32" fill="{muted}" font-size="13" text-anchor="end">'
            f'{min(days)} – {max(days)}</text>']
    # Project the week and weekday axes onto a shallow oblique grid.
    start = min(days) - timedelta(days=(min(days).weekday()+1) % 7)
    for day, count in sorted(days.items()):
        week, row = divmod((day-start).days, 7)
        x, y = 95 + 13*week - 10*row, 150 + 4*week//5 + 9*row
        h = (3, 14, 31, 55, 88)[level(count)]
        body.append(f'<g transform="translate({x} {y-h})" fill="{tops[level(count)]}">'
                    f'<title>{day} · {count}</title>'
                    f'<path d="M0 0l12 1-9 8-12-1z"/>'
                    f'<path d="M-9 8l12 1v{h}l-12-1zM3 9l9-8v{h}l-9 8z"/>'
                    f'<path d="M-9 8l12 1v{h}l-12-1z" fill="#07395c" opacity=".27"/>'
                    f'<path d="M3 9l9-8v{h}l-9 8z" fill="#082543" opacity=".54"/></g>')
    for i, label in enumerate(["0", "1–2", "3–5", "6–10", "11+"]):
        x = 255 + i*78
        body.append(f'<circle cx="{x}" cy="275" r="6" fill="{tops[i]}"/>'
                    f'<text x="{x+13}" y="280" font-size="13">{label}</text>')
    return frame(860, 300, "One tower per day, fixed contribution levels", body, theme)


def snake(days, theme, motion):
    _, _, _, _, colors = PALETTES[theme]
    start = min(days) - timedelta(days=(min(days).weekday()+1) % 7)
    cols = (max(days)-start).days//7 + 1
    left = (860 - (cols-1)*15)//2
    # Every move on the serpentine route is exactly one cell long.
    route = [(c, r) for r in range(7)
             for c in (range(cols) if r % 2 == 0 else reversed(range(cols)))]
    path = f"M{left-45} 28 L" + " ".join(f"{left+15*c} {28+15*r}" for c, r in route) + f" L{left+15*(cols+2)} 118"
    body = []
    for step, (c, r) in enumerate(route):
        day = start + timedelta(days=c*7+r)
        if day not in days:
            continue
        color = colors[level(days[day])]
        effect = ""
        if motion and days[day]:
            t = (step+3.1) / (len(route)+16)
            effect = (f'<animate attributeName="fill" values="{color};{colors[0]};{color}" '
                      f'keyTimes="0;{t:.6f};1" calcMode="discrete" dur="28s" repeatCount="indefinite"/>')
        body.append(f'<rect x="{left+15*c-6}" y="{22+15*r}" width="12" height="12" '
                    f'rx="3" fill="{color}">{effect}</rect>')
    for i in reversed(range(9)):
        color = "#ffac38" if i == 0 else ("#1575db" if theme == "light" else "#74bcff")
        if motion:
            end = (len(route)+5)/(len(route)+16)
            move = (f'<set attributeName="visibility" to="hidden" begin="0s" dur="{(i+.01)*28/(len(route)+16):.6f}s"/>'
                    f'<animateMotion path="{path}" dur="28s" begin="{i*28/(len(route)+16):.6f}s" '
                    f'keyPoints="0;1;1" keyTimes="0;{end:.6f};1" calcMode="linear" '
                    'rotate="auto" repeatCount="indefinite"/>')
        else:
            move = ""
        transform = "" if motion else f' transform="translate({left+15*(9-i)} 28)"'
        eyes = '<circle cx="3" cy="-3" r="1.6"/><circle cx="3" cy="3" r="1.6"/>' if not i else ""
        body.append(f'<g{transform} fill="#0d253e">{move}<circle r="{8-i*.48:.2f}" fill="{color}"/>{eyes}</g>')
    return frame(860, 146, "Contribution snake", body, theme)


def save(name, theme, svg):
    ET.fromstring(svg)
    (ASSETS / f"{name}-{theme}.svg").write_text(svg, encoding="utf-8", newline="\n")


def main():
    days = calendar()
    for theme in PALETTES:
        save("skyline", theme, skyline(days, theme))
        save("snake", theme, snake(days, theme, True))
        save("snake-still", theme, snake(days, theme, False))
    try:
        times = commit_times()
    except (OSError, ValueError, KeyError) as error:
        print(f"::warning::Keeping previous commit charts ({type(error).__name__})")
        return
    for theme in PALETTES:
        save("habits", theme, habits(times, theme))


if __name__ == "__main__":
    main()
