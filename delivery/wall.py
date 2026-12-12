"""The card drop shown in the README: a face-down card waiting for the next
visitor, the latest pulls, and the button to pull one.

The whole image links to the "Pull a card" issue, so it is the button.
"""
import base64

from card import (CYAN, DIM, GREEN, DISPLAY, FONTS, MUTED, MONO, LOGO, RARITIES, TEXT, card_path, display_width,
                  escape, f, identicon_png, image_mime)

W, H = 720, 262
ROWS = 5


def avatar_href(data, seed):
    data = data if image_mime(data) else identicon_png(seed, 48)
    return f"data:{image_mime(data)};base64,{base64.b64encode(data).decode()}"


def mystery_card(next_no):
    x, y, w, h = 24, 64, 212, 134
    path = card_path(x, y, w, h, 16, 12)
    return f"""<g class="tilt">
<path d="{path}" fill="url(#bgM)"/>
<g clip-path="url(#mClip)">
<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#print)"/>
<g class="sweep"><rect x="{x - 160}" y="{y - 40}" width="90" height="{h + 80}" fill="url(#sheenG)" transform="rotate(20 {x - 115} {y + h / 2})"/></g>
</g>
<path class="pulse" d="{path}" fill="none" stroke="{CYAN}" stroke-width="1.6"/>
<text class="q" x="{x + w / 2}" y="{y + 84}" text-anchor="middle" font-family="{LOGO}" font-size="72" font-weight="700" font-style="italic" fill="url(#holoQ)" filter="url(#glow)">?</text>
<text x="{x + w / 2}" y="{y + h - 16}" text-anchor="middle" font-family="{MONO}" font-size="11" letter-spacing="2.5" fill="{MUTED}">No. {next_no:03d} · YOURS?</text>
</g>"""


def rows(cards, avatars):
    x0, x1, y0, rh = 262, 696, 64, 134 / ROWS
    out = []
    latest = sorted(cards, key=lambda c: c["no"], reverse=True)[:ROWS]
    for i in range(ROWS):
        y = y0 + i * rh
        if i:
            out.append(f'<rect x="{x0}" y="{f(y)}" width="{x1 - x0}" height="1" fill="#fff" fill-opacity=".06"/>')
        cy = y + rh / 2
        if i >= len(latest):
            hint = "be the first" if not cards and i == 0 else ""
            out.append(f'<circle cx="{x0 + 14}" cy="{f(cy)}" r="9" fill="none" stroke="{DIM}" stroke-opacity=".5" stroke-dasharray="2 3"/>')
            out.append(f'<text x="{x0 + 34}" y="{f(cy + 4)}" font-family="{MONO}" font-size="11" letter-spacing="2" fill="{DIM}">'
                       f'{hint or "· · ·"}</text>')
            continue
        c = latest[i]
        accent = RARITIES[c["rarity"]][0]
        name = f"@{c['login'].upper()}"
        size = 19.0
        room = 236
        width = display_width(name, size, .5)
        if width > room:
            size = max(11.0, size * room / width)
            width = min(room, display_width(name, size, .5))
        out.append(f'<clipPath id="r{i}"><circle cx="{x0 + 14}" cy="{f(cy)}" r="10"/></clipPath>')
        out.append(f'<image href="{avatar_href(avatars.get(c["id"], b""), c["login"])}" x="{x0 + 4}" y="{f(cy - 10)}" '
                   f'width="20" height="20" preserveAspectRatio="xMidYMid slice" clip-path="url(#r{i})"/>')
        out.append(f'<circle cx="{x0 + 14}" cy="{f(cy)}" r="10.5" fill="none" stroke="{accent}" stroke-width="1.4"/>')
        out.append(f'<text x="{x0 + 34}" y="{f(cy + 6.5)}" font-family="{DISPLAY}" font-size="{f(size)}" font-weight="700" '
                   f'font-style="italic" letter-spacing=".5" textLength="{f(width)}" lengthAdjust="spacingAndGlyphs" '
                   f'fill="{TEXT}"><tspan fill="{accent}">@</tspan>{escape(name[1:])}</text>')
        out.append(f'<text x="{x1 - 74}" y="{f(cy + 4)}" text-anchor="end" font-family="{MONO}" font-size="10.5" '
                   f'letter-spacing="1.5" fill="{accent}">{c["rarity"]}</text>')
        out.append(f'<text x="{x1}" y="{f(cy + 4)}" text-anchor="end" font-family="{MONO}" font-size="10.5" '
                   f'letter-spacing="1" fill="{DIM}">No. {c["no"]:03d}</text>')
        if i == 0:
            out.append(f'<text class="new" x="{f(x0 + 40 + width)}" y="{f(cy + 3.5)}" font-family="{MONO}" font-size="9" '
                       f'font-weight="700" letter-spacing="1.5" fill="{GREEN}">NEW</text>')
    return "".join(out)


def render_wall(cards, avatars):
    """cards: registry entries (no, login, id, rarity); avatars: id -> image bytes."""
    next_no = max([c["no"] for c in cards], default=1) + 1
    issued = next_no - 1
    panel = card_path(1, 1, W - 2, H - 2, 22, 18)
    holo = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in
                   [(0, "#5ff3ff"), (.35, "#6494ff"), (.65, "#bf5af2"), (1, "#5ff3ff")])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d">
<title id="t">Pull your own FGG card</title>
<desc id="d">{issued} cards issued so far. A bot delivers your own FGG game card with your GitHub name on it. Click to pull one, or follow.</desc>
<defs>
<style>{FONTS}
.tilt{{transform-origin:130px 131px;animation:tilt 6s ease-in-out infinite}}
@keyframes tilt{{0%,100%{{transform:rotate(-2deg) translateY(0)}}50%{{transform:rotate(1.5deg) translateY(-3px)}}}}
.pulse{{animation:pulse 2.4s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{stroke-opacity:.35}}50%{{stroke-opacity:1}}}}
.q{{animation:q 2.4s ease-in-out infinite}}
@keyframes q{{0%,100%{{opacity:.75}}50%{{opacity:1}}}}
.sweep{{animation:sweep 3.6s ease-in-out infinite}}
@keyframes sweep{{0%,30%{{transform:translateX(0)}}70%,100%{{transform:translateX(420px)}}}}
.cta{{animation:sweep2 3.6s ease-in-out infinite}}
@keyframes sweep2{{0%,40%{{transform:translateX(0)}}85%,100%{{transform:translateX(900px)}}}}
.nudge{{animation:nudge 1.2s ease-in-out infinite}}
@keyframes nudge{{0%,100%{{transform:translateX(0)}}50%{{transform:translateX(5px)}}}}
.new{{animation:blink 1.4s steps(1) infinite}}
@keyframes blink{{50%{{fill-opacity:.25}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<linearGradient id="bgP" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#06233a"/><stop offset=".55" stop-color="#0a1628"/><stop offset="1" stop-color="#0e0b2b"/></linearGradient>
<linearGradient id="bgM" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0f2742"/><stop offset="1" stop-color="#091322"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity=".8"/><stop offset=".5" stop-color="{CYAN}" stop-opacity=".1"/><stop offset="1" stop-color="#bf5af2" stop-opacity=".5"/></linearGradient>
<linearGradient id="brand" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5ff3ff"/><stop offset=".45" stop-color="#00e5ff"/><stop offset="1" stop-color="#3d8bff"/></linearGradient>
<linearGradient id="holoQ" x1="0" y1="0" x2="1" y2="1">{holo}</linearGradient>
<linearGradient id="sheenG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#e9fdff" stop-opacity=".22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="ctaG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}" stop-opacity=".2"/><stop offset="1" stop-color="#6494ff" stop-opacity=".12"/></linearGradient>
<pattern id="print" width="40" height="16" patternUnits="userSpaceOnUse"><text x="2" y="11" font-family="{LOGO}" font-size="8" font-weight="700" font-style="italic" fill="{CYAN}" fill-opacity=".1">FGG</text></pattern>
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="{CYAN}" fill-opacity=".09"/></pattern>
<clipPath id="mClip"><path d="{card_path(24, 64, 212, 134, 16, 12)}"/></clipPath>
<clipPath id="ctaClip"><rect x="24" y="214" width="672" height="34" rx="17"/></clipPath>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>

<path d="{panel}" fill="url(#bgP)"/>
<path d="{panel}" fill="url(#dots)"/>
<path d="{panel}" fill="none" stroke="url(#edge)" stroke-width="1.5"/>

<text x="26" y="44" font-family="{LOGO}" font-size="27" font-weight="700" font-style="italic" fill="url(#brand)" filter="url(#glow)">CARD DROP</text>
<text x="168" y="43" font-family="{MONO}" font-size="11" letter-spacing="2" fill="{MUTED}">your name on an FGG card</text>
<text x="696" y="43" text-anchor="end" font-family="{MONO}" font-size="11" letter-spacing="2" fill="{MUTED}">ISSUED <tspan font-family="{LOGO}" font-size="24" font-weight="700" font-style="italic" fill="{TEXT}" letter-spacing="1">{issued:03d}</tspan></text>

{mystery_card(next_no)}
{rows(cards, avatars)}

<rect x="24" y="214" width="672" height="34" rx="17" fill="url(#ctaG)" stroke="{CYAN}" stroke-opacity=".55"/>
<g clip-path="url(#ctaClip)"><g class="cta"><rect x="-140" y="200" width="90" height="60" fill="url(#sheenG)" transform="rotate(20 -95 230)"/></g></g>
<text x="46" y="238.5" font-family="{LOGO}" font-size="20" font-weight="700" font-style="italic" letter-spacing=".5" fill="{TEXT}">PULL YOUR CARD</text>
<text x="212" y="235.5" font-family="{MONO}" font-size="11" letter-spacing=".5" fill="{MUTED}">click or just follow · one per account · delivered by a bot</text>
<g class="nudge"><path d="M662 224l11 7-11 7z" fill="{CYAN}"/></g>
</svg>
"""


if __name__ == "__main__":
    # python delivery/wall.py <checkout of the cards branch>: rebuilds wall.svg from cards.json
    import sys

    from deliver import load_avatars, load_registry, write

    out = sys.argv[1]
    cards = load_registry(out)["cards"]
    write(out, "wall.svg", render_wall(cards, load_avatars(out, cards)))
    print(f"wrote wall.svg with {len(cards)} card(s)")
