"""Family `dokument`: a guide or report lying on the desk: the cover (coloured, white title) and an open page with
the other lines, the type grown until the page is full.

`kniha-obalka` puts every line on the cover; the other book looks split title lines (cover) from the rest (page).
"""
from kresleni import scena, ui
from kresleni.platno import MIN, WHITE

SCALES = (1.9, 1.7, 1.52, 1.38, 1.25, 1.14, 1.04, .95, .86, .78, .7, .62, .55, .48, .42)


def _cover(c, x, y, w, h, items, k, icon):
    c.rect(x + w * .03, y + h * .02, w, h, "#C9CFD9", r=w * .03)
    c.rect(x, y, w, h, c.p["fill"], r=w * .03, extra=' filter="url(#st)"')
    c.rect(x, y, w * .06, h, "#0f766e", r=w * .03)
    p = w * .13
    cy = y + h * .12
    first = True
    for kd, t in items:
        if kd == "head":
            size = max(MIN, w * (.1 if first else .06) * k)
            cy = c.text(x + p, cy, w - 1.6 * p, t, size, 700, on=c.p["fill"], lines=5, lh=1.08) + size * .5
            first = False
        else:
            size = max(MIN, w * .045 * k)
            cy = c.text(x + p, cy, w - 1.6 * p, t, size, 400, on=c.p["fill"], lines=4, lh=1.3) + size * .6
    s = w * .26
    if cy <= y + h - p - s:
        c.icon(icon, x + w - p - s * .9, y + h - p - s, s, stroke=WHITE, sw=1.6)
    return cy <= y + h - p * 1.2


def _page(c, x, y, w, h, items, k):
    c.rect(x + w * .03, y + h * .02, w, h, "#D9DEE6", r=w * .02)
    c.rect(x, y, w, h, WHITE, r=w * .02, extra=' filter="url(#st)"')
    p = w * .1
    cy = y + p
    for kd, t in items:
        if kd == "head":
            size = max(MIN, w * .07 * k)
            c.rect(x + p, cy + size * .1, w * .014, size * .9, c.p["fill"])
            cy = c.text(x + p + w * .035, cy, w - 2 * p - w * .035, t, size, 700, lines=3, lh=1.1) + size * .55
        elif kd == "row":
            size = max(MIN, w * .045 * k)
            c.tick(x + p + size * .55, cy + size * .6, size * .55)
            cy = c.text(x + p + size * 1.6, cy, w - 2 * p - size * 1.6, t, size, 400, lines=3, lh=1.3) + size * .6
        elif kd in ("button", "badge"):
            size = max(MIN, w * .045 * k)
            _, bh = c.pill(x + p, cy, t, size, maxw=w - 2 * p)
            cy += bh + size * .7
        else:
            size = max(MIN, w * .045 * k)
            cy = c.text(x + p, cy, w - 2 * p, t, size, 400, c.p["muted"], lines=5, lh=1.38) + size * .7
    return cy <= y + h - p * .6


def box(c, x, y, w, h, rows, words="", floor=None):
    """Every line on 1 cover standing in the box (an ad's visual); its text stays above `floor`."""
    h = min(h, (floor if floor is not None else y + h) - y)
    pad = min(w, h) * .08
    ch = h - 2 * pad
    cw = min(ch * .72, w - 2 * pad)
    for k in SCALES:
        m = c.mark()
        if _cover(c, x + (w - cw) / 2, y + pad, cw, ch, ui.flat(rows), k, scena.theme(words) or "book-open") and c.clean(m):
            return
        if k != SCALES[-1]:
            c.back(m)
    c.bad.append("texty se nevešly na obálku")


def draw(c, b, a, over, screen):
    rows = over + screen
    items = ui.flat(rows)
    if (a.get("look") or "") == "kniha-obalka":
        heads, rest = items, []
    else:
        cover = [r for r in rows if "cover" in r["role"].lower()] or [r for r in rows if ui.kind(r) == "head"][:1]
        heads = ui.flat(cover)
        rest = ui.flat([r for r in rows if r not in cover])
    if not heads and rest:
        heads, rest = rest[:1], rest[1:]
    words = " ".join(str(a.get(k) or "") for k in ("scene", "kind")) + " " + str(b.get("industry") or "")
    icon = scena.theme(words) or "book-open"
    c.rect(0, 0, c.w, c.h, c.p["desk"])
    pad = min(c.w, c.h) * .08
    landscape = c.w >= c.h
    for k in SCALES:
        m = c.mark()
        if not rest:
            h = c.h - 2 * pad
            w = min(h * .72, c.w - 2 * pad)
            ok = _cover(c, (c.w - w) / 2, pad, w, h, heads, k, icon)
        elif landscape:
            h = c.h - 2 * pad
            w = min(h * .74, (c.w - 2 * pad) * .47)
            gap = (c.w - 2 * pad - 2 * w) / 2
            ok = _cover(c, pad + gap * .6, pad, w, h, heads, k, icon)
            ok = _page(c, pad + gap * 1.4 + w, pad, w, h, rest, k) and ok
        else:
            w = (c.w - 2 * pad) * .62
            h = min(w / .72, (c.h - 2 * pad) * .62)
            ok = _cover(c, pad, pad, w, h, heads, k, icon)
            pw, ph = (c.w - 2 * pad) * .66, (c.h - 2 * pad) * .58
            ok = _page(c, c.w - pad - pw, c.h - pad - ph, pw, ph, rest, k) and ok
        if ok and c.clean(m):
            return
        if k != SCALES[-1]:
            c.back(m)
    c.bad.append("texty se nevešly na obálku a stránku")
