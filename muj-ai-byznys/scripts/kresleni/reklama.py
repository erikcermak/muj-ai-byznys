"""Family `reklama`: feed ad, story ad, carousel slide or offer part, in the layout of the paid creatives:
display headline top-left with its last word on an accent block, tick rows, the price chip, and below it the
illustrated scene (or the product it shows, drawn by the product's own family: a video frame, a cover, a chat, a
posts grid, else a device with a page) bleeding to the edges with the pill button on it.

Stories keep the top 13 % and bottom 20 % free for the app's own bars; obrazky_meta adds the platform frame later.
"""
from kresleni import chat, dokument, motivy, mrizka, scena, ui, video, zarizeni
from kresleni.platno import WHITE, last_word, width
from obrazky_nabidka import LOOKS
from obrazky_obrazovka import borrow_index, previews, screen_source, visual_look

SCREENS = {"chat": chat.screen, "mrizka": mrizka.screen}  # device screens drawn by the product's own family


def chip(c, x, y, w, t, s):
    """Accent chip with white bold text (the price tag), wraps to 2 lines; -> (width, height)."""
    h, s2 = c.block(w - s * 1.6, t, s, 700, lines=2, lh=1.15)
    tw = min(w - s * 1.6, width(t, s2, 700)) if h < s2 * 1.6 else w - s * 1.6
    c.rect(x, y, tw + s * 1.6, h + s * .7, c.p["fill"], r=s * .35)
    c.text(x + s * .8, y + s * .35, tw + 1, t, s2, 700, on=c.p["fill"], lines=2, lh=1.15)
    return tw + s * 1.6, h + s * .7


def _text(c, x, y, w, items, k):
    """Overlay text column; -> (bottom, buttons left for the scene)."""
    s = lambda f: max(13, c.w * f * k)
    first, cy, buttons = True, y, []
    for kd, t in items:
        if kd == "head":
            size = s(.115 if first else .05)
            cy = c.text(x, cy, w, t, size, 700, c.p["text"], lines=4 if first else 3, lh=1.05, block=last_word(t) if first else None)
            cy += size * .35
            first = False
        elif kd in ("line", "eyebrow", "bubble", "nav"):
            size = s(.036)
            col = c.p["text_accent"] if kd == "eyebrow" else c.p["text_muted"]
            cy = c.text(x, cy, w, t, size, 700 if kd == "eyebrow" else 400, col, lines=3, lh=1.3) + size * .6
        elif kd == "row":
            size = s(.04)
            c.tick(x + size * .6, cy + size * .62, size * .6)
            cy = c.text(x + size * 1.75, cy, w - size * 1.75, t, size, 700, c.p["text"], lines=2) + size * .5
        elif kd == "badge":
            size = s(.045)
            cy += size * .15
            _, bh = chip(c, x, cy, w, t, size)
            cy += bh + size * .5
        elif kd == "button":
            buttons.append(t)
    return cy, buttons


def draw(c, b, a, over, screen):
    story = c.h / c.w > 1.6
    landscape = c.w > c.h * 1.05
    pad = c.w * .07
    top = c.h * .13 if story else pad
    bottom = c.h - (c.h * .2 if story else 0)
    items = ui.flat(over)
    device = bool(screen) or zarizeni.shows(a)
    src = screen_source(b, a) if screen else None
    kind = zarizeni.device_for(src or a, landscape and not src) if device else None
    if src and len([p for p in previews(b) if not p.get("screen_from")]) == 1 and borrow_index(b, a) % 2:
        kind = {"phone": "laptop", "laptop": "phone"}.get(kind, kind)  # 1 product screen: the next ad shows the other device
    words = " ".join(str(x.get(k) or "") for x in (a, src or {}) for k in ("scene", "kind")) + " " + str(b.get("industry") or "")
    bsize = max(13, c.w * .038)
    by = (bottom if story else c.h) - pad * .6
    band = by - len([1 for kd, _ in items if kd == "button"]) * bsize * 2.8
    col_w = (c.w - 2 * pad) * (.48 if landscape else 1)
    room = (band - top) if landscape else (c.h - top) * .42
    for k in (1.0, .92, .84, .76, .68, .6, .52, .45, .4):
        m = c.mark()
        cy, buttons = _text(c, pad, top, col_w, items, k)
        if cy - top <= room:
            break
        c.back(m)
    if landscape:
        sx, sy, sw, sh = pad + col_w + pad * .6, 0, c.w - pad - col_w - pad * .6, c.h
    else:
        sy = cy + c.h * .02
        sx, sw, sh = 0, c.w, c.h - sy
    floor = None if landscape else band - bsize * .4  # the scene still bleeds under the buttons, its text does not
    look = visual_look(b, a) if screen else None
    fam = (LOOKS["looks"].get(look) or {}).get("svg")
    if a.get("motiv"):  # Rychlý: obrazky_motivy picked what it shows
        motivy.draw(c, sx, sy, sw, sh, a["motiv"], floor)
    elif fam == "video":
        video.box(c, look, sx, sy, sw, sh, screen, words, device=kind if zarizeni.shows(a) else None, floor=floor)
    elif fam == "dokument" and not zarizeni.shows(a):
        dokument.box(c, sx, sy, sw, sh, screen, words, floor=floor)
    elif device:
        zarizeni.shot(c, kind, sx, sy, sw, sh, screen, words, bleed=True, floor=floor, render=SCREENS.get(fam))
    else:
        scena.photo(c, sx, sy, sw, sh, words)
    for t in buttons:
        c.pill(pad, by - bsize * 2.2, t, bsize)
        by -= bsize * 2.8
    if a.get("look") == "karusel-slide":
        for i in range(4):
            c.circle(c.w / 2 + (i - 1.5) * c.w * .03, c.h - pad * .4, c.w * .008, WHITE if i == 0 else c.p["frame2"])
