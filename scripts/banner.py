"""Draw the animated profile banner in light and dark themes.

Usage: python scripts/banner.py   (writes assets/banner-light.svg and assets/banner-dark.svg)
       python scripts/banner.py --preview-at 3.7 --out-dir /tmp
           (same SVGs with animation shifted, for rendering a still frame)

Scene: a live decision console. A coding agent (Claude Code, Codex or
OpenCode) sends a prompt; the decision model scores every candidate
model, shows its confidence and decision latency, and routes the
request to the winner — including sending simple work to a small edge
model when that is enough. Engine status and SLO sit along the bottom,
and two measured before/after numbers anchor the identity block.

Animation is SMIL, which GitHub renders inside <img>. Fonts fall back
to system fonts because an SVG loaded as an image cannot fetch web
fonts. Probabilities and latencies are illustrative scene values.
"""

import argparse
import math
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 1120, 320
SLOT = 3.0                      # seconds per request
SANS = "Inter, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'SFMono-Regular', Menlo, Consolas, monospace"

THEMES = {
    "dark": dict(
        bg0="#04120b", bg1="#0a2417", border="#1d4630", ink="#ecfdf5",
        sub="#6ee7b7", muted="#8fb8a4", line="#23573d", accent="#34d399",
        hot="#a3e635", box="#07231a", chip="#0a2e20", track="#123d2a",
        grid="#ffffff", grid_op="0.04",
    ),
    "light": dict(
        bg0="#f7fdf9", bg1="#e2f5e9", border="#bfe6cf", ink="#0b2417",
        sub="#047857", muted="#5b7a68", line="#b9dfc9", accent="#059669",
        hot="#65a30d", box="#ffffff", chip="#ecf8f0", track="#d7efe0",
        grid="#065f46", grid_op="0.07",
    ),
}

SOURCES = ["Claude Code", "Codex", "OpenCode"]
ENGINES = [
    ("Qwen3-Coder-30B", "vLLM · data center"),
    ("DeepSeek-R1", "SGLang · data center"),
    ("Qwen2.5-VL-7B", "TensorRT-LLM · cloud"),
    ("Llama-3.2-3B", "Ollama · edge"),
]
# prompt, source index, candidate probabilities, decision note
REQUESTS = [
    ("fix the failing Go test", 0, [0.82, 0.11, 0.02, 0.05],
     "code → Qwen3-Coder · 3.1 ms"),
    ("prove √2 is irrational", 1, [0.09, 0.84, 0.01, 0.06],
     "reasoning → DeepSeek-R1 · 2.8 ms"),
    ("what's in this image?", 2, [0.03, 0.02, 0.91, 0.04],
     "vision → Qwen2.5-VL · 4.0 ms"),
    ("summarize this email", 0, [0.07, 0.03, 0.01, 0.89],
     "small model is enough · cost −38%"),
]
SIGNALS = ["keyword", "embed", "domain"]
PROOF = [("501 → 17 ms", "keyword matching"), ("0.9 µs", "decision record")]

SRC_X0, SRC_X1 = 420, 540
SRC_YS = [104, 152, 200]
RTR_X0, RTR_X1 = 647, 787
RTR_Y0, RTR_Y1 = 84, 236
MID_Y = (RTR_Y0 + RTR_Y1) // 2
CARD_X0, CARD_X1 = 884, 1092
CARD_H, CARD_GAP, CARD_TOP = 50, 10, 42
BAR_W = CARD_X1 - CARD_X0 - 28

BEGIN_SHIFT = 0.0


def card_cy(i):
    return CARD_TOP + i * (CARD_H + CARD_GAP) + CARD_H // 2


def branch(i):
    y = card_cy(i)
    return (f"M{RTR_X1},{MID_Y} C{RTR_X1 + 28},{MID_Y} "
            f"{CARD_X0 - 28},{y} {CARD_X0},{y}")


def intake(s):
    y = SRC_YS[s]
    return (f"M{SRC_X1},{y} C{SRC_X1 + 33},{y} "
            f"{RTR_X0 - 33},{MID_Y} {RTR_X0},{MID_Y}")


def draw(t):
    n = len(REQUESTS)
    cycle = SLOT * n
    f = 1 / n
    k = lambda x: f"{x * f:.4f}"  # noqa: E731

    def anim(i):
        return (f'dur="{cycle}s" begin="{i * SLOT + BEGIN_SHIFT:.2f}s" '
                f'repeatCount="indefinite"')

    def cycle_anim():
        return (f'dur="{cycle}s" begin="{BEGIN_SHIFT:.2f}s" '
                f'repeatCount="indefinite"')

    o = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Kurtis Wu, semantic model routing. A decision model scores candidate models served by vLLM, SGLang, TensorRT-LLM and Ollama, shows its confidence, and routes each prompt from Claude Code, Codex or OpenCode to the winner.">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{t['bg0']}"/><stop offset="1" stop-color="{t['bg1']}"/>
  </linearGradient>
  <linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{t['accent']}"/><stop offset="1" stop-color="{t['hot']}"/>
  </linearGradient>
  <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
    <circle cx="1" cy="1" r="1" fill="{t['grid']}" fill-opacity="{t['grid_op']}"/>
  </pattern>
  <clipPath id="frame"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18"/></clipPath>
</defs>
<g clip-path="url(#frame)">
  <rect width="{W}" height="{H}" fill="url(#bg)"/>
  <rect x="396" width="{W-396}" height="{H}" fill="url(#dots)"/>
</g>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="18" fill="none" stroke="{t['border']}" stroke-width="1.5"/>

<!-- identity -->
<rect x="52" y="56" width="30" height="3" rx="1.5" fill="{t['accent']}"/>
<text x="50" y="118" font-family="{SANS}" font-size="52" font-weight="700" fill="{t['ink']}" letter-spacing="-0.5">Kurtis Wu</text>
<text x="52" y="156" font-family="{SANS}" font-size="26" font-weight="600" fill="{t['sub']}">Semantic Model Routing</text>
<text x="52" y="188" font-family="{SANS}" font-size="15" fill="{t['muted']}">Maintainer · vLLM Semantic Router</text>
<text x="52" y="210" font-family="{SANS}" font-size="15" fill="{t['muted']}">Associate Researcher · Delta Electronics</text>
''']

    chip_x = 50
    for value, label in PROOF:
        chip_w = 150 if len(value) > 8 else 128
        o.append(f'''<rect x="{chip_x}" y="236" width="{chip_w}" height="46" rx="10" fill="{t['chip']}" stroke="{t['line']}" stroke-width="1.1"/>
<text x="{chip_x + 13}" y="257" font-family="{MONO}" font-size="15" font-weight="700" fill="{t['hot']}">{value}</text>
<text x="{chip_x + 13}" y="273" font-family="{SANS}" font-size="10.5" fill="{t['muted']}">{label}</text>
''')
        chip_x += chip_w + 12

    o.append(f'''
<!-- column labels -->
<text x="{SRC_X0}" y="{SRC_YS[0] - 30}" font-family="{MONO}" font-size="11" fill="{t['muted']}" letter-spacing="1.5">AGENTS</text>
<text x="{CARD_X0}" y="{CARD_TOP - 14}" font-family="{MONO}" font-size="11" fill="{t['muted']}" letter-spacing="1.5">CANDIDATES · p</text>

<!-- wiring -->
''')
    for i in range(len(ENGINES)):
        o.append(f'<path d="{branch(i)}" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>\n')
    for s_ in range(len(SOURCES)):
        o.append(f'<path d="{intake(s_)}" fill="none" stroke="{t["line"]}" stroke-width="1.5"/>\n')

    for s_, name in enumerate(SOURCES):
        y = SRC_YS[s_]
        o.append(f'''<rect x="{SRC_X0}" y="{y-16}" width="{SRC_X1-SRC_X0}" height="32" rx="16" fill="{t['chip']}" stroke="{t['line']}" stroke-width="1.2"/>
<text x="{(SRC_X0+SRC_X1)//2}" y="{y+5}" text-anchor="middle" font-family="{SANS}" font-size="13.5" font-weight="600" fill="{t['ink']}">{name}</text>
''')

    for i, (prompt, s_, scores, note) in enumerate(REQUESTS):
        y = SRC_YS[s_]
        winner = max(range(len(scores)), key=lambda j: scores[j])
        o.append(f'''<rect x="{SRC_X0}" y="{y-16}" width="{SRC_X1-SRC_X0}" height="32" rx="16" fill="none" stroke="{t['accent']}" stroke-width="2" opacity="0">
  <animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;{k(.04)};{k(.34)};{k(.5)};1" {anim(i)}/>
</rect>
<path d="{intake(s_)}" fill="none" stroke="{t['accent']}" stroke-width="2.5" opacity="0">
  <animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;{k(.06)};{k(.3)};{k(.46)};1" {anim(i)}/>
</path>
<circle r="5" fill="{t['hot']}" opacity="0">
  <animateMotion path="{intake(s_)}" keyPoints="0;0;1;1" keyTimes="0;{k(.04)};{k(.3)};1" calcMode="spline" keySplines="0 0 1 1;0.4 0 0.2 1;0 0 1 1" {anim(i)}/>
  <animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;{k(.04)};{k(.29)};{k(.31)};1" {anim(i)}/>
</circle>
<text x="{(RTR_X0+RTR_X1)//2}" y="{RTR_Y0-16}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{t['ink']}" opacity="0">“{escape(prompt)}”
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.2)};{k(.3)};{k(.94)};{k(1.0)};1" {anim(i)}/>
</text>
<path d="{branch(winner)}" fill="none" stroke="{t['accent']}" stroke-width="2.5" opacity="0">
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.7)};{k(.78)};{k(.98)};{k(1.15)};1" {anim(i)}/>
</path>
<circle r="5" fill="{t['hot']}" opacity="0">
  <animateMotion path="{branch(winner)}" keyPoints="0;0;1;1" keyTimes="0;{k(.72)};{k(.98)};1" calcMode="spline" keySplines="0 0 1 1;0.4 0 0.2 1;0 0 1 1" {anim(i)}/>
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.71)};{k(.73)};{k(.98)};{k(1.0)};1" {anim(i)}/>
</circle>
''')

    cx = (RTR_X0 + RTR_X1) // 2
    cy, r_out, r_ring = MID_Y, 70, 56
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{r_out}" fill="{t["box"]}" stroke="{t["accent"]}" stroke-width="1.6"/>\n')
    for a in range(0, 360, 30):
        rad = math.radians(a)
        x1, y1 = cx + 63 * math.cos(rad), cy + 63 * math.sin(rad)
        x2, y2 = cx + 67 * math.cos(rad), cy + 67 * math.sin(rad)
        o.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{t["line"]}" stroke-width="1.4"/>\n')
    circ = 2 * math.pi * r_ring
    o.append(f"""<circle cx="{cx}" cy="{cy}" r="{r_ring}" fill="none" stroke="{t['track']}" stroke-width="7"/>
<circle cx="{cx}" cy="{cy}" r="{r_ring}" fill="none" stroke="url(#bar)" stroke-width="7" stroke-linecap="round" stroke-dasharray="{circ*0.25:.1f} {circ*0.75:.1f}" opacity="0" transform="rotate(-90 {cx} {cy})">
  <animateTransform attributeName="transform" type="rotate" values="-90 {cx} {cy};-90 {cx} {cy};270 {cx} {cy};270 {cx} {cy}" keyTimes="0;0.3;0.68;1" calcMode="spline" keySplines="0 0 1 1;0.45 0 0.25 1;0 0 1 1" dur="{SLOT}s" begin="{BEGIN_SHIFT:.2f}s" repeatCount="indefinite"/>
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;0.28;0.34;0.72;0.84;1" dur="{SLOT}s" begin="{BEGIN_SHIFT:.2f}s" repeatCount="indefinite"/>
</circle>
""")
    for s_idx, (name, ang) in enumerate(zip(SIGNALS, (-90, 30, 150))):
        rad = math.radians(ang)
        x, y = cx + r_out * math.cos(rad), cy + r_out * math.sin(rad)
        on0, on1 = .32 + s_idx * .1, .38 + s_idx * .1
        o.append(f"""<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{t['box']}" stroke="{t['line']}" stroke-width="1.2"/>
<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{t['hot']}" opacity="0">
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{on0:.2f};{on1:.2f};0.92;0.99;1" dur="{SLOT}s" begin="{BEGIN_SHIFT:.2f}s" repeatCount="indefinite"/>
</circle>
""")
    o.append(f"""<text x="{cx}" y="{cy-26}" text-anchor="middle" font-family="{SANS}" font-size="14.5" font-weight="700" fill="{t['ink']}">Decision Model</text>
<text x="{cx}" y="{cy+34}" text-anchor="middle" font-family="{MONO}" font-size="9.5" fill="{t['muted']}">keyword · embed · domain</text>
""")
    for i, (_, _, scores, note) in enumerate(REQUESTS):
        conf = max(scores)
        o.append(f'''<text x="{cx}" y="{cy+12}" text-anchor="middle" font-family="{MONO}" font-size="28" font-weight="700" fill="{t['hot']}" opacity="0">p = {conf:.2f}
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.56)};{k(.64)};{k(.97)};{k(1.0)};1" {anim(i)}/>
</text>
<text x="{cx}" y="252" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{t['muted']}" opacity="0">{escape(note)}
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.6)};{k(.68)};{k(.97)};{k(1.0)};1" {anim(i)}/>
</text>
''')

    for j, (name, tag) in enumerate(ENGINES):
        y0 = card_cy(j) - CARD_H // 2
        widths = [round(BAR_W * REQUESTS[i][2][j]) for i in range(n)]
        vals, times = [], []
        for i in range(n):
            prev = widths[i - 1]
            vals += [prev, prev, widths[i]]
            times += [i * f, i * f + 0.35 * f, i * f + 0.65 * f]
        vals.append(widths[-1])
        times.append(1.0)
        vals_s = ";".join(str(v) for v in vals)
        times_s = ";".join(f"{v:.4f}" for v in times)
        splines = ";".join(["0.4 0 0.2 1"] * (len(vals) - 1))
        o.append(f'''<rect x="{CARD_X0}" y="{y0}" width="{CARD_X1-CARD_X0}" height="{CARD_H}" rx="10" fill="{t['box']}" stroke="{t['line']}" stroke-width="1.2"/>
<text x="{CARD_X0+14}" y="{y0+20}" font-family="{SANS}" font-size="14" font-weight="700" fill="{t['ink']}">{name}</text>
<text x="{CARD_X0+14}" y="{y0+35}" font-family="{MONO}" font-size="10" fill="{t['muted']}">{tag}</text>
<rect x="{CARD_X0+14}" y="{y0+41}" width="{BAR_W}" height="4" rx="2" fill="{t['track']}"/>
<rect x="{CARD_X0+14}" y="{y0+41}" width="{widths[0]}" height="4" rx="2" fill="url(#bar)">
  <animate attributeName="width" values="{vals_s}" keyTimes="{times_s}" calcMode="spline" keySplines="{splines}" {cycle_anim()}/>
</rect>
''')
        for i in range(n):
            winner = max(range(len(ENGINES)),
                         key=lambda m: REQUESTS[i][2][m]) == j
            o.append(f'''<text x="{CARD_X1-14}" y="{y0+20}" text-anchor="end" font-family="{MONO}" font-size="13" font-weight="700" fill="{t['hot'] if winner else t['muted']}" opacity="0">{REQUESTS[i][2][j]:.2f}
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.5)};{k(.62)};{k(.97)};{k(1.0)};1" {anim(i)}/>
</text>
''')
            if winner:
                o.append(f'''<rect x="{CARD_X0}" y="{y0}" width="{CARD_X1-CARD_X0}" height="{CARD_H}" rx="10" fill="none" stroke="{t['hot']}" stroke-width="2" opacity="0">
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.62)};{k(.7)};{k(1.0)};{k(1.25)};1" {anim(i)}/>
</rect>
''')

    strip_y = 288
    o.append(f'<text x="{SRC_X0}" y="{strip_y}" font-family="{MONO}" font-size="11" fill="{t["muted"]}">engines</text>\n')
    x = SRC_X0 + 58
    for j, engine in enumerate(["vLLM", "SGLang", "TensorRT-LLM", "Ollama"]):
        o.append(f'''<circle cx="{x}" cy="{strip_y-4}" r="3.5" fill="{t['hot']}">
  <animate attributeName="opacity" values="1;0.3;1" dur="2.4s" begin="{BEGIN_SHIFT + j * 0.6:.2f}s" repeatCount="indefinite"/>
</circle>
<text x="{x+9}" y="{strip_y}" font-family="{MONO}" font-size="11" fill="{t['muted']}">{engine}</text>
''')
        x += 18 + len(engine) * 7 + 16
    o.append(f'<text x="{CARD_X1}" y="{strip_y}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{t["muted"]}">cost-aware · load-aware · SLO p99 &lt; 50 ms</text>\n')

    o.append("</svg>\n")
    return "".join(o)


def main():
    global BEGIN_SHIFT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview-at", type=float, default=0.0,
                        help="shift animation so a still render shows t seconds")
    parser.add_argument("--out-dir", default=None)
    args = parser.parse_args()
    BEGIN_SHIFT = -args.preview_at
    root = Path(args.out_dir) if args.out_dir else \
        Path(__file__).resolve().parent.parent / "assets"
    root.mkdir(parents=True, exist_ok=True)
    for name, theme in THEMES.items():
        (root / f"banner-{name}.svg").write_text(draw(theme), encoding="utf-8")
        print(f"wrote {root / f'banner-{name}.svg'}")


if __name__ == "__main__":
    main()
