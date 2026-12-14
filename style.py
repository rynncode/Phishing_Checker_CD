"""
Look and feel of the app (colors, fonts, pixel-art creatures). Only visuals live here:
nothing in this file changes how a website is checked.

The creatures are original pixel art drawn below as text grids and turned into SVG:
  X = neon-green pixel, O = orange pixel, . = empty
"""
from PIL import Image

GREEN = "#4dff7a"
ORANGE = "#ff6b1a"

# ----------------------------------------------------------------------------- sprites
SPRITES = {
    "beetle": """
        ..X.......X..
        ...X.....X...
        ....X...X....
        ....XXXXX....
        ...XXOXOXX...
        X..XXXXXXX..X
        .X.XXX.XXX.X.
        ..XXXX.XXXX..
        X.XXXX.XXXX.X
        .XXXXX.XXXXX.
        ..XXXX.XXXX..
        X..XXX.XXX..X
        ...XXXXXXX...
        ..X..XXX..X..
        .X.........X.
    """,
    "mite": """
        X.........X
        .X.......X.
        ..X.XXX.X..
        ...XXXXX...
        XXXXOXOXXXX
        ...XXXXX...
        ..XXXXXXX..
        .X.XXXXX.X.
        X...X.X...X
    """,
    "worm": """
        ..XXX..
        .X...X.
        .X.....
        ..XX...
        ....XX.
        .....X.
        .X...X.
        ..XXO..
    """,
    "moth": """
        X.........X
        XX..X.X..XX
        XXX..X..XXX
        XXXX.X.XXXX
        XXXXXOXXXXX
        .XXXXXXXXX.
        ..XXX.XXX..
        .XX.....XX.
    """,
    "ant": """
        .X...X.
        ..X.X..
        .XXXXX.
        .XOXOX.
        X.XXX.X
        .XXXXX.
        X.XXX.X
        .XXXXX.
        X.XXX.X
        ..X.X..
    """,
    "virus": """
        ..X..X..X..
        .X.XXXXX.X.
        ..XXX.XXX..
        XXX.XXX.XXX
        .XXXXOXXXX.
        XXX.XXX.XXX
        ..XXX.XXX..
        .X.XXXXX.X.
        ..X..X..X..
    """,
    "crawler": """
        X.X.X.X.X..
        .XXXXXXXXX.
        XXOXXXXXXXX
        .XXXXXXXXXX
        X.X.X.X.X..
    """,
}

# small pixel marks used in the verdict banner instead of emojis
MARKS = {
    "safe": """
        ......X
        .....XX
        X...XX.
        XX.XX..
        .XXX...
        ..X....
    """,
    "suspicious": """
        ..XX..
        ..XX..
        ..XX..
        ..XX..
        ......
        ..XX..
    """,
    "phishing": """
        XX...XX
        .XX.XX.
        ..XXX..
        .XX.XX.
        XX...XX
    """,
}


def _grid(text):
    return [row.strip() for row in text.strip().splitlines() if row.strip()]


def pixel_svg(grid_text, px=4, color=GREEN, accent=ORANGE, cls="", style=""):
    """Turn a text grid into a crisp SVG made of squares."""
    rows = _grid(grid_text)
    w, h = max(len(r) for r in rows), len(rows)
    rects = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "X":
                rects.append(f"<rect x='{x}' y='{y}' width='1' height='1' fill='{color}'/>")
            elif ch == "O":
                rects.append(f"<rect x='{x}' y='{y}' width='1' height='1' fill='{accent}'/>")
    return (f"<svg class='{cls}' style='{style}' width='{w * px}' height='{h * px}' viewBox='0 0 {w} {h}' "
            f"shape-rendering='crispEdges' xmlns='http://www.w3.org/2000/svg' aria-hidden='true'>{''.join(rects)}</svg>")


def favicon():
    """Small beetle as the browser-tab icon (a PIL image, so no emoji is needed)."""
    rows = _grid(SPRITES["beetle"])
    w, h = max(len(r) for r in rows), len(rows)
    size = max(w, h) + 2
    img = Image.new("RGBA", (size, size), (11, 6, 7, 255))
    ox, oy = (size - w) // 2, (size - h) // 2
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "X":
                img.putpixel((ox + x, oy + y), (77, 255, 122, 255))
            elif ch == "O":
                img.putpixel((ox + x, oy + y), (255, 107, 26, 255))
    return img.resize((size * 4, size * 4), Image.NEAREST)


# ----------------------------------------------------------------------------- background swarm
# (sprite, left %, top %, pixel size, rotation deg, mirrored, opacity, animation delay s)
SWARM = [
    ("mite",    4,  14, 3, -18, False, .55, 0.0),
    ("worm",   92,   9, 3,  12, False, .60, 1.2),
    ("moth",   83,  38, 3,   8, True,  .35, 2.1),
    ("ant",     2,  58, 3,  95, False, .40, 0.6),
    ("virus",  94,  64, 4,   0, False, .30, 1.7),
    ("crawler",10,  88, 3,  -6, False, .45, 2.6),
    ("beetle", 70,  92, 2,  160, False, .35, 0.9),
    ("worm",   38,  96, 2, -80, True,  .35, 3.0),
    ("mite",   60,   4, 2,  25, True,  .40, 1.5),
    ("ant",    97,  30, 2, -30, True,  .35, 2.4),
]

# four-point sparkles, like distant signals
SPARKS = [(7, 33, 14), (48, 22, 10), (88, 80, 12), (25, 72, 8), (66, 60, 9)]


def _spark_svg(size):
    return (f"<svg width='{size}' height='{size}' viewBox='0 0 10 10' aria-hidden='true'>"
            "<path d='M5 0 L5.9 4.1 L10 5 L5.9 5.9 L5 10 L4.1 5.9 L0 5 L4.1 4.1 Z' fill='#f4ebe1'/></svg>")


def background_html():
    bugs = []
    for name, left, top, px, rot, flip, op, delay in SWARM:
        scale = "scaleX(-1)" if flip else ""
        bugs.append(
            f"<div class='bug' style='left:{left}%;top:{top}%;opacity:{op};animation-delay:-{delay}s'>"
            f"{pixel_svg(SPRITES[name], px=px, style=f'transform:rotate({rot}deg) {scale}')}</div>")
    sparks = [f"<div class='spark' style='left:{l}%;top:{t}%;animation-delay:-{i * 0.9}s'>{_spark_svg(s)}</div>"
              for i, (l, t, s) in enumerate(SPARKS)]
    return f"<div class='swarm' aria-hidden='true'>{''.join(bugs)}{''.join(sparks)}</div>"


# ----------------------------------------------------------------------------- hero
def hero_html(title_lines, highlight, kicker, caption):
    """Oversized asymmetric title on the left, a scan frame with creatures on the right."""
    lines = []
    for line in title_lines:
        if line == highlight:
            lines.append(f"<span class='hl'>{line}</span>")
        else:
            lines.append(f"<span>{line}</span>")
    frame = (
        "<div class='scanframe' aria-hidden='true'>"
        "<i class='c tl'></i><i class='c tr'></i><i class='c bl'></i><i class='c br'></i>"
        f"<div class='f-big'>{pixel_svg(SPRITES['beetle'], px=7)}</div>"
        f"<div class='f-a'>{pixel_svg(SPRITES['mite'], px=4)}</div>"
        f"<div class='f-b'>{pixel_svg(SPRITES['worm'], px=4)}</div>"
        f"<div class='f-c'>{pixel_svg(SPRITES['virus'], px=3)}</div>"
        f"<div class='f-d'>{pixel_svg(SPRITES['ant'], px=3, style='transform:rotate(-35deg)')}</div>"
        "<div class='scanline'></div>"
        "</div>")
    return (
        "<section class='hero'>"
        "<div class='hero-text'>"
        f"<div class='kicker'>{kicker}</div>"
        f"<div class='hero-title' role='heading' aria-level='1'>{'<br>'.join(lines)}</div>"
        f"<div class='hero-cap'>{caption}</div>"
        "</div>"
        f"<div class='hero-art'>{frame}</div>"
        "</section>")


def verdict_html(verdict, site, kind):
    """Result banner. kind is 'safe', 'suspicious' or 'phishing'."""
    color = {"safe": GREEN, "suspicious": ORANGE, "phishing": "#ff4d4d"}[kind]
    mark = pixel_svg(MARKS[kind], px=6, color=color, accent=color)
    return (
        f"<div class='verdict v-{kind}'>"
        f"<div class='v-mark'>{mark}</div>"
        f"<div class='v-body'><div class='v-label'>Verdict</div>"
        f"<div class='v-title'>{verdict}</div>"
        f"<div class='v-site'>{site}</div></div>"
        "</div>")


def section_label(number, text):
    return f"<div class='sec'><span class='sec-n'>{number}</span><span class='sec-t'>{text}</span></div>"


# ----------------------------------------------------------------------------- CSS
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Azeret+Mono:wght@400;500;600&family=Syne:wght@400;500;600;700;800&display=swap');

:root {
  --ink: #0b0607;
  --wine: #1d0a0f;
  --burgundy: #4a0f1f;
  --line: #3a1520;
  --orange: #ff6b1a;
  --orange-soft: #ff8a3d;
  --green: #4dff7a;
  --text: #f4ebe1;
  --muted: #b8a89c;
  --mono: 'Azeret Mono', ui-monospace, monospace;
  --sans: 'Syne', system-ui, sans-serif;
}

/* ---------- canvas ---------- */
.stApp {
  background:
    radial-gradient(1100px 620px at 8% -8%, rgba(110, 20, 42, .55), transparent 60%),
    radial-gradient(900px 700px at 105% 18%, rgba(90, 14, 34, .50), transparent 62%),
    radial-gradient(800px 500px at 50% 120%, rgba(74, 15, 31, .45), transparent 65%),
    var(--ink) !important;
  color: var(--text);
  font-family: var(--sans);
}
header[data-testid="stHeader"] { background: transparent !important; }
[data-testid="stMain"] .block-container { position: relative; z-index: 1; max-width: 1180px; padding-top: 2.2rem; }

/* ---------- floating creatures ---------- */
.swarm { position: fixed; inset: 0; pointer-events: none; z-index: 0; overflow: hidden; }
.swarm .bug { position: absolute; filter: drop-shadow(0 0 6px rgba(77, 255, 122, .45)); animation: hover 6s steps(6) infinite; }
.swarm .spark { position: absolute; opacity: .55; animation: blink 4.5s ease-in-out infinite; }
@keyframes hover { 0%, 100% { translate: 0 0; } 50% { translate: 0 -10px; } }
@keyframes blink { 0%, 100% { opacity: .15; scale: .7; } 50% { opacity: .7; scale: 1; } }

/* ---------- hero ---------- */
.hero { display: grid; grid-template-columns: 1.25fr 1fr; gap: 2.5rem; align-items: center; margin: .5rem 0 2.2rem; }
.kicker { font-family: var(--mono); font-size: .78rem; letter-spacing: .14em; text-transform: uppercase; color: var(--orange-soft);
  display: flex; align-items: center; gap: .7rem; margin-bottom: 1.1rem; }
.kicker::before { content: ""; width: 38px; height: 1px; background: var(--orange); }
.hero-title { font-family: var(--sans) !important; font-weight: 700 !important; font-size: clamp(2.6rem, 5.6vw, 5.4rem) !important;
  line-height: .95 !important; letter-spacing: -.03em; color: var(--text) !important; margin: 0 0 1.3rem !important; padding: 0 !important; }
.hero-title span { white-space: nowrap; display: inline-block; }
.hero-title span:nth-of-type(2) { padding-left: .9em; }
.hero-title .hl { color: var(--orange); }
.hero-cap { font-family: var(--mono); font-size: .8rem; line-height: 1.6; color: var(--muted); max-width: 34rem;
  border-left: 1px solid var(--orange); padding-left: .9rem; }

.scanframe { position: relative; aspect-ratio: 1 / .86; width: 100%; max-width: 440px; margin-left: auto; }
.scanframe .c { position: absolute; width: 44px; height: 44px; border: 5px solid var(--orange); }
.scanframe .tl { top: 0; left: 0; border-right: 0; border-bottom: 0; }
.scanframe .tr { top: 0; right: 0; border-left: 0; border-bottom: 0; }
.scanframe .bl { bottom: 0; left: 0; border-right: 0; border-top: 0; }
.scanframe .br { bottom: 0; right: 0; border-left: 0; border-top: 0; }
.scanframe > div { position: absolute; filter: drop-shadow(0 0 8px rgba(77, 255, 122, .55)); }
.scanframe .f-big { left: 22%; top: 18%; animation: hover 5s steps(5) infinite; }
.scanframe .f-a { right: 12%; top: 10%; animation: hover 4s steps(4) infinite -1s; }
.scanframe .f-b { left: 9%; bottom: 16%; animation: hover 4.5s steps(4) infinite -2s; }
.scanframe .f-c { right: 16%; bottom: 20%; opacity: .9; }
.scanframe .f-d { right: 38%; top: 6%; opacity: .7; }
.scanframe .scanline { left: -8%; right: -8%; height: 2px; top: 58%; background: var(--orange); filter: none;
  box-shadow: 0 0 14px 2px rgba(255, 107, 26, .55); animation: scan 5.5s ease-in-out infinite; }
.scanframe .scanline::after { content: ""; position: absolute; left: 0; right: 0; top: 2px; height: 70px;
  background: linear-gradient(rgba(255, 107, 26, .16), transparent);
  -webkit-mask-image: linear-gradient(90deg, transparent, #000 15%, #000 85%, transparent);
  mask-image: linear-gradient(90deg, transparent, #000 15%, #000 85%, transparent); }
@keyframes scan { 0%, 100% { top: 22%; } 50% { top: 74%; } }

/* ---------- headings & text ---------- */
h1, h2, h3, h4 { font-family: var(--sans) !important; letter-spacing: -.02em; color: var(--text); }
h2 { font-size: clamp(1.8rem, 3.6vw, 2.6rem) !important; }
h3 { font-size: 1.45rem !important; }
[data-testid="stMain"] h2::after, [data-testid="stMain"] h3::after {
  content: ""; display: block; width: 64px; height: 2px; background: var(--orange); margin-top: .45rem; }
[data-testid="stMarkdownContainer"] strong { color: var(--orange-soft); font-weight: 700; }
[data-testid="stMarkdownContainer"] em { color: var(--text); }
code { font-family: var(--mono) !important; }
[data-testid="stCaptionContainer"], .stCaption { font-family: var(--mono); font-size: .74rem !important; color: var(--muted) !important; }

.sec { display: flex; align-items: baseline; gap: .8rem; margin: 2.1rem 0 .7rem; }
.sec-n { font-family: var(--mono); font-size: .75rem; color: var(--orange); letter-spacing: .1em; }
.sec-t { font-family: var(--sans); font-weight: 700; font-size: 1.55rem; letter-spacing: -.02em; }
.sec::after { content: ""; flex: 1; height: 1px; align-self: center; background: linear-gradient(90deg, var(--line), transparent); }

/* ---------- tabs ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 2rem; border-bottom: 1px solid var(--line); }
.stTabs [data-baseweb="tab"] { font-family: var(--sans); font-weight: 700; font-size: 1.02rem; padding: .6rem 0; background: transparent; }
.stTabs [data-baseweb="tab"] p { font-size: 1.02rem !important; }
.stTabs [aria-selected="true"] { color: var(--orange) !important; }
.stTabs [data-baseweb="tab-highlight"] { background: var(--orange) !important; height: 3px; }
.stTabs [data-baseweb="tab-border"] { background: transparent; }

/* ---------- buttons ---------- */
.stButton > button, .stFormSubmitButton > button {
  border-radius: 0 !important; font-family: var(--mono); font-size: .78rem; letter-spacing: .02em;
  background: transparent; border: 1px solid var(--line); color: var(--text);
  clip-path: polygon(0 0, calc(100% - 10px) 0, 100% 10px, 100% 100%, 0 100%);
  transition: border-color .15s, color .15s, background .15s; }
.stButton > button:hover { border-color: var(--orange); color: var(--orange); background: rgba(255, 107, 26, .06); }
.stFormSubmitButton > button[kind="primaryFormSubmit"], .stButton > button[kind="primary"] {
  background: var(--orange) !important; color: #140507 !important; border: 1px solid var(--orange) !important;
  font-family: var(--sans); font-weight: 700; font-size: .98rem; padding: .55rem 1.6rem; }
.stFormSubmitButton > button[kind="primaryFormSubmit"]:hover { background: var(--orange-soft) !important; }

/* ---------- form & inputs ---------- */
[data-testid="stForm"] { border: 0 !important; border-top: 1px solid var(--orange) !important; padding: 1.4rem 0 .4rem !important;
  background: linear-gradient(180deg, rgba(74, 15, 31, .28), transparent 80%); position: relative; }
[data-testid="stForm"]::before { content: "URL SCAN"; position: absolute; top: -.62rem; right: 0; font-family: var(--mono);
  font-size: .66rem; letter-spacing: .18em; color: var(--orange); background: var(--ink); padding: 0 .5rem; }
.stTextInput input { font-family: var(--mono) !important; font-size: .95rem !important; background: rgba(11, 6, 7, .85) !important; }
.stTextInput [data-baseweb="input"] { border-color: var(--line) !important; }
.stTextInput [data-baseweb="input"]:focus-within { border-color: var(--orange) !important; box-shadow: 0 0 0 1px var(--orange); }
.stTextInput label p, .stSlider label p, .stCheckbox label p { font-weight: 600; }

/* ---------- verdict banner ---------- */
.verdict { display: flex; gap: 1.4rem; align-items: center; padding: 1.4rem 1.6rem; margin-top: .6rem;
  background: linear-gradient(100deg, rgba(74, 15, 31, .65), rgba(11, 6, 7, .4) 70%);
  border-left: 4px solid var(--vc); position: relative;
  clip-path: polygon(0 0, calc(100% - 22px) 0, 100% 22px, 100% 100%, 0 100%); }
.verdict::after { content: ""; position: absolute; right: 0; top: 0; width: 32px; height: 1px; background: var(--vc);
  transform-origin: right top; transform: rotate(45deg) translateX(1px); }
.v-safe { --vc: #4dff7a; } .v-suspicious { --vc: #ff6b1a; } .v-phishing { --vc: #ff4d4d; }
.v-mark { flex: none; display: grid; place-items: center; width: 74px; height: 74px; border: 1px solid var(--vc); }
.v-mark svg { filter: drop-shadow(0 0 8px var(--vc)); }
.v-label { font-family: var(--mono); font-size: .68rem; letter-spacing: .2em; text-transform: uppercase; color: var(--muted); }
.v-title { font-family: var(--sans); font-weight: 700; font-size: clamp(1.9rem, 4.2vw, 3rem); line-height: 1; color: var(--vc); margin: .2rem 0 .35rem; }
.v-site { font-family: var(--mono); font-size: .85rem; color: var(--text); word-break: break-all; }

/* ---------- metrics ---------- */
[data-testid="stMetric"] { border-top: 1px solid var(--line); padding-top: .8rem; }
[data-testid="stMetricLabel"] p { font-family: var(--mono) !important; font-size: .7rem !important; letter-spacing: .1em; text-transform: uppercase; color: var(--muted) !important; }
[data-testid="stMetricValue"] { font-family: var(--sans); font-weight: 700; color: var(--text); font-size: clamp(1.4rem, 2.4vw, 2rem) !important; }
[data-testid="stMetricValue"] > div { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; line-height: 1.1; }
[data-testid="stColumn"]:first-child [data-testid="stMetricValue"] { color: var(--orange); }

/* ---------- notices (no emoji icons) ---------- */
[data-testid="stAlertContainer"] { border-radius: 0 !important; background: rgba(29, 10, 15, .75) !important;
  border-left: 3px solid var(--ac, var(--orange)); color: var(--text) !important; }
[data-testid="stAlertContainer"] p { color: var(--text) !important; }
[data-testid="stAlertContentSuccess"] { --ac: #4dff7a; }
[data-testid="stAlertContentError"] { --ac: #ff4d4d; }
div:has(> [data-testid="stAlertContentSuccess"]) { --ac: #4dff7a; }
div:has(> [data-testid="stAlertContentError"]) { --ac: #ff4d4d; }

/* ---------- tables ---------- */
[data-testid="stTable"] table { border-collapse: collapse; font-size: .88rem; }
[data-testid="stTable"] th { font-family: var(--mono); font-size: .7rem; letter-spacing: .08em; text-transform: uppercase;
  color: var(--orange-soft) !important; background: rgba(74, 15, 31, .35) !important; border-color: var(--line) !important; }
[data-testid="stTable"] td { border-color: var(--line) !important; background: rgba(11, 6, 7, .55); }
[data-testid="stMarkdownContainer"] table { border-collapse: collapse; }
[data-testid="stMarkdownContainer"] th { font-family: var(--mono); font-size: .72rem; letter-spacing: .08em; text-transform: uppercase;
  color: var(--orange-soft); background: rgba(74, 15, 31, .35); border-color: var(--line) !important; }
[data-testid="stMarkdownContainer"] td { border-color: var(--line) !important; }
[data-testid="stDataFrame"] { border: 1px solid var(--line); }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #24090f 0%, #14070b 45%, #0b0607 100%) !important;
  border-right: 1px solid var(--line); }
[data-testid="stSidebar"] h2 { font-size: 1.6rem !important; }
[data-testid="stSidebar"] h3 { font-size: 1.15rem !important; }
[data-testid="stSidebar"] hr { border-color: var(--line); }
.stSlider [data-baseweb="slider"] [role="slider"] { border-radius: 0 !important; }

/* ---------- responsive ---------- */
@media (max-width: 820px) {
  .hero { grid-template-columns: 1fr; gap: 1.2rem; }
  .scanframe { max-width: 300px; margin: 0 auto; }
  .scanframe .f-big svg { width: 70px; height: auto; }
  .hero-title span:nth-of-type(2) { padding-left: .5em; }
  .swarm .bug { opacity: .22 !important; }
  .verdict { flex-direction: column; align-items: flex-start; }
}
@media (prefers-reduced-motion: reduce) {
  .swarm .bug, .swarm .spark, .scanframe *, .scanframe .scanline { animation: none !important; }
}
</style>
"""


def inject():
    """Return the HTML block (CSS + background creatures) to place once at the top of the page."""
    return CSS + background_html()
