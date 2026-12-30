"""Render the profile from the public contribution calendar."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import json, math, os, random, urllib.request
from PIL import Image, ImageDraw

TZ = timezone(timedelta(hours=5))
TARGET = datetime(2027, 1, 1, tzinfo=TZ)


def calendar():
    query = """{user(login:"oldiberezkoo"){contributionsCollection{
 contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query}).encode(),
        {
            "Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        weeks = json.load(response)["data"]["user"]["contributionsCollection"][
            "contributionCalendar"
        ]["weeks"]
    return {
        day["date"]: day["contributionCount"]
        for week in weeks
        for day in week["contributionDays"]
    }


def save(name, frames, delay):
    frames[0].save(name + ".png")
    frames[0].save(
        name + ".gif", save_all=True, append_images=frames[1:], duration=delay, loop=0
    )


def banner(mode, count):
    base = Image.open("art/" + mode + ".png").convert("RGB")
    rng = random.Random(27)
    lights = json.loads(Path("art/lights.json").read_text())
    rng.shuffle(lights)
    # Logarithmic scale so a few active days are visible too.
    bulbs = (
        lights[: round(len(lights) * min(1, math.log1p(count) / math.log(3001)))]
        if mode != "quiet"
        else []
    )
    flakes = [
        (rng.randrange(480), rng.randrange(36), rng.choice([1, 1, 2]))
        for _ in range(37)
    ]
    frames = []
    for n in range(48):
        f = base.copy()
        p = ImageDraw.Draw(f)
        for x, y, c, a in bulbs:
            p.rectangle((x - 1, y - 1, x + 1, y + 1), c)
            if (n + a) % 24 < 6:
                p.line((x - 2, y, x + 2, y), "#fffcdc")
                p.line((x, y - 2, x, y + 2), "#fffcdc")
        for x, y, v in flakes:
            x += round(3 * math.sin((n + y) * math.pi / 24))
            for i in range(4):
                b = (y + i * 36 + n * 3 * v // 4) % 144
                if 18 < x < 259 and 24 < b < 110:
                    continue
                p.rectangle(
                    (x, b, x + v - 1, b + v - 1), "#d2ecff" if v == 2 else "#83a6c8"
                )
        if mode == "party":
            for x, y, offset, color in [
                (291, 31, 12, "#ffbe61"),
                (446, 79, 0, "#ff869b"),
                (229, 20, 16, "#82ffde"),
            ]:
                t = ((n + offset) % 24) / 24
                for k in range(20):
                    a = k * math.pi / 10
                    for j in range(3):
                        u = t - j * 0.085
                        if 0 < u < 0.96 - j * 0.09:
                            radius = (23 + k % 2 * 5) * math.sqrt(u)
                            p.point(
                                (
                                    round(x + radius * math.cos(a)),
                                    round(y + radius * math.sin(a) + 10 * u * u),
                                ),
                                color if j else "#fff9da",
                            )
        frames.append(f.resize((960, 288), 0))
    save("winter", frames, 100)


def snake(days):
    # Follow a continuous zigzag through the calendar, Sunday at the top.
    keys = sorted(days)
    first = datetime.fromisoformat(keys[0])
    offset = (first.weekday() + 1) % 7
    cells = {divmod(i + offset, 7): days[key] for i, key in enumerate(keys)}
    cols = max(x for x, y in cells) + 1
    path = sorted(cells, key=lambda pt: (pt[0], pt[1] if pt[0] % 2 == 0 else -pt[1]))

    def pos(pt):
        return (480 - cols * 9 + 18 * pt[0] + 2, 12 + 18 * pt[1])

    def tile(p, pt, color):
        x, y = pos(pt)
        p.rounded_rectangle((x, y, x + 13, y + 13), 3, color)

    base = Image.new("RGB", (960, 146), "#09132b")
    p = ImageDraw.Draw(base)
    for pt, c in cells.items():
        tile(
            p,
            pt,
            ["#192c49", "#20536b", "#258888", "#46cbac", "#a3ffe1"][
                sum(c >= v for v in [1, 5, 15, 40])
            ],
        )
    frames = [base.copy()]
    for i, pt in enumerate(path):
        tile(p, pt, "#192c49")
        if i % 2 and i < len(path) - 1:
            continue
        f = base.copy()
        q = ImageDraw.Draw(f)
        for j, part in enumerate(path[max(0, i - 7) : i + 1]):
            tile(q, part, ["#ff667d", "#ffe09d", "#63eac6"][j % 3])
        tile(q, pt, "#fff4ce")
        x, y = pos(pt)
        for a in (3, 9):
            q.rectangle((x + a, y + 5, x + a + 1, y + 7), "#132443")
        frames.append(f)
    save("snake", frames, [2300] + [100] * (len(frames) - 1))


def snowman():
    frames = []
    for i in range(12):
        f = Image.new("RGB", (32, 32), "#101e39")
        p = ImageDraw.Draw(f)
        for x, y in [(4, 2), (24, 7), (29, 25), (7, 18)]:
            p.point((x, (y + i * 3) % 12), "#fffaff")
        p.line((9, 21, 4, 16), "#ffc07a", 2)
        p.line((21, 21, 27 + round(3 * math.sin(i * math.pi / 6)), 13), "#ffc07a", 2)
        p.ellipse((7, 15, 23, 30), "#d7f6ff")
        p.ellipse((9, 6, 21, 18), "#ffffff")
        p.rectangle((9, 16, 22, 18), "#ef4266")
        p.rectangle((18, 17, 20, 23), "#ef4266")
        p.rectangle((8, 6, 22, 8), "#49c7c2")
        p.rectangle((11, 2, 19, 5), "#148d96")
        for pt in [(12, 11), (18, 11), (15, 22), (15, 26)]:
            p.point(pt, "#09132b")
        p.line((15, 13, 18, 13), "#ff9226", 2)
        frames.append(f.resize((96, 96), 0))
    save("snowman", frames, 140)


def picture(name, alt, width="100%"):
    return f'<picture><source media="(prefers-reduced-motion: reduce)" srcset="./{name}.png"><img src="./{name}.gif" width="{width}" alt="{alt}"></picture>'


def render(now, days):
    if len(days) < 360:
        raise ValueError("Incomplete calendar")
    mode = (
        "eve"
        if now < TARGET
        else "party" if now < TARGET + timedelta(days=1) else "quiet"
    )
    recent = sum(days[k] for k in sorted(days)[-30:])
    banner(mode, recent)
    snake(days)
    snowman()
    lines = [
        picture(
            "winter",
            {
                "eve": "oldiberezkoo — Loading 2027",
                "party": "oldiberezkoo — Happy New Year, 2027!",
                "quiet": "oldiberezkoo — Winter in the mountains",
            }[mode],
        )
    ]
    if mode == "eve":
        hours = math.ceil((TARGET - now).total_seconds() / 3600)
        lines.append(
            f'<p align="center"><code>2027 in ~{hours}h · Tashkent · {now:%d %b, %H:%M}</code></p>'
        )
    stats = (
        f"**{sum(days.values()):,} contributions** · {recent:,} in the last 30 days"
        + (" · More activity lights up the tree" if mode != "quiet" else "")
    )
    readme = Path("README.md")
    text = readme.read_text(encoding="utf-8")
    for key, value in [("banner", "\n\n".join(lines)), ("stats", stats)]:
        start, end = f"<!-- {key} -->", f"<!-- /{key} -->"
        before, rest = text.split(start)
        _, after = rest.split(end)
        text = before + start + "\n" + value + "\n" + end + after
    readme.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    render(datetime.now(TZ), calendar())
