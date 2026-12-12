"""FGG Store game cards for the profile README.

The owner's card is assets/card.svg. The delivery bot issues the same card to
visitors with their GitHub login, a number, a rarity and their own line of code.
Pure SVG + CSS animations so the card plays inside GitHub's <img>; with reduced
motion it rests on the front.

    python delivery/card.py assets/card.svg      # rebuild the owner's card
    python delivery/card.py --samples <dir>      # one visitor card per rarity
"""
import base64
import datetime as dt
import hashlib
import math
import os
import random
import re
import struct
import sys
import zlib
from dataclasses import dataclass
from xml.sax.saxutils import escape

import qr

VW, VH = 720, 450                 # canvas
X0, Y0, CW, CH = 60, 34, 600, 378 # card
CX, CY = X0 + CW / 2, Y0 + CH / 2
CUT, RAD = 34, 20
T = 12.0                          # loop, seconds

MONO = "'FGG Mono',ui-monospace,'SF Mono',SFMono-Regular,'Cascadia Code','JetBrains Mono',Menlo,Consolas,'Roboto Mono','Liberation Mono',monospace"
DISPLAY = "'FGG Display',Bahnschrift,'DIN Condensed','DIN Alternate','Roboto Condensed','sans-serif-condensed','Arial Narrow','Segoe UI',sans-serif"
LOGO = "'FGG Display',Arial,Helvetica,'Liberation Sans',sans-serif"

# The store's fonts (Rajdhani, JetBrains Mono; SIL OFL, see fonts/OFL.txt),
# printable-ASCII subsets from Google Fonts, embedded so every device sees them.
FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")


def font_face(family, file, weight):
    with open(os.path.join(FONT_DIR, file), "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode()
    return (f"@font-face{{font-family:'{family}';src:url(data:font/woff2;base64,{b64}) format('woff2');"
            f"font-weight:{weight};font-style:normal}}")


FONTS = font_face("FGG Display", "display.woff2", "700") + font_face("FGG Mono", "mono.woff2", "100 800")

# Advance widths (em) of the display font, measured in Chromium; used to fit names.
DISPLAY_ADV = {
    "0": .536, "1": .334, "2": .493, "3": .509, "4": .541, "5": .506, "6": .525, "7": .431, "8": .542, "9": .525,
    "A": .557, "B": .555, "C": .538, "D": .553, "E": .479, "F": .45, "G": .545, "H": .576, "I": .267, "J": .521,
    "K": .558, "L": .449, "M": .726, "N": .585, "O": .552, "P": .53, "Q": .569, "R": .547, "S": .539, "T": .443,
    "U": .56, "V": .521, "W": .807, "X": .54, "Y": .517, "Z": .521, " ": .22, "-": .312, "@": .746, ".": .204,
}

CYAN, BLUE, PURPLE, GREEN, AMBER, PINK = "#00e5ff", "#6494ff", "#bf5af2", "#00ff88", "#fbbf24", "#ff4d6d"
TEXT, MUTED, DIM = "#e8f4ff", "#9bafc7", "#5f7a94"

# rarity -> accent, second accent, name tint, odds out of 100
RARITIES = {
    "COMMON": ("#a3b8cc", "#5f7a94", "#e3edf7", 55),
    "RARE": (BLUE, CYAN, "#cddbff", 30),
    "EPIC": (PURPLE, PINK, "#ecd2ff", 12),
    "LEGENDARY": (AMBER, "#ff8a00", "#fff1c2", 3),
}
OWNER_THEME = (CYAN, PURPLE, "#a8f4ff")

STORE_URL = "https://fggstore.com"

# timeline (seconds)
SHEEN = (0.5, 1.9)
FLIP1 = (3.6, 3.95, 4.3)
COIN_IN = 4.55
SCR0, SCR1 = 4.9, 7.9
CLEAN = 8.15
COIN_OUT = 8.45
DELIVERED = 8.15
FLIP2 = (11.2, 11.55, 11.9)


@dataclass
class Card:
    name: str                  # the big line, e.g. "FATHI GHANEM" or "@OCTOCAT"
    subtitle: str              # the line under it
    number: int                # card number, also in the barcode
    code: str                  # what the coin uncovers
    title: str                 # accessible title
    rarity: str = ""           # "" for the owner's card
    avatar: bytes = b""        # PNG or JPEG, visitors only
    stretch: bool = False      # stretch the name to the full width (owner)


def owner_card():
    return Card(name="FATHI GHANEM", subtitle="BACKEND ENGINEER", number=1,
                code="if paid { deliver(code) }", title="Fathi Ghanem, Backend Engineer", stretch=True)


# ── helpers ──────────────────────────────────────────────────────────────────
def p(t):
    return f"{t / T * 100:.3f}%"


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def card_path(x, y, w, h, c, r):
    return (f"M{x + c} {y}H{x + w - r}A{r} {r} 0 0 1 {x + w} {y + r}V{y + h - r}"
            f"A{r} {r} 0 0 1 {x + w - r} {y + h}H{x + r}A{r} {r} 0 0 1 {x} {y + h - r}V{y + c}Z")


CARD = card_path(X0, Y0, CW, CH, CUT, RAD)


def display_width(text, size, spacing):
    return sum(DISPLAY_ADV.get(ch, .55) for ch in text) * size + spacing * len(text)


# ── scratch panel and the zig-zag the coin follows ──────────────────────────
PX, PY, PW, PH = X0 + 44, Y0 + 64, CW - 88, 96
N = 24
xs = [PX + 10 + i * (PW - 20) / (N - 1) for i in range(N)]
jr = random.Random(7)  # a hand is not a plotter: ragged edges
pts = [(x + (jr.uniform(-5, 5) if 0 < i < N - 1 else 0),
        PY + jr.uniform(4, 18) if i % 2 == 0 else PY + PH - jr.uniform(4, 18))
       for i, x in enumerate(xs)]
seg = [math.dist(pts[i], pts[i + 1]) for i in range(N - 1)]
LEN = sum(seg)
cum = [0.0]
for s in seg:
    cum.append(cum[-1] + s)


def at(t):
    """Coin centre at time t (seconds) while scratching."""
    d = (t - SCR0) / (SCR1 - SCR0) * LEN
    for i in range(N - 1):
        if d <= cum[i + 1]:
            k = (d - cum[i]) / seg[i]
            return (pts[i][0] + k * (pts[i + 1][0] - pts[i][0]),
                    pts[i][1] + k * (pts[i + 1][1] - pts[i][1]))
    return pts[-1]


# ── EAN-13 barcode: 625 is Jordan's GS1 prefix, then the card number ────────
EAN_L = ["0001101", "0011001", "0010011", "0111101", "0100011",
         "0110001", "0101111", "0111011", "0110111", "0001011"]
EAN_R = ["1110010", "1100110", "1101100", "1000010", "1011100",
         "1001110", "1010000", "1000100", "1001000", "1110100"]
EAN_G = [r[::-1] for r in EAN_R]
EAN_PAR = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG",
           "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"]


def ean13(d12):
    ds = [int(c) for c in d12]
    s = sum(d * (3 if i % 2 else 1) for i, d in enumerate(ds))
    ds.append((10 - s % 10) % 10)
    bits = "101"
    for i in range(1, 7):
        bits += (EAN_L if EAN_PAR[ds[0]][i - 1] == "L" else EAN_G)[ds[i]]
    bits += "01010"
    for i in range(7, 13):
        bits += EAN_R[ds[i]]
    bits += "101"
    assert len(bits) == 95
    return "".join(map(str, ds)), bits


BX, BY, MW, BH = X0 + 62, PY + PH + 32, 2.05, 60


def barcode(number):
    digits, bits = ean13(f"625{number:09d}")
    rects, i = [], 0
    guards = set(range(0, 3)) | set(range(45, 50)) | set(range(92, 95))
    while i < 95:
        if bits[i] == "1":
            j = i
            while j < 95 and bits[j] == "1":
                j += 1
            hh = BH + (7 if i in guards else 0)
            rects.append(f'<rect x="{f(BX + i * MW)}" y="{BY}" width="{f((j - i) * MW)}" height="{hh}"/>')
            i = j
        else:
            i += 1
    ty = BY + BH + 15
    texts = [f'<text x="{f(BX - 9)}" y="{ty}" text-anchor="middle">{digits[0]}</text>']
    for k in range(6):
        texts.append(f'<text x="{f(BX + (3 + k * 7 + 3.5) * MW)}" y="{ty}" text-anchor="middle">{digits[1 + k]}</text>')
        texts.append(f'<text x="{f(BX + (50 + k * 7 + 3.5) * MW)}" y="{ty}" text-anchor="middle">{digits[7 + k]}</text>')
    return "".join(rects), "".join(texts)


# ── the code line under the silver ──────────────────────────────────────────
KEYWORDS = {"if", "else", "while", "for", "return", "try", "catch", "await", "const", "let", "new",
            "throw", "export", "true", "false", "SELECT", "FROM", "sudo", "git", "npm", "go", "docker", "ping"}
TOKEN = re.compile(r'(?P<comment>//.*)|(?P<str>"[^"]*")|(?P<num>\d+)|(?P<word>[A-Za-z_][\w.]*)|(?P<space>\s+)|(?P<punct>.)')


def tokens(code):
    """Splits a line of code into (text, colour) runs, a tiny syntax highlighter."""
    out, depth = [], 0
    for m in TOKEN.finditer(code):
        kind, text = m.lastgroup, m.group()
        rest = code[m.end():]
        if kind == "comment":
            color = DIM
        elif kind == "str":
            color = GREEN
        elif kind == "num":
            color = AMBER
        elif kind == "word":
            if text in KEYWORDS:
                color = PURPLE
            elif rest.startswith("("):
                color = CYAN
            elif depth > 0:
                color = AMBER
            else:
                color = TEXT
        elif kind == "space":
            color = TEXT
        else:
            depth += text == "("
            depth -= text == ")"
            color = MUTED
        out.append((text, color))
    return out


def code_line(x0, y, size, runs, cls=""):
    """Monospace line with every glyph pinned to a grid, so the layout is the
    same whatever monospace font the viewer has."""
    adv = size * 0.6
    out, i = [], 0
    for text, color in runs:
        xs_ = " ".join(f(x0 + (i + k) * adv) for k in range(len(text)))
        out.append(f'<tspan x="{xs_}" fill="{color}">{escape(text)}</tspan>')
        i += len(text)
    return (f'<text class="{cls}" y="{f(y)}" font-family="{MONO}" font-size="{f(size)}" '
            f'font-weight="600" xml:space="preserve">{"".join(out)}</text>')


# ── coin keyframes and flakes (the same for every card) ─────────────────────
coin_kf = [f"0%,{p(COIN_IN)}{{opacity:0;transform:translate({f(pts[0][0] + 46)}px,{f(pts[0][1] - 40)}px) rotate(-40deg)}}",
           f"{p(SCR0)}{{opacity:1;transform:translate({f(pts[0][0])}px,{f(pts[0][1])}px) rotate(-14deg)}}"]
for i in range(1, N):
    t = SCR0 + cum[i] / LEN * (SCR1 - SCR0)
    a = 14 if i % 2 else -14
    extra = "opacity:1;" if i == N - 1 else ""
    coin_kf.append(f"{p(t)}{{{extra}transform:translate({f(pts[i][0])}px,{f(pts[i][1])}px) rotate({a}deg)}}")
coin_kf.append(f"{p(COIN_OUT)},100%{{opacity:0;transform:translate({f(pts[-1][0] + 56)}px,{f(pts[-1][1] + 30)}px) rotate(50deg)}}")

rnd = random.Random(625)
FLAKES_SVG, flakes_css = [], []
for k in range(40):
    t = rnd.uniform(SCR0 + 0.08, SCR1 - 0.05)
    x, y = at(t)
    dx, dy, r = rnd.uniform(-30, 30), rnd.uniform(26, 58), rnd.uniform(-160, 160)
    w, h = rnd.uniform(3, 6), rnd.uniform(2, 3.6)
    shade = rnd.choice(["#e6edf3", "#c9d1d9", "#aab4bf", "#f4f7fa"])
    FLAKES_SVG.append(f'<rect class="fl fl{k}" x="{f(-w / 2)}" y="{f(-h / 2)}" width="{f(w)}" height="{f(h)}" rx="0.6" fill="{shade}"/>')
    flakes_css.append(
        f"@keyframes fl{k}{{0%,{p(t)}{{opacity:0;transform:translate({f(x)}px,{f(y)}px) rotate(0deg)}}"
        f"{p(t + 0.02)},{p(t + 0.45)}{{opacity:1}}"
        f"{p(t + 0.9)},100%{{opacity:0;transform:translate({f(x + dx)}px,{f(y + dy)}px) rotate({f(r)}deg)}}}}"
        f".fl{k}{{animation-name:fl{k}}}")
FLAKES_SVG = "".join(FLAKES_SVG)

# hologram sticker, avatar, QR code
HX, HY, HW, HH = X0 + CW - 40 - 92, Y0 + CH - 36 - 50, 92, 50
AR = 50
ACX, ACY = X0 + CW - 40 - AR, Y0 + 192
QM = 2.8                                  # QR module size
QR_MATRIX = qr.encode(STORE_URL, "Q")
QS = (len(QR_MATRIX) + 4) * QM            # plate with a two-module quiet zone
QX, QY = X0 + CW - 44 - QS, BY - 4
HOW_X = X0 + 286

STYLE = f"""
.a{{animation-duration:{T}s;animation-iteration-count:infinite;animation-timing-function:linear}}
.float{{animation:float 6s ease-in-out infinite}}
@keyframes float{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-6px)}}}}
.shadow{{transform-origin:{f(CX)}px 426px;animation:shadow 6s ease-in-out infinite}}
@keyframes shadow{{0%,100%{{transform:scale(1);opacity:.5}}50%{{transform:scale(.93);opacity:.36}}}}
.flip{{transform-origin:{f(CX)}px {f(CY)}px;animation-name:flip}}
@keyframes flip{{
0%,{p(FLIP1[0])}{{transform:scaleX(1);animation-timing-function:cubic-bezier(.55,0,.95,.6)}}
{p(FLIP1[1])}{{transform:scaleX(.002);animation-timing-function:cubic-bezier(.05,.4,.45,1)}}
{p(FLIP1[2])},{p(FLIP2[0])}{{transform:scaleX(1);animation-timing-function:cubic-bezier(.55,0,.95,.6)}}
{p(FLIP2[1])}{{transform:scaleX(.002);animation-timing-function:cubic-bezier(.05,.4,.45,1)}}
{p(FLIP2[2])},100%{{transform:scaleX(1)}}}}
.shade{{opacity:0;animation-name:shade}}
@keyframes shade{{0%,{p(FLIP1[0])}{{opacity:0}}{p(FLIP1[1])}{{opacity:.6}}{p(FLIP1[2])},{p(FLIP2[0])}{{opacity:0}}{p(FLIP2[1])}{{opacity:.6}}{p(FLIP2[2])},100%{{opacity:0}}}}
.front{{animation-name:front}}
@keyframes front{{0%,{p(FLIP1[1] - .01)}{{opacity:1}}{p(FLIP1[1])},{p(FLIP2[1] - .01)}{{opacity:0}}{p(FLIP2[1])},100%{{opacity:1}}}}
.back{{opacity:0;animation-name:back}}
@keyframes back{{0%,{p(FLIP1[1] - .01)}{{opacity:0}}{p(FLIP1[1])},{p(FLIP2[1] - .01)}{{opacity:1}}{p(FLIP2[1])},100%{{opacity:0}}}}
.sheen{{animation-name:sheen}}
@keyframes sheen{{0%,{p(SHEEN[0])}{{transform:translateX(0)}}{p(SHEEN[1])},100%{{transform:translateX(1060px)}}}}
.holo{{animation:holo 5s ease-in-out infinite alternate}}
@keyframes holo{{from{{transform:translateX(0)}}to{{transform:translateX(-200px)}}}}
.foil{{animation:foil 4s ease-in-out infinite alternate}}
@keyframes foil{{from{{transform:translateX(0)}}to{{transform:translateX(-600px)}}}}
.spark{{opacity:0;animation:spark 2.6s ease-in-out infinite}}
@keyframes spark{{0%,100%{{opacity:0;transform:scale(.2) rotate(0deg)}}50%{{opacity:1;transform:scale(1) rotate(45deg)}}}}
.scr{{stroke-dasharray:{f(LEN)} {f(LEN + 200)};stroke-dashoffset:{f(LEN + 60)};animation-name:scr}}
@keyframes scr{{0%,{p(SCR0 - .01)}{{stroke-dashoffset:{f(LEN + 60)}}}{p(SCR0)}{{stroke-dashoffset:{f(LEN)}}}{p(SCR1)},{p(FLIP2[1])}{{stroke-dashoffset:0}}{p(FLIP2[1] + .01)},100%{{stroke-dashoffset:{f(LEN + 60)}}}}}
.silver{{animation-name:silver}}
@keyframes silver{{0%,{p(SCR1)}{{opacity:1}}{p(CLEAN)},{p(FLIP2[1])}{{opacity:0}}{p(FLIP2[1] + .01)},100%{{opacity:1}}}}
.coin{{opacity:0;animation-name:coin}}
@keyframes coin{{{"".join(coin_kf)}}}
.fl{{opacity:0;animation-duration:{T}s;animation-iteration-count:infinite;animation-timing-function:cubic-bezier(.2,.6,.4,1)}}
{"".join(flakes_css)}
.lbl1{{animation-name:lbl1}}
@keyframes lbl1{{0%,{p(DELIVERED - .15)}{{opacity:1}}{p(DELIVERED)},{p(FLIP2[1])}{{opacity:0}}{p(FLIP2[1] + .01)},100%{{opacity:1}}}}
.lbl2{{opacity:0;animation-name:lbl2}}
@keyframes lbl2{{0%,{p(DELIVERED)}{{opacity:0}}{p(DELIVERED + .2)},{p(FLIP2[1])}{{opacity:1}}{p(FLIP2[1] + .01)},100%{{opacity:0}}}}
.codeglow{{opacity:0;filter:url(#blur);animation:codeglow {T}s linear infinite}}
@keyframes codeglow{{0%,{p(DELIVERED - .1)}{{opacity:0}}{p(DELIVERED + .25)}{{opacity:.95}}{p(DELIVERED + 1.4)},100%{{opacity:0}}}}
.blink{{animation:blink 1.1s steps(1) infinite}}
@keyframes blink{{50%{{fill-opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""

HOLO_STOPS = "".join(
    f'<stop offset="{f(i / 12 * 100)}%" stop-color="{c}"/>'
    for i, c in enumerate([CYAN, BLUE, PURPLE, PINK, AMBER, GREEN, CYAN,
                           BLUE, PURPLE, PINK, AMBER, GREEN, CYAN]))
GOLD = ["#fff1c2", "#fbbf24", "#b7791f", "#fff6d5", "#f59e0b", "#8a5a00", "#fff1c2"]
FOIL_STOPS = {
    "EPIC": "".join(f'<stop offset="{f(i / 12 * 100)}%" stop-color="{c}"/>'
                    for i, c in enumerate([PURPLE, PINK, AMBER, GREEN, CYAN, BLUE, PURPLE,
                                           PINK, AMBER, GREEN, CYAN, BLUE, PURPLE])),
    "LEGENDARY": "".join(f'<stop offset="{f(i / 12 * 100)}%" stop-color="{GOLD[i % 6]}"/>' for i in range(13)),
}
SPARKS = [(X0 + 210, Y0 + 150, 0), (X0 + 420, Y0 + 132, .9), (ACX - 58, ACY + 46, 1.7), (ACX + 46, ACY - 60, .4),
          (X0 + 90, Y0 + 300, 1.3), (X0 + 330, Y0 + 292, 2.1), (ACX + 10, ACY + 74, .7)]


# ── visitor extras ───────────────────────────────────────────────────────────
def image_mime(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    return ""


def identicon_png(seed, size=120):
    """GitHub-style 5x5 identicon as a PNG; the fallback when an avatar can't be fetched."""
    hsh = hashlib.sha256(seed.encode()).digest()
    hue = hsh[0] / 255
    r, g, b = (int(255 * (0.5 + 0.45 * math.cos(2 * math.pi * (hue + o)))) for o in (0, 1 / 3, 2 / 3))
    cells = [[False] * 5 for _ in range(5)]
    for i in range(15):
        row, col = i % 5, i // 5
        on = hsh[1 + i] % 2 == 0
        cells[row][2 - col] = cells[row][2 + col] = on
    px = size // 6
    margin = (size - px * 5) // 2
    rows = []
    for y in range(size):
        line = bytearray([0])
        cy = (y - margin) // px
        for x in range(size):
            cx = (x - margin) // px
            on = 0 <= cy < 5 and 0 <= cx < 5 and cells[cy][cx]
            line += bytes((r, g, b) if on else (240, 240, 240))
        rows.append(bytes(line))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def avatar_svg(card, a1):
    data = card.avatar if image_mime(card.avatar) else identicon_png(card.name)
    href = f"data:{image_mime(data)};base64,{base64.b64encode(data).decode()}"
    return f"""<circle cx="{ACX}" cy="{ACY}" r="{AR + 7}" fill="{a1}" fill-opacity=".08"/>
<circle cx="{ACX}" cy="{ACY}" r="{AR + 4}" fill="none" stroke="{a1}" stroke-width="2.5" filter="url(#glow)"/>
<image href="{href}" x="{ACX - AR}" y="{ACY - AR}" width="{2 * AR}" height="{2 * AR}" preserveAspectRatio="xMidYMid slice" clip-path="url(#avClip)"/>
<circle cx="{ACX}" cy="{ACY}" r="{AR}" fill="url(#avGloss)"/>"""


def foil_border(rarity):
    if rarity not in FOIL_STOPS:
        return ""
    return (f'<g mask="url(#ring)"><g class="foil"><rect x="{X0 - 10}" y="{Y0 - 10}" width="{CW * 2 + 20}" '
            f'height="{CH + 20}" fill="url(#foilG)"/></g></g>')


def sparks(rarity):
    if rarity != "LEGENDARY":
        return ""
    star = "M0 -7L1.6 -1.6L7 0L1.6 1.6L0 7L-1.6 1.6L-7 0L-1.6 -1.6Z"
    return "".join(f'<g transform="translate({f(x)} {f(y)})"><path class="spark" d="{star}" fill="#fff6d5" '
                   f'style="animation-delay:{d}s"/></g>' for x, y, d in SPARKS)


def name_svg(card, a1):
    """The big name. Owner: stretched to the full width. Visitors: sized to fit
    left of the avatar, with the @ in the accent colour."""
    if card.stretch:
        return (f'<text x="{X0 + 44}" y="{Y0 + 246}" font-family="{DISPLAY}" font-size="68" font-weight="700" '
                f'font-style="italic" font-stretch="condensed" letter-spacing="1" textLength="436" '
                f'lengthAdjust="spacingAndGlyphs" fill="url(#name)">{escape(card.name)}</text>')
    room = ACX - AR - 18 - (X0 + 44)
    size = 68.0
    width = display_width(card.name, size, 1)
    if width > room:
        size = max(30.0, size * room / width)
        width = min(room, display_width(card.name, size, 1))
    y = Y0 + 246 - (68 - size) * 0.3
    at_sign, rest = (card.name[0], card.name[1:]) if card.name.startswith("@") else ("", card.name)
    lead = f'<tspan fill="{a1}" fill-opacity=".85">{at_sign}</tspan>' if at_sign else ""
    return (f'<text x="{X0 + 44}" y="{f(y)}" font-family="{DISPLAY}" font-size="{f(size)}" font-weight="700" '
            f'font-style="italic" letter-spacing="1" textLength="{f(width)}" lengthAdjust="spacingAndGlyphs" '
            f'fill="url(#name)">{lead}{escape(rest)}</text>')


def pill_svg(card, a1):
    label = card.rarity or "REGION · GLOBAL"
    x, w = X0 + CW - 40 - 140, 140
    star = ""
    tx = x + w / 2
    if card.rarity:
        sx = x + 18
        star = (f'<path d="M{f(sx)} {Y0 + 74}l2.1 4.4 4.8 .6-3.5 3.3.9 4.7-4.3-2.3-4.3 2.3.9-4.7-3.5-3.3 4.8-.6z" '
                f'fill="{a1}"/>')
        tx = x + w / 2 + 8
    return (f'<rect x="{x}" y="{Y0 + 68}" width="{w}" height="24" rx="12" fill="{a1}" fill-opacity=".07" '
            f'stroke="{a1}" stroke-opacity=".4"/>{star}'
            f'<text x="{f(tx)}" y="{Y0 + 84.5}" text-anchor="middle" font-family="{MONO}" font-size="11" '
            f'letter-spacing="2" fill="{a1}">{label}</text>')


def code_svgs(code):
    runs = tokens(code)
    size = min(31.0, (PW - 40) / (0.6 * len(code)))
    w = len(code) * size * 0.6
    x, y = CX - w / 2, PY + PH / 2 + size * 0.36
    return code_line(x, y, size, runs, "codeglow"), code_line(x, y, size, runs)


# ── the card ─────────────────────────────────────────────────────────────────
def render(card):
    a1, a2, tint = RARITIES[card.rarity][:3] if card.rarity else OWNER_THEME
    bars, bdigits = barcode(card.number)
    glow_svg, code_svg = code_svgs(card.code)
    qr_path = qr.svg_path(QR_MATRIX, QX + 2 * QM, QY + 2 * QM, QM)
    visitor = bool(card.rarity)
    desc = (f"An FGG Store game card. It flips over, a coin scratches the silver panel, and the code "
            f"underneath reads: {card.code}. The QR code on the back opens fggstore.com.")
    foil_def = (f'<linearGradient id="foilG" gradientUnits="userSpaceOnUse" x1="{X0 - 10}" y1="0" '
                f'x2="{X0 + CW * 2 + 10}" y2="0">{FOIL_STOPS[card.rarity]}</linearGradient>'
                f'<mask id="ring" maskUnits="userSpaceOnUse" x="0" y="0" width="{VW}" height="{VH}">'
                f'<path d="{CARD}" fill="none" stroke="#fff" stroke-width="4"/></mask>'
                if card.rarity in FOIL_STOPS else "")
    av_def = (f'<clipPath id="avClip"><circle cx="{ACX}" cy="{ACY}" r="{AR}"/></clipPath>'
              f'<radialGradient id="avGloss" cx=".3" cy=".2" r=".9"><stop offset="0" stop-color="#fff" stop-opacity=".28"/>'
              f'<stop offset=".45" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".25"/></radialGradient>'
              if visitor else "")
    border = foil_border(card.rarity)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VW} {VH}" width="{VW}" height="{VH}" role="img" aria-labelledby="t d">
<title id="t">{escape(card.title)}</title>
<desc id="d">{escape(desc)}</desc>
<defs>
<style>{FONTS}{STYLE}</style>
<clipPath id="cardClip"><path d="{CARD}"/></clipPath>
<clipPath id="holoClip"><rect x="{HX}" y="{HY}" width="{HW}" height="{HH}" rx="8"/></clipPath>
<linearGradient id="bgF" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#06233a"/><stop offset=".5" stop-color="#0a1628"/><stop offset="1" stop-color="#0e0b2b"/></linearGradient>
<linearGradient id="bgB" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0a1628"/><stop offset="1" stop-color="#060f1d"/></linearGradient>
<radialGradient id="gC" cx="1" cy="0" r=".9"><stop offset="0" stop-color="{a1}" stop-opacity=".26"/><stop offset="1" stop-color="{a1}" stop-opacity="0"/></radialGradient>
<radialGradient id="gP" cx="0" cy="1" r=".85"><stop offset="0" stop-color="{a2}" stop-opacity=".22"/><stop offset="1" stop-color="{a2}" stop-opacity="0"/></radialGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a1}" stop-opacity=".9"/><stop offset=".45" stop-color="{a1}" stop-opacity=".12"/><stop offset="1" stop-color="{a2}" stop-opacity=".55"/></linearGradient>
<linearGradient id="brand" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5ff3ff"/><stop offset=".45" stop-color="#00e5ff"/><stop offset="1" stop-color="#3d8bff"/></linearGradient>
<linearGradient id="divider" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#00e5ff" stop-opacity="0"/><stop offset=".25" stop-color="#00e5ff" stop-opacity=".5"/><stop offset=".75" stop-color="#00e5ff" stop-opacity=".5"/><stop offset="1" stop-color="#00e5ff" stop-opacity="0"/></linearGradient>
<linearGradient id="name" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="{tint}"/></linearGradient>
<linearGradient id="sheenG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#e9fdff" stop-opacity=".2"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="holoG" gradientUnits="userSpaceOnUse" x1="{HX - 10}" y1="0" x2="{HX + 310}" y2="0">{HOLO_STOPS}</linearGradient>
<linearGradient id="silverG" x1="0" y1="0" x2="1" y2=".6"><stop offset="0" stop-color="#8f99a4"/><stop offset=".2" stop-color="#e9eef3"/><stop offset=".42" stop-color="#a9b3be"/><stop offset=".6" stop-color="#f5f8fb"/><stop offset=".82" stop-color="#9aa4af"/><stop offset="1" stop-color="#d7dde3"/></linearGradient>
<radialGradient id="coinG" cx=".38" cy=".32" r=".75"><stop offset="0" stop-color="#fff6cf"/><stop offset=".35" stop-color="#ffd54a"/><stop offset=".78" stop-color="#e0a100"/><stop offset="1" stop-color="#9c6a00"/></radialGradient>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="{a1}" fill-opacity=".11"/></pattern>
<pattern id="foil" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(35)"><rect width="1.2" height="5" fill="#fff" fill-opacity=".28"/></pattern>
<pattern id="print" width="44" height="18" patternUnits="userSpaceOnUse"><text x="2" y="12" font-family="{LOGO}" font-size="9" font-weight="700" font-style="italic" fill="#5a6470" fill-opacity=".28">FGG</text></pattern>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="blur" x="-20%" y="-60%" width="140%" height="220%"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="soft" x="-30%" y="-200%" width="160%" height="500%"><feGaussianBlur stdDeviation="12"/></filter>
<mask id="scratch" maskUnits="userSpaceOnUse" x="0" y="0" width="{VW}" height="{VH}">
<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="12" fill="#fff"/>
<polyline class="a scr" points="{" ".join(f"{f(x)},{f(y)}" for x, y in pts)}" fill="none" stroke="#000" stroke-width="50" stroke-linecap="round" stroke-linejoin="round"/>
</mask>
{foil_def}{av_def}
</defs>

<ellipse class="shadow" cx="{f(CX)}" cy="426" rx="250" ry="10" fill="#000" filter="url(#soft)"/>
<g class="float"><g class="a flip">

<!-- FRONT -->
<g class="a front">
<path d="{CARD}" fill="url(#bgF)"/>
<g clip-path="url(#cardClip)">
<rect x="{X0}" y="{Y0}" width="{CW}" height="{CH}" fill="url(#gC)"/>
<rect x="{X0}" y="{Y0}" width="{CW}" height="{CH}" fill="url(#gP)"/>
<rect x="{X0}" y="{Y0}" width="{CW}" height="{CH}" fill="url(#dots)"/>
<text x="{X0 + CW - 28}" y="{Y0 + 292}" text-anchor="end" font-family="{MONO}" font-size="250" font-weight="400" fill="{a1}" fill-opacity=".045">{{}}</text>
<g class="a sheen"><rect x="{X0 - 330}" y="{Y0 - 160}" width="170" height="{CH + 320}" fill="url(#sheenG)" transform="rotate(22 {X0 - 245} {f(CY)})"/></g>
</g>
<path d="{CARD}" fill="none" stroke="url(#edge)" stroke-width="1.6"/>
{border}
<path d="M{X0} {Y0 + CUT}L{X0 + CUT} {Y0}" stroke="{a1}" stroke-width="3" filter="url(#glow)"/>

<text x="{X0 + 44}" y="{Y0 + 78}" font-family="{LOGO}" font-size="46" font-weight="700" font-style="italic" letter-spacing="-0.5" fill="url(#brand)" filter="url(#glow)">FGG</text>
<rect x="{X0 + 130}" y="{Y0 + 50}" width="1.2" height="26" fill="url(#divider)"/>
<text x="{X0 + 142}" y="{Y0 + 69}" font-family="{LOGO}" font-size="14" font-weight="700" font-style="italic" letter-spacing="2.5" fill="#a9e9f2">STORE</text>
<text x="{X0 + CW - 40}" y="{Y0 + 56}" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="3.5" fill="{MUTED}">DIGITAL CODE</text>
{pill_svg(card, a1)}

<text x="{X0 + 48}" y="{Y0 + 178}" font-family="{MONO}" font-size="11.5" letter-spacing="4" fill="{DIM}">ISSUED TO</text>
{name_svg(card, a1)}
<text x="{X0 + 48}" y="{Y0 + 282}" font-family="{MONO}" font-size="15" letter-spacing="6" fill="{a1}">{escape(card.subtitle)}</text>
<text x="{X0 + 48}" y="{Y0 + CH - 34}" font-family="{MONO}" font-size="13" letter-spacing="1.5" fill="{MUTED}">fggstore.com</text>
{avatar_svg(card, a1) if visitor else ""}
{sparks(card.rarity)}

<g clip-path="url(#holoClip)">
<rect x="{HX}" y="{HY}" width="{HW}" height="{HH}" fill="#20304a"/>
<g class="holo"><rect x="{HX - 10}" y="{HY}" width="420" height="{HH}" fill="url(#holoG)" fill-opacity=".85"/></g>
<rect x="{HX}" y="{HY}" width="{HW}" height="{HH}" fill="url(#foil)"/>
<text x="{HX + HW / 2}" y="{HY + 33}" text-anchor="middle" font-family="{LOGO}" font-size="22" font-weight="700" font-style="italic" fill="#fff" fill-opacity=".7">FGG</text>
</g>
<rect x="{HX}" y="{HY}" width="{HW}" height="{HH}" rx="8" fill="none" stroke="#fff" stroke-opacity=".45"/>
</g>

<!-- BACK -->
<g class="a back">
<path d="{CARD}" fill="url(#bgB)"/>
<g clip-path="url(#cardClip)">
<rect x="{X0}" y="{Y0}" width="{CW}" height="{CH}" fill="url(#dots)"/>
<rect x="{X0}" y="{Y0}" width="{CW}" height="{CH}" fill="url(#gC)" opacity=".5"/>
</g>
<path d="{CARD}" fill="none" stroke="url(#edge)" stroke-width="1.6"/>
{border}

<text class="a lbl1" x="{f(CX)}" y="{Y0 + 44}" text-anchor="middle" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{MUTED}">SCRATCH GENTLY TO REVEAL YOUR CODE</text>
<g class="a lbl2"><path d="M{f(CX - 83)} {Y0 + 39}l4 4.5l8 -9" fill="none" stroke="{GREEN}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><text x="{f(CX - 63)}" y="{Y0 + 44}" font-family="{MONO}" font-size="12" letter-spacing="3.5" fill="{GREEN}">CODE DELIVERED</text></g>

<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="12" fill="#020d1a" stroke="{a1}" stroke-opacity=".3"/>
{glow_svg}
{code_svg}
<g mask="url(#scratch)"><g class="a silver">
<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="12" fill="url(#silverG)"/>
<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="12" fill="url(#print)"/>
<text x="{f(CX)}" y="{PY + PH / 2 + 5}" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" letter-spacing="7" fill="#4b5560" fill-opacity=".75">SCRATCH HERE</text>
</g></g>

<g fill="{TEXT}" fill-opacity=".92">{bars}</g>
<g font-family="{MONO}" font-size="12" fill="{MUTED}">{bdigits}</g>

<text x="{HOW_X}" y="{BY + 8}" font-family="{MONO}" font-size="11" letter-spacing="3" fill="{a1}">HOW TO REDEEM</text>
<g font-family="{MONO}" font-size="13.5" fill="#c9d1d9">
<text x="{HOW_X}" y="{BY + 32}"><tspan fill="{DIM}">01</tspan><tspan x="{HOW_X + 32}">scratch the panel</tspan></text>
<text x="{HOW_X}" y="{BY + 54}"><tspan fill="{DIM}">02</tspan><tspan x="{HOW_X + 32}">read the code</tspan></text>
<text x="{HOW_X}" y="{BY + 76}"><tspan fill="{DIM}">03</tspan><tspan x="{HOW_X + 32}">ship it</tspan><tspan class="blink" fill="{a1}">_</tspan></text>
</g>

<rect x="{f(QX)}" y="{f(QY)}" width="{f(QS)}" height="{f(QS)}" rx="6" fill="#eef3f8"/>
<path d="{qr_path}" fill="#0a1628"/>
<text x="{f(QX + QS / 2)}" y="{f(QY + QS + 14)}" text-anchor="middle" font-family="{MONO}" font-size="9" letter-spacing="1.5" fill="{DIM}">FGGSTORE.COM</text>

<text x="{X0 + 44}" y="{Y0 + CH - 24}" font-family="{MONO}" font-size="10" letter-spacing="1" fill="{DIM}">REGION-FREE · NO VPN NEEDED · NON-REFUNDABLE ONCE MERGED</text>
<text x="{X0 + CW - 44}" y="{Y0 + CH - 24}" text-anchor="end" font-family="{LOGO}" font-size="15" font-weight="700" font-style="italic" fill="{a1}">FGG</text>

<g>{FLAKES_SVG}</g>
<g class="a coin">
<circle r="23" fill="url(#coinG)" stroke="#8a5d00" stroke-width="1.5"/>
<circle r="17.5" fill="none" stroke="#a87400" stroke-opacity=".7" stroke-dasharray="2 2.2"/>
<text y="5.5" text-anchor="middle" font-family="{LOGO}" font-size="15" font-weight="700" font-style="italic" fill="#8a5d00">GG</text>
</g>
</g>

<path class="a shade" d="{CARD}" fill="#000"/>
</g></g>
</svg>
"""


# ── visitor cards ────────────────────────────────────────────────────────────
CODES = [
    "while alive { ship() }",
    'return "GG";',
    "for (;;) { learn(); }",
    "try { deploy() } catch {}",
    "sudo make coffee",
    "await sleep(8 * HOURS);",
    "// works on my machine",
    "SELECT * FROM luck;",
    "npm install confidence",
    'if bug { blame("DNS") }',
    'git commit -m "fixed"',
    "while (coffee) code();",
    "export const gg = true;",
    "go run ./weekend",
    'console.log("hi mom");',
    "ping fggstore.com",
    "throw new RageQuit();",
    "while (!win) retry();",
    "lives++;",
    "exit(0) // gg wp",
    "git push origin main",
    "docker compose up",
    "let respawn = 3;",
    "if (lag) { blame(wifi) }",
]


MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()


def roll(user_id):
    """Rarity and code line for an account. Fixed per account: no rerolls."""
    h = hashlib.sha256(f"fgg-card:{user_id}".encode()).digest()
    pick = int.from_bytes(h[:4], "big") % 100
    for rarity, (*_, odds) in RARITIES.items():
        if pick < odds:
            break
        pick -= odds
    return rarity, CODES[int.from_bytes(h[4:8], "big") % len(CODES)]


def visitor_card(login, user_id, number, avatar=b"", issued=None):
    rarity, code = roll(user_id)
    issued = issued or dt.date.today()
    return Card(name=f"@{login.upper()}", subtitle=f"No. {number:03d} · {MONTHS[issued.month - 1]} {issued.year}", number=number,
                code=code, title=f"FGG card No. {number:03d}, {rarity.lower()}, issued to @{login}",
                rarity=rarity, avatar=avatar)


def main(argv):
    if argv[:1] == ["--samples"]:
        out = argv[1]
        os.makedirs(out, exist_ok=True)
        for i, rarity in enumerate(RARITIES):
            c = visitor_card("your-name", 0, 42, issued=dt.date(2026, 12, 12))
            c.rarity, c.code = rarity, CODES[i * 5]
            c.title = f"Sample FGG card, {rarity.lower()}"
            path = os.path.join(out, f"{rarity.lower()}.svg")
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(render(c))
            print("wrote", path)
        return
    svg = render(owner_card())
    with open(argv[0], "w", encoding="utf-8", newline="\n") as fh:
        fh.write(svg)
    print(f"wrote {argv[0]}: {len(svg.encode())} bytes")


if __name__ == "__main__":
    main(sys.argv[1:])
