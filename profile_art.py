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
        scene = Image.open("art/forest.png").convert("RGB")
        mask = f.convert("L").point(lambda v: 255 if v > 40 else 0)
        scene.paste(f.resize((64, 64), 0), (437, 35), mask.resize((64, 64), 0))
        frames.append(scene)
    save("forest", frames, 140)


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
    readme = Path("README.md")
    before, rest = readme.read_text(encoding="utf-8").split("<!-- banner -->")
    _, after = rest.split("<!-- /banner -->")
    readme.write_text(
        before
        + "<!-- banner -->\n"
        + "\n\n".join(lines)
        + "\n<!-- /banner -->"
        + after,
        encoding="utf-8",
    )


if __name__ == "__main__":
    render(datetime.now(TZ), calendar())
