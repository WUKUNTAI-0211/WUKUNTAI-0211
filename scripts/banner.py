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
from pathlib import Path
from xml.sax.saxutils import escape

W, H = 1120, 320
SLOT = 2.5                      # seconds per request
SANS = "Inter, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'SFMono-Regular', Menlo, Consolas, monospace"

THEMES = {
    "dark": dict(
        bg0="#0b0d1a", bg1="#171a3d", border="#2a2e55", ink="#f1f0ff",
        sub="#c4b5fd", muted="#8b8fb5", line="#353a68", accent="#a78bfa",
        hot="#5eead4", box="#13163a", chip="#1b1f48", track="#262a55",
        grid="#ffffff", grid_op="0.05",
    ),
    "light": dict(
        bg0="#fbfaff", bg1="#eeeafd", border="#dcd6f5", ink="#15132b",
        sub="#5b43c9", muted="#6b6890", line="#cfc8ef", accent="#6d4fe0",
        hot="#0f9488", box="#ffffff", chip="#f3f0ff", track="#e7e2fb",
        grid="#4c3fa0", grid_op="0.08",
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
RTR_X0, RTR_X1 = 606, 828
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
  <radialGradient id="halo" cx="0.5" cy="0.5" r="0.5">
    <stop offset="0" stop-color="{t['accent']}" stop-opacity="0.30"/>
    <stop offset="1" stop-color="{t['accent']}" stop-opacity="0"/>
  </radialGradient>
  <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
    <circle cx="1" cy="1" r="1" fill="{t['grid']}" fill-opacity="{t['grid_op']}"/>
  </pattern>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="2.6" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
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
<path d="{intake(s_)}" fill="none" stroke="{t['accent']}" stroke-width="2.5" opacity="0" filter="url(#glow)">
  <animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;{k(.06)};{k(.3)};{k(.46)};1" {anim(i)}/>
</path>
<circle r="5" fill="{t['hot']}" opacity="0" filter="url(#glow)">
  <animateMotion path="{intake(s_)}" keyPoints="0;0;1;1" keyTimes="0;{k(.04)};{k(.3)};1" calcMode="linear" {anim(i)}/>
  <animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;{k(.04)};{k(.29)};{k(.31)};1" {anim(i)}/>
</circle>
<text x="{(RTR_X0+RTR_X1)//2}" y="{RTR_Y0-16}" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{t['ink']}" opacity="0">“{escape(prompt)}”
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.2)};{k(.3)};{k(.94)};{k(1.0)};1" {anim(i)}/>
</text>
<path d="{branch(winner)}" fill="none" stroke="{t['accent']}" stroke-width="2.5" opacity="0" filter="url(#glow)">
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.66)};{k(.74)};{k(.96)};{k(1.18)};1" {anim(i)}/>
</path>
<circle r="5" fill="{t['hot']}" opacity="0" filter="url(#glow)">
  <animateMotion path="{branch(winner)}" keyPoints="0;0;1;1" keyTimes="0;{k(.68)};{k(.96)};1" calcMode="linear" {anim(i)}/>
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.67)};{k(.69)};{k(.96)};{k(.98)};1" {anim(i)}/>
</circle>
''')

    cx = (RTR_X0 + RTR_X1) // 2
    o.append(f'''<ellipse cx="{cx}" cy="{MID_Y}" rx="150" ry="104" fill="url(#halo)">
  <animate attributeName="opacity" values="0.5;1;0.5" dur="{SLOT}s" begin="{BEGIN_SHIFT:.2f}s" repeatCount="indefinite"/>
</ellipse>
<rect x="{RTR_X0}" y="{RTR_Y0}" width="{RTR_X1-RTR_X0}" height="{RTR_Y1-RTR_Y0}" rx="14" fill="{t['box']}" stroke="{t['accent']}" stroke-width="1.6"/>
<text x="{cx}" y="{RTR_Y0+28}" text-anchor="middle" font-family="{SANS}" font-size="16" font-weight="700" fill="{t['ink']}">Decision Model</text>
''')
    pill_w, gap = 62, 6
    px0 = cx - (3 * pill_w + 2 * gap) // 2
    for s, name in enumerate(SIGNALS):
        x = px0 + s * (pill_w + gap)
        on0, on1 = .32 + s * .09, .37 + s * .09
        o.append(f'''<rect x="{x}" y="{RTR_Y0+40}" width="{pill_w}" height="20" rx="10" fill="none" stroke="{t['line']}" stroke-width="1"/>
<rect x="{x}" y="{RTR_Y0+40}" width="{pill_w}" height="20" rx="10" fill="{t['accent']}" fill-opacity="0.25" stroke="{t['accent']}" stroke-width="1" opacity="0">
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{on0:.2f};{on1:.2f};0.92;0.99;1" dur="{SLOT}s" begin="{BEGIN_SHIFT:.2f}s" repeatCount="indefinite"/>
</rect>
<text x="{x + pill_w // 2}" y="{RTR_Y0+54}" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{t['sub']}">{name}</text>
''')
    o.append(f'<line x1="{RTR_X0+14}" y1="{RTR_Y0+76}" x2="{RTR_X1-14}" y2="{RTR_Y0+76}" stroke="{t["line"]}" stroke-width="1"/>\n')
    for i, (_, _, scores, note) in enumerate(REQUESTS):
        conf = max(scores)
        o.append(f'''<text x="{cx}" y="{RTR_Y0+118}" text-anchor="middle" font-family="{MONO}" font-size="30" font-weight="700" fill="{t['hot']}" opacity="0">p = {conf:.2f}
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.56)};{k(.64)};{k(.97)};{k(1.0)};1" {anim(i)}/>
</text>
<text x="{cx}" y="{RTR_Y0+140}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{t['muted']}" opacity="0">{escape(note)}
  <animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k(.6)};{k(.68)};{k(.97)};{k(1.0)};1" {anim(i)}/>
</text>
''')

    for j, (name, tag) in enumerate(ENGINES):
        y0 = card_cy(j) - CARD_H // 2
        widths = [round(BAR_W * REQUESTS[i][2][j]) for i in range(n)]
        vals, times = [widths[0]], [0.0]
        for i in range(n):
            nxt = widths[(i + 1) % n]
            vals += [widths[i], nxt]
            times += [(i + 1) * f - 0.02 * f,
                      min((i + 1) * f + 0.06 * f, 1.0)]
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
  <animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;{k(.1)};{k(.97)};{k(1.0)};1" {anim(i)}/>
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
