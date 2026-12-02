"""Family `chat`: one chat on a phone held in a hand (`chat-mobil`), or in a widget window on a laptop (`chat-okno`).

Header = the title line with the bot avatar, bubbles by `speaker` (customer right on the fill with white text, bot
left on light grey), chips as outlined pills, the placeholder in the input bar; every line drawn once, and the type
grows until the conversation fills the screen.
"""
from kresleni import scena, ui, zarizeni
from kresleni.platno import MIN, WHITE, fit, width

SCALES = (1.9, 1.7, 1.55, 1.42, 1.3, 1.2, 1.1, 1.0, .9, .8, .7, .6, .5, .42)


def _chat(c, x, y, w, h, rows, k):
    s = max(MIN, w * (.036 if w >= 640 else .046) * k)
    p = w * .05
    heads = [r for r in rows if ui.kind(r) == "head" and not r.get("speaker")][:1]
    status = [r for r in rows if "status" in r["role"].lower()][:1]
    holder = [r for r in rows if "placeholder" in r["role"].lower() or "input" in r["role"].lower()][:1]
    body = [r for r in rows if r not in heads + status + holder]
    hs = min(s, w * .055)
    hh = hs * 4.4
    c.rect(x, y, w, hh, c.p["soft"])
    c.rect(x, y + hh - 1.5, w, 1.5, c.p["line"])
    c.circle(x + p + hs * 1.3, y + hh / 2, hs * 1.3, c.p["fill"])
    c.icon("bot", x + p + hs * .55, y + hh / 2 - hs * .75, hs * 1.5, stroke=WHITE, sw=2)
    tx = x + p + hs * 3.2
    hy = y + hh / 2 - (hs * 1.35 if status else hs * .6)
    for r in heads:
        for t in ui.strings(r):
            hy = c.text(tx, hy, w - (tx - x) - p, t, hs * 1.05, 700, lines=1)
    for r in status:
        for t in ui.strings(r):
            c.circle(tx + hs * .3, y + hh / 2 + hs * .7, hs * .26, "#157A3C")
            c.text(tx + hs * .8, y + hh / 2 + hs * .2, w - (tx - x) - p - hs, t, hs * .82, 400, c.p["muted"], lines=1)
    cy = y + hh + s * 1.1
    bw = w * .78
    for r in body:
        kd = ui.kind(r)
        for t in ui.strings(r):
            if kd == "button":
                tw = width(t, s * .9, 700)
                c.rect(x + w - p - tw - s * 1.8, cy, tw + s * 1.8, s * 2.1, WHITE, r=s * 1.05, stroke=c.p["fill"], sw=max(2, s * .1))
                c.text(x + w - p - s * .9, cy + s * .55, tw + 1, t, s * .9, 700, c.p["accent_text"], anchor="end", lines=1)
                cy += s * 2.7
                continue
            me = r.get("speaker") == "customer"
            inner = bw - s * 2
            bh, _ = c.block(inner, t, s, lines=6, lh=1.3)
            lw = min(inner, max(width(l, s) for l in fit(t, inner, s, 400, 6)[1])) + s * 2
            bx = x + w - p - lw if me else x + p
            c.rect(bx, cy, lw, bh + s * 1.1, c.p["fill"] if me else c.p["frame"], r=s * .9)
            c.text(bx + s, cy + s * .55, inner, t, s, 400, on=c.p["fill"] if me else None, lines=6, lh=1.3)
            cy += bh + s * 1.7
    ib = hs * 3.2
    iy = y + h - ib - p * .8
    c.rect(x + p, iy, w - 2 * p - ib - hs * .6, ib, WHITE, r=ib / 2, stroke=c.p["line"], sw=max(1.5, hs * .08))
    c.circle(x + w - p - ib / 2, iy + ib / 2, ib / 2, c.p["fill"])
    c.icon("send", x + w - p - ib * .78, iy + ib * .22, ib * .56, stroke=WHITE, sw=2.2)
    for r in holder:
        for t in ui.strings(r):
            c.text(x + p + hs, iy + (ib - hs) / 2 - hs * .05, w - 2 * p - ib - hs * 2.6, t, hs * .9, 400, c.p["muted"], lines=1)
    return cy <= iy - s * .5


def screen(c, sx, sy, sw, sh, rows, top_pad=0, words=""):
    sy, sh = sy + top_pad, sh - top_pad
    for k in SCALES:
        m = c.mark()
        if _chat(c, sx, sy, sw, sh, rows, k) and c.clean(m):
            return
        if k != SCALES[-1]:
            c.back(m)
    c.bad.append("chat se nevešel na obrazovku")


def draw(c, b, a, over, screen_rows=None):
    rows = over + (screen_rows or [])
    words = " ".join(str(a.get(k) or "") for k in ("scene", "kind")) + " " + str(b.get("industry") or "")
    phone = a.get("look") == "chat-mobil" or c.h > c.w * 1.2
    if phone:
        scena.room(c, 0, 0, c.w, c.h, words, .74)
        dw = min(c.w * .66, c.h * .9 / zarizeni.RATIO["phone"])
        dh = dw * zarizeni.RATIO["phone"]
        dx, dy = (c.w - dw) / 2 - c.w * .03, c.h * .05
        c.clip(0, 0, c.w, c.h)
        scena.hand_back(c, dx, dy, dw, dh)
        c.end()
        sx, sy, sw, sh, top = zarizeni.phone(c, dx, dy, dw, dh)
        screen(c, sx, sy + top, sw, sh - top, rows)
        c.clip(0, 0, c.w, c.h)
        scena.hand_front(c, dx, dy, dw, dh)
        c.end()
        return
    desk = scena.room(c, 0, 0, c.w, c.h, words, .8)
    dw = c.w * .8
    dh = dw * zarizeni.RATIO["laptop"]
    dx, dy = (c.w - dw) / 2, desk + c.h * .06 - dh
    sx, sy, sw, sh, _ = zarizeni.laptop(c, dx, dy, dw, dh)
    c.rect(sx, sy, sw, sh, c.p["soft"])
    ww = sw * .46
    c.rect(sx + sw - ww - sw * .04, sy + sh * .06, ww, sh * .88, WHITE, r=sw * .02, extra=' filter="url(#st)"')
    screen(c, sx + sw - ww - sw * .04, sy + sh * .06, ww, sh * .88, rows)
