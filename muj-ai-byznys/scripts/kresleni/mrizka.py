"""Family `mrizka`: posts on 1 phone held in a hand. `prispevky-mrizka` = a profile (avatar, business name) over a
grid with exactly 1 tile per line, so no tile is empty; `prispevek-mobil` = 1 post: header, the square post with the
headline, actions, caption lines.
"""
from kresleni import scena, ui, zarizeni
from kresleni.platno import MIN, WHITE, last_word, mix


def _profile(c, x, y, w, name):
    """Avatar with the business initial and the business name; -> bottom y."""
    r = w * .085
    p = w * .06
    c.circle(x + p + r, y + p + r, r, c.p["fill"])
    if name:
        c.text(x + p + r, y + p + r * .5, r * 1.6, name[:1].upper(), r, 700, anchor="middle", on=c.p["fill"], lines=1)
        c.text(x + p + r * 2.5, y + p + r * .55, w - 2 * p - r * 2.5, name, max(MIN, w * .055), 700, lines=1)
    else:
        c.icon("user", x + p + r * .45, y + p + r * .45, r * 1.1, stroke=WHITE, sw=2)
    c.rect(x, y + p * 1.6 + r * 2, w, max(1.5, w * .004), c.p["line"])
    return y + p * 1.6 + r * 2


def _tile_style(c, i):
    return [(c.p["fill"], True), (c.p["tint"], False), ("#0f766e", True), (mix(c.p["gold"], WHITE, .75), False)][i % 4]


def _grid(c, x, y, w, h, texts):
    n = len(texts)
    cols = 2 if n <= 4 else 3
    rows = -(-n // cols)
    gap = w * .012
    t = min((w - gap * (cols - 1)) / cols, (h - gap * (rows - 1)) / rows)
    th = min((h - gap * (rows - 1)) / rows, t * 1.6)  # tall tiles (like a 3:4 profile grid) so the screen is full
    gx = x + (w - (t * cols + gap * (cols - 1))) / 2
    for i, txt in enumerate(texts):
        tx, ty = gx + (i % cols) * (t + gap), y + (i // cols) * (th + gap)
        bg, white = _tile_style(c, i)
        c.rect(tx, ty, t, th, bg)
        p = t * .1
        for k in (1.0, .88, .76, .66, .56, .48):
            m = c.mark()
            size = max(MIN, t * .15 * k)
            bot = c.text(tx + p, ty + p, t - 2 * p, txt, size, 700, on=bg if white else None, lines=6, lh=1.12,
                         block=None if white else last_word(txt))
            if bot <= ty + th - p * .5:
                break
            c.back(m)
        else:
            c.bad.append("text dlaždice vybíhá z dlaždice: „%s“" % txt)


def _post(c, x, y, w, h, items, name):
    a = w * .05
    c.circle(x + w * .05 + a, y + a * 1.4, a, c.p["fill"])
    if name:
        c.text(x + w * .05 + a * 2.6, y + a * .85, w * .7, name, max(MIN, w * .045), 700, lines=1)
    top = y + a * 3
    heads = ([t for k, t in items if k == "head"] or [t for _, t in items])[:1]
    rest = [it for it in items if it[1] not in heads] + [it for it in items if it[1] in heads][1:]
    side = min(w, h * .62)
    c.rect(x, top, w, side, c.p["fill"])
    for k in (1.0, .85, .72, .6, .5, .42):
        m = c.mark()
        cy = top + side * .14
        for t in heads:
            cy = c.text(x + w * .08, cy, w * .84, t, max(MIN, w * .085 * k), 700, on=c.p["fill"], lines=6, lh=1.1)
        if cy <= top + side * .94:
            break
        c.back(m)
    if cy > top + side:
        c.bad.append("nadpis příspěvku se nevešel do čtverce")
    iy = top + side + w * .04
    s = w * .06
    c.icon("heart", x + w * .05, iy, s, stroke=c.p["ink"], sw=2)
    c.icon("message-circle", x + w * .05 + s * 1.5, iy, s, stroke=c.p["ink"], sw=2)
    c.icon("send", x + w * .05 + s * 3, iy, s, stroke=c.p["ink"], sw=2)
    cy = iy + s * 1.5
    for k, t in rest:
        size = max(MIN, w * .042)
        cy = c.text(x + w * .06, cy, w * .88, t, size, 700 if k == "head" else 400,
                    c.p["ink"] if k != "line" else c.p["muted"], lines=4, lh=1.3) + size * .5
    if cy > y + h:
        c.bad.append("popisek příspěvku se nevešel do telefonu")


def screen(c, x, y, w, h, rows, top_pad=0, words=""):
    """A posts grid on a device screen (zarizeni.frame's `render`): 1 tile per line, no profile name."""
    y += top_pad
    top = _profile(c, x, y, w, None)
    _grid(c, x, top + w * .02, w, y + h - top_pad - top - w * .06, [t for _, t in ui.flat(rows)])


def draw(c, b, a, over, screen):
    items = ui.flat(over + screen)
    texts = [t for _, t in items]
    name = b.get("business_name") if b.get("business_name") not in texts else None
    words = " ".join(str(a.get(k) or "") for k in ("scene", "kind")) + " " + str(b.get("industry") or "")
    scena.room(c, 0, 0, c.w, c.h, words, .74)
    r = zarizeni.RATIO["phone"]
    dw = min(c.w * .66, c.h * .9 / r)
    dh = dw * r
    dx, dy = (c.w - dw) / 2 - c.w * .03, c.h * .05
    c.clip(0, 0, c.w, c.h)
    scena.hand_back(c, dx, dy, dw, dh)
    c.end()
    sx, sy, sw, sh, top = zarizeni.phone(c, dx, dy, dw, dh)
    if a.get("look") == "prispevek-mobil" or len(items) == 1:
        _post(c, sx, sy + top, sw, sh - top, items, name)
    else:
        y = _profile(c, sx, sy + top, sw, name)
        _grid(c, sx, y + sw * .02, sw, sy + sh - y - sw * .06, texts)
    c.clip(0, 0, c.w, c.h)
    scena.hand_front(c, dx, dy, dw, dh)
    c.end()
