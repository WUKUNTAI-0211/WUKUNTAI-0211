"""Draw the contribution-graph space shooter at assets/space-shooter.gif.

Usage: python scripts/space_shooter.py [--user LOGIN] [--output PATH]

The ship is a router: it sweeps the contribution graph left to right,
classifies/selects each lit cell with a beam, and clears the graph in
about 13 seconds, ending on the owner's name. Palette matches the
profile banner (#04120b ink, #34d399 emerald, #a3e635 lime).

Contribution data comes from the GitHub GraphQL API when GITHUB_TOKEN
is set (as in Actions), falling back to the public contributions
fragment so the script also runs locally without a token.

Rendering needs Pillow. If ffmpeg is on PATH it is used for palette
quantisation, which roughly halves the GIF size; without it the
Pillow-quantised GIF is written as-is.
"""

import argparse
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TITLE = "KURTIS WU"
SUBTITLE = "semantic model routing · vLLM Semantic Router"
HUD = "request  →  classify  →  select  →  serve"

W, H = 1040, 300            # design canvas, downscaled to OUT_W x OUT_H
OUT_W, OUT_H = 860, 248
SS = 2                      # supersample factor
FPS = 12
DURATION = 15.0
FRAMES = int(FPS * DURATION)

INK = (4, 18, 11)
VIOLET = (52, 211, 153)  # emerald, matches banner
TEAL = (163, 230, 53)  # lime, matches banner
LILAC = (196, 181, 253)
LEVEL_COLOR = {
    1: (20, 83, 45),
    2: (21, 128, 61),
    3: (34, 197, 94),
    4: (134, 239, 172),
}
GRAPHQL_LEVEL = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

COLS, ROWS = 53, 7
CELL, GAP = 15, 3
GRID_W = COLS * (CELL + GAP) - GAP
GRID_X = (W - GRID_W) // 2
GRID_Y = 58
SHIP_Y = 248


# ---------------------------------------------------------------- data

def cells_from_days(days):
    """days: iterable of (date, level). Returns [(col, row, level)] with
    row 0 = Sunday, col 0 = the week containing the earliest day."""
    days = sorted(days)
    if not days:
        return []
    first, _ = days[0]
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    cells = []
    for day, level in days:
        if level <= 0:
            continue
        col = (day - start).days // 7
        row = (day.weekday() + 1) % 7
        if 0 <= col < COLS:
            cells.append((col, row, level))
    return cells


def fetch_graphql(user, token):
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            weeks {
              contributionDays { date contributionLevel }
            }
          }
        }
      }
    }"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": user}}).encode(),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "space-shooter-readme",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(f"GraphQL errors: {payload['errors']}")
    weeks = (payload["data"]["user"]["contributionsCollection"]
             ["contributionCalendar"]["weeks"])
    days = []
    for week in weeks:
        for day in week["contributionDays"]:
            days.append((date.fromisoformat(day["date"]),
                         GRAPHQL_LEVEL[day["contributionLevel"]]))
    return cells_from_days(days)


def fetch_public_fragment(user):
    url = f"https://github.com/users/{user}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "space-shooter-readme"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        html = resp.read().decode("utf-8", "replace")
    days = []
    for tag in re.findall(r"<td[^>]*data-date[^>]*>", html):
        date_m = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        level_m = re.search(r'data-level="(\d)"', tag)
        if date_m and level_m:
            days.append((date.fromisoformat(date_m.group(1)), int(level_m.group(1))))
    if not days:
        raise RuntimeError("no contribution days found in public fragment")
    return cells_from_days(days)


def fetch_cells(user):
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        try:
            return fetch_graphql(user, token)
        except Exception as exc:  # fall back rather than fail the daily run
            print(f"GraphQL fetch failed ({exc}); using public fragment",
                  file=sys.stderr)
    return fetch_public_fragment(user)


# ---------------------------------------------------------------- drawing

def cell_xy(c, r):
    return GRID_X + c * (CELL + GAP), GRID_Y + r * (CELL + GAP)


def font(size, bold=False):
    names = (["DejaVuSans-Bold.ttf", "DejaVuSansMono-Bold.ttf"] if bold
             else ["DejaVuSans.ttf", "DejaVuSansMono.ttf"])
    for base in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/",
                 "/usr/local/share/fonts/"):
        for name in names:
            path = Path(base) / name
            if path.exists():
                return ImageFont.truetype(str(path), size * SS)
    try:
        return ImageFont.load_default(size=size * SS)
    except TypeError:
        return ImageFont.load_default()


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


class Scene:
    def __init__(self, cells):
        self.cells = cells
        cols = [c for c, _, _ in cells] or [0, COLS - 1]
        self.col0, self.col1 = min(cols), max(cols)
        self.deaths = {}
        for c, r, _ in cells:
            span = max(self.col1 - self.col0, 1)
            base = 0.9 + (c - self.col0) / span * 11.2
            jitter = random.Random(c * 100 + r).uniform(0, 0.18)
            self.deaths[(c, r)] = base + (ROWS - 1 - r) * 0.055 + jitter
        rng = random.Random(7)
        self.stars = [(rng.uniform(0, W), rng.uniform(0, H),
                       rng.uniform(0.4, 1.6), rng.uniform(0, 6.28))
                      for _ in range(150)]

    def ship_x(self, t):
        x0, _ = cell_xy(self.col0, 0)
        x1, _ = cell_xy(self.col1, 0)
        if t < 0.9:
            return x0 + CELL / 2
        if t < 12.6:
            p = (t - 0.9) / 11.7
            p = p + 0.06 * math.sin(p * math.pi * 2 - math.pi) / math.pi
            return x0 + (x1 - x0) * max(0.0, min(1.0, p)) + CELL / 2
        p = ease((t - 12.6) / 1.0)
        return (x1 + CELL / 2) * (1 - p) + (W / 2) * p

    def frame(self, t):
        img = Image.new("RGB", (W * SS, H * SS), INK)
        d = ImageDraw.Draw(img, "RGBA")
        S = lambda v: v * SS  # noqa: E731
        sx = self.ship_x(t)
        sy = SHIP_Y + math.sin(t * 3.2) * 3

        # static stars: moving stars defeat GIF frame differencing
        for x, y, r, ph in self.stars:
            tw = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(ph))
            d.ellipse([S(x - r), S(y - r), S(x + r), S(y + r)],
                      fill=(220, 225, 255, int(150 * tw)))

        # HUD
        cleared = sum(1 for v in self.deaths.values() if t >= v)
        d.text((S(28), S(18)), HUD, font=font(13, bold=True), fill=LILAC)
        label = f"{cleared}/{len(self.cells)} routed"
        tw = d.textlength(label, font=font(12, bold=True)) / SS
        d.text((S(W - 28 - tw), S(19)), label, font=font(12, bold=True), fill=TEAL)
        d.rounded_rectangle([S(28), S(42), S(W - 28), S(46)], radius=S(2),
                            fill=(38, 42, 85))
        if cleared and self.cells:
            d.rounded_rectangle(
                [S(28), S(42), S(28 + (W - 56) * cleared / len(self.cells)), S(46)],
                radius=S(2), fill=TEAL)

        # faint empty grid so the contribution graph reads as a graph
        for c in range(COLS):
            for r in range(ROWS):
                x, y = cell_xy(c, r)
                d.rounded_rectangle([S(x), S(y), S(x + CELL), S(y + CELL)],
                                    radius=S(3), fill=(255, 255, 255, 10))

        intro = ease(t / 0.8)
        beams = []
        for c, r, level in self.cells:
            x, y = cell_xy(c, r)
            cx, cy = x + CELL / 2, y + CELL / 2
            age = t - self.deaths[(c, r)]
            if age < 0:
                half = CELL / 2 * intro
                if -age < 0.22:  # targeted: violet reticle
                    d.rounded_rectangle([S(cx - half - 3), S(cy - half - 3),
                                         S(cx + half + 3), S(cy + half + 3)],
                                        radius=S(5), outline=VIOLET + (230,), width=S(2))
                if half > 3:
                    d.rounded_rectangle([S(cx - half), S(cy - half),
                                         S(cx + half), S(cy + half)],
                                        radius=S(3), fill=LEVEL_COLOR[level])
                if level == 4 and half > 3:
                    d.rounded_rectangle([S(cx - half), S(cy - half),
                                         S(cx + half), S(cy - half + 4)],
                                        radius=S(2), fill=(220, 252, 231, 160))
            elif age < 0.55:
                if age < 0.14:
                    beams.append((cx, cy, 1 - age / 0.14))
                rng = random.Random(c * 31 + r * 7)
                for _ in range(7):
                    ang = rng.uniform(0, 6.28)
                    spd = rng.uniform(18, 55)
                    px = cx + math.cos(ang) * spd * age
                    py = cy + math.sin(ang) * spd * age + 60 * age * age
                    pr = max(0.6, 2.6 * (1 - age / 0.55))
                    col = TEAL if rng.random() < 0.4 else LEVEL_COLOR[level]
                    d.ellipse([S(px - pr), S(py - pr), S(px + pr), S(py + pr)],
                              fill=col + (int(255 * (1 - age / 0.55)),))
                flash = max(0.0, 1 - age / 0.16)
                if flash > 0:
                    fr = 6 + 16 * (1 - flash)
                    d.ellipse([S(cx - fr), S(cy - fr), S(cx + fr), S(cy + fr)],
                              fill=(255, 255, 255, int(120 * flash)))

        for cx, cy, strength in beams[-5:]:
            d.line([S(sx), S(sy - 16), S(cx), S(cy)],
                   fill=VIOLET + (int(90 * strength),), width=S(5))
            d.line([S(sx), S(sy - 16), S(cx), S(cy)],
                   fill=TEAL + (int(220 * strength),), width=S(2))

        # ship: violet router craft with teal core and engine trail
        d.polygon([(S(sx - 5), S(sy + 12)), (S(sx + 5), S(sy + 12)),
                   (S(sx), S(sy + 30))], fill=TEAL + (150,))
        d.polygon([(S(sx), S(sy - 20)), (S(sx + 17), S(sy + 13)),
                   (S(sx + 6), S(sy + 8)), (S(sx - 6), S(sy + 8)),
                   (S(sx - 17), S(sy + 13))], fill=VIOLET)
        d.polygon([(S(sx), S(sy - 20)), (S(sx + 7), S(sy + 8)),
                   (S(sx - 7), S(sy + 8))], fill=(167, 139, 250))
        d.ellipse([S(sx - 4), S(sy - 6), S(sx + 4), S(sy + 2)], fill=TEAL)
        d.ellipse([S(sx - 19), S(sy + 10), S(sx - 13), S(sy + 16)], fill=TEAL)
        d.ellipse([S(sx + 13), S(sy + 10), S(sx + 19), S(sy + 16)], fill=TEAL)

        # end card
        if t > 12.9:
            p = ease((t - 12.9) / 0.7)
            ring_r = 30 + 190 * p
            d.ellipse([S(W / 2 - ring_r), S(118 - ring_r * 0.42),
                       S(W / 2 + ring_r), S(118 + ring_r * 0.42)],
                      outline=TEAL + (int(160 * (1 - p)),), width=S(2))
            f1, f2 = font(30, bold=True), font(14)
            w1 = d.textlength(TITLE, font=f1) / SS
            w2 = d.textlength(SUBTITLE, font=f2) / SS
            d.text((S((W - w1) / 2), S(92)), TITLE, font=f1,
                   fill=(241, 240, 255, int(255 * p)))
            d.text((S((W - w2) / 2), S(132)), SUBTITLE, font=f2,
                   fill=LILAC + (int(255 * p),))

        if t > 14.4:  # loop fade
            a = int(255 * ease((t - 14.4) / 0.6))
            d.rectangle([0, 0, S(W), S(H)], fill=INK + (a,))

        return img.resize((OUT_W, OUT_H), Image.LANCZOS)


def render(cells, output):
    scene = Scene(cells)
    frames = [scene.frame(i / FPS).quantize(
        colors=128, method=Image.MEDIANCUT, dither=Image.NONE)
        for i in range(FRAMES)]
    output.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("ffmpeg"):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw.gif"
            palette = Path(tmp) / "palette.png"
            frames[0].save(raw, save_all=True, append_images=frames[1:],
                           duration=int(1000 / FPS), loop=0, optimize=True)
            vf = f"fps=10,scale={OUT_W}:-1:flags=lanczos"
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
                 "-vf", f"{vf},palettegen=max_colors=128:stats_mode=full",
                 str(palette)], check=True)
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
                 "-i", str(palette), "-lavfi",
                 f"{vf}[x];[x][1:v]paletteuse=dither=none:diff_mode=rectangle",
                 str(output)], check=True)
    else:
        frames[0].save(output, save_all=True, append_images=frames[1:],
                       duration=int(1000 / FPS), loop=0, optimize=True)
    print(f"wrote {output} ({output.stat().st_size // 1024} KiB, "
          f"{len(cells)} lit cells)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user",
                        default=os.environ.get("GITHUB_REPOSITORY_OWNER",
                                               "WUKUNTAI-0211"))
    parser.add_argument("--output", default="assets/space-shooter.gif")
    args = parser.parse_args()
    cells = fetch_cells(args.user)
    render(cells, Path(args.output))


if __name__ == "__main__":
    main()
