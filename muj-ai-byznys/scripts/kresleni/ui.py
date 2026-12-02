"""Screen lines drawn as a real light page, by role: nav bar, hero, rows, buttons, badges, bubbles, mail, lists.

Every given line is drawn exactly once and the type grows until the lines fill the screen; where a page would show
a photo, the illustrated scene (`scena.photo`) stands in. No placeholder bars, no invented words.
"""
import re

from kresleni import scena
from kresleni.platno import MIN, WHITE, last_word, width

KINDS = (("eyebrow", r"label above|eyebrow|letter-spaced|kicker"),
         ("line", r"\bline\b|paragraph|subtitle|caption|status|placeholder|body|description|text"),
         ("nav", r"\bnav|menu"), ("button", r"button|cta|call-to-action|chip|link"),
         ("row", r"\brow\b|step|benefit|list|item|bullet|feature"), ("bubble", r"bubble|chat|message|greeting|reply"),
         ("badge", r"badge|price|tag|sticker|label|strip"), ("head", r"head|title|hook|wordmark|name|subject"))
SCALES = (2.2, 1.95, 1.75, 1.58, 1.44, 1.32, 1.2, 1.1, 1.0, .9, .8, .7, .62, .55, .48, .42, .38)
TIME = re.compile(r"^(\d{1,2}[:.]\d{2})\s+(.+)$")


def kind(area):
    if area.get("speaker"):
        return "bubble"
    r = area["role"].lower()
    return next((k for k, pat in KINDS if re.search(pat, r)), "line")


def strings(area):
    t = area["text"]
    return list(t) if isinstance(t, list) else [t]


def flat(rows):
    """(kind, text) per string, brief order."""
    return [(kind(a), t) for a in rows for t in strings(a)]


def is_mail(rows):
    return any(re.search(r"subject|e-?mail", r["role"], re.I) for r in rows)


def screen(c, x, y, w, h, rows, top_pad=0, words=""):
    """Fill the screen box with `rows`: the biggest type that fits, so no screen is left half empty."""
    lay = _mail if is_mail(rows) else _list if _is_list(rows) else _page
    for k in SCALES:
        m = c.mark()
        if lay(c, x, y + top_pad, w, h - top_pad, rows, k, words) and c.clean(m):
            return
        c.back(m)
    lay(c, x, y + top_pad, w, h - top_pad, rows, SCALES[-1], words)
    c.bad.append("obrazovka se nevešla do zařízení")


def _is_list(rows):
    kinds = [kind(r) for r in rows]
    return kinds.count("row") >= 3 and "bubble" not in kinds and "button" not in kinds


def _u(w, k):
    """Base type size of a screen w wide at scale k."""
    return max(MIN, w * (.021 if w >= 640 else .045) * k)


def _nav(c, x, y, w, pad, navs, s):
    """Light top bar: the logo dot, the nav lines (or a menu icon when they do not fit); -> bottom y."""
    bh = s * 3.3
    c.circle(x + pad + s * .7, y + bh / 2, s * .7, c.p["fill"])
    widths = [width(t, s * .9) for t in navs]
    if navs and sum(widths) + s * 1.6 * len(widths) <= w - 2 * pad - s * 3:
        cx = x + w - pad
        for t, tw in reversed(list(zip(navs, widths))):
            c.text(cx, y + bh / 2 - s * .5, tw + 1, t, s * .9, 400, c.p["ink"], anchor="end", lines=1)
            cx -= tw + s * 1.6
        bot = y + bh
    else:
        for i in range(3):
            c.rect(x + w - pad - s * 1.4, y + bh / 2 - s * .45 + i * s * .42, s * 1.4, s * .14, c.p["muted"], r=s * .07)
        bot, cx = y + bh, x + pad + s * 2
        for t, tw in zip(navs, widths):
            c.text(cx, y + bh / 2 - s * .5, w - (cx - x) - pad - s * 2.4, t, s * .9, 700, c.p["ink"], lines=1)
            cx += tw + s * 1.4
    c.rect(x, bot, w, max(1.5, s * .06), c.p["line"])
    return bot


def _column(c, x, y, w, body, s, centre=False):
    """Hero text column; -> bottom y. The first headline is the display line with its last word on a block."""
    cy, first = y, True
    i = 0
    while i < len(body):
        kd, t = body[i]
        if kd == "head":
            hs = s * (3.0 if first else 1.6)
            cy = c.text(x, cy, w, t, hs, 700, c.p["ink"], lines=4, lh=1.1, block=last_word(t) if first else None) + hs * .4
            first = False
        elif kd == "eyebrow":
            cy = c.text(x, cy, w, t, s * .85, 700, c.p["accent_text"], lines=2) + s * .5
        elif kd == "line":
            cy = c.text(x, cy, w, t, s, 400, c.p["muted"], lines=4, lh=1.35) + s * .8
        elif kd == "row":
            c.tick(x + s * .55, cy + s * .6, s * .55)
            cy = c.text(x + s * 1.6, cy, w - s * 1.6, t, s, 400, c.p["ink"], lines=3) + s * .55
        elif kd == "bubble":
            cy = _bubble(c, x, cy, w * .9, t, s, False) + s * .6
        elif kd in ("button", "badge"):
            rx, rh = x, 0
            while i < len(body) and body[i][0] in ("button", "badge"):
                kd2, t2 = body[i]
                est = width(t2, s, 700) + s * 2.2
                if rx > x and rx + est > x + w:
                    rx, cy = x, cy + rh + s * .6
                bw, bh = c.pill(rx, cy, t2, s, fill=c.p["fill"] if kd2 == "button" else "#0f766e", maxw=w)
                rx, rh = rx + bw + s * .7, max(rh, bh)
                i += 1
            cy += rh + s * .9
            continue
        i += 1
    return cy


def _bubble(c, x, y, w, t, s, me):
    inner = w - s * 2
    bh, _ = c.block(inner, t, s, lines=6, lh=1.3)
    lw = min(inner, max(width(l, s) for l in c_lines(c, t, inner, s))) + s * 2
    bx = x + w - lw if me else x
    c.rect(bx, y, lw, bh + s * 1.1, c.p["fill"] if me else c.p["frame"], r=s * .9)
    c.text(bx + s, y + s * .55, inner, t, s, 400, on=c.p["fill"] if me else None, lines=6, lh=1.3)
    return y + bh + s * 1.1


def c_lines(c, t, w, s):
    from kresleni.platno import fit
    return fit(t, w, s, 400, 6)[1]


def _widget(c, x, y, w, h, bubbles, s):
    """A chat widget card in the page's corner, its bubbles real lines."""
    c.rect(x, y, w, h, WHITE, r=s * 1.2, extra=' filter="url(#st)"')
    hh = s * 3
    c.rect(x, y, w, hh, c.p["fill"], r=s * 1.2)
    c.rect(x, y + hh - s * 1.2, w, s * 1.2, c.p["fill"])
    c.icon("message-circle", x + s, y + hh / 2 - s * .8, s * 1.6, stroke=WHITE, sw=2.2)
    cy = y + hh + s
    for me, t in bubbles:
        cy = _bubble(c, x + s, cy, w - 2 * s, t, s, me) + s * .6
    return cy <= y + h


def _page(c, x, y, w, h, rows, k, words):
    s = _u(w, k)
    wide = w >= 640
    pad = w * (.06 if wide else .07)
    items = flat(rows)
    navs = [t for kd, t in items if kd == "nav"]
    body = [(kd, t) for kd, t in items if kd != "nav"]
    bubbles = [(r.get("speaker") == "customer", t) for r in rows if kind(r) == "bubble" for t in strings(r)]
    body = [it for it in body if it[0] != "bubble"] if wide else body
    top = _nav(c, x, y, w, pad, navs, s * (.9 if wide else 1))
    if wide:
        col = (w - 2 * pad) * .48
        m = c.mark()
        hgt = _column(c, x, 0, col, body, s) - 0
        c.back(m)
        room = y + h - top
        if hgt > room * .78:
            return False
        _column(c, x + pad, top + (room - hgt) / 2, col, body, s)
        px, pw = x + pad + col + w * .04, w - 2 * pad - col - w * .04
        if bubbles:
            c.rect(px, top + pad * .5, pw, room - pad, c.p["soft"], r=s)
            return _widget(c, px + pw * .12, top + pad, pw * .76, room - 2 * pad, bubbles, s * .8)
        scena.photo(c, px, top + pad * .5, pw, room - pad, words, r=s)
        return True
    m = c.mark()
    hgt = _column(c, x, 0, w - 2 * pad, body, s) - 0
    c.back(m)
    room = y + h - top - pad
    ph = room - hgt - pad * .6
    if ph < -0.5:
        return False
    if ph >= h * .2:
        scena.photo(c, x + pad, top + pad * .6, w - 2 * pad, ph - pad * .4, words, r=s)
        cy = top + pad * .6 + ph
    else:
        cy = top + pad + max(0, ph) / 2
    _column(c, x + pad, cy, w - 2 * pad, body, s)
    return ph >= h * .2 or k <= SCALES[-1]


def _mail(c, x, y, w, h, rows, k, words):
    """An opened e-mail: sender avatar, big subject, the body lines in a detail card, the button."""
    s = _u(w, k)
    pad = w * .07
    items = flat(rows)
    subj = [t for kd, t in items if kd == "head"][:1]
    rest = [(kd, t) for kd, t in items if t not in subj]
    cy = y + pad * .6
    c.rect(x, y, w, s * 3.2, c.p["soft"])
    c.icon("mail", x + pad, y + s * .8, s * 1.6, stroke=c.p["fill"], sw=2)
    c.circle(x + w - pad - s * .9, y + s * 1.6, s * .9, c.p["fill"])
    c.icon(scena.theme(words) or "user", x + w - pad - s * 1.5, y + s, s * 1.2, stroke=WHITE, sw=2)
    cy = y + s * 3.2 + pad * .6
    for t in subj:
        cy = c.text(x + pad, cy, w - 2 * pad, t, s * 2.2, 700, lines=3, lh=1.1, block=last_word(t)) + s * .9
    lines = [(kd, t) for kd, t in rest if kd not in ("button", "badge")]
    if lines:
        ch, cs = 0, []
        for kd, t in lines:
            hh, _ = c.block(w - 2 * pad - s * 4, t, s, lines=3, lh=1.3)
            cs.append(hh)
            ch += hh + s * 1.1
        c.rect(x + pad, cy, w - 2 * pad, ch + s * .9, c.p["soft"], r=s)
        ly = cy + s
        for (kd, t), hh, ic in zip(lines, cs, ("calendar-check", "circle-check", "clock", "map-pin")):
            c.icon(ic, x + pad + s * .9, ly - s * .05, s * 1.3, stroke=c.p["fill"], sw=2)
            c.text(x + pad + s * 3, ly, w - 2 * pad - s * 4, t, s, 400 if kd != "head" else 700, lines=3, lh=1.3)
            ly += hh + s * 1.1
        cy += ch + s * 2
    for kd, t in rest:
        if kd in ("button", "badge"):
            bw, bh = c.pill(x + pad, cy, t, s * 1.1, maxw=w - 2 * pad)
            cy += bh + s * .8
    return cy <= y + h - pad * .5 and (cy >= y + h * .72 or k <= SCALES[-1])


def _list(c, x, y, w, h, rows, k, words):
    """A staff list: title, then 1 card per row; a leading time becomes a time chip."""
    s = _u(w, k)
    pad = w * (.05 if w >= 640 else .07)
    items = flat(rows)
    cy = y + pad * .7
    c.icon("calendar-check", x + pad, cy, s * 2, stroke=c.p["fill"], sw=2)
    for kd, t in items:
        if kd == "head":
            cy = c.text(x + pad + s * 2.8, cy - s * .1, w - 2 * pad - s * 2.8, t, s * 1.9, 700, lines=2, lh=1.1) + s * .9
    gap = s * .7
    for kd, t in items:
        if kd == "head":
            continue
        m = TIME.match(t)
        rh = s * 3.4
        c.rect(x + pad, cy, w - 2 * pad, rh, WHITE, r=s * .8, stroke=c.p["line"], sw=max(1.5, s * .06))
        tx = x + pad + s * .9
        if m:
            tw = width(m.group(1), s * 1.1, 700) + s * 1.4
            c.rect(tx, cy + rh / 2 - s * .95, tw, s * 1.9, c.p["tint"], r=s * .5)
            c.text(tx + s * .7, cy + rh / 2 - s * .62, tw, m.group(1), s * 1.1, 700, c.p["accent_text"], lines=1)
            c.text(tx + tw + s * .8, cy + rh / 2 - s * .62, w - 2 * pad - tw - s * 4.9, m.group(2), s * 1.1, 400, lines=1)
        else:
            c.tick(tx + s * .6, cy + rh / 2, s * .6)
            c.text(tx + s * 1.7, cy + rh / 2 - s * .62, w - 2 * pad - s * 4.5, t, s * 1.1, 400, lines=1)
        c.icon("message-circle", x + w - pad - s * 2.2, cy + rh / 2 - s * .7, s * 1.4, stroke=c.p["fill"], sw=2)
        cy += rh + gap
    return cy <= y + h - pad * .5 and (cy >= y + h * .7 or k <= SCALES[-1])
