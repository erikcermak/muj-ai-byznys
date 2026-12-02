"""Family `balicek`: the offer as a value stack, rows straight from `package_areas` in their order.

`balicek-karta`: the name as the display headline (last word on an accent block), 1 white row per part and bonus
with a check circle (value right when the offer has values), the total crossed out, the huge price, the small price
lines, the multiplier band, the guarantee pill and the note (delivery date, limit) under it.
`balicek-foto`: the product shot (the offer's product screen in its device, else the illustrated scene) on top,
the same stack, compact, below it.
"""
from obrazky_nabidka import SCENES
from obrazky_obrazovka import previews, split_areas

from kresleni import scena, zarizeni
from kresleni.platno import WHITE, last_word, mix, width
from kresleni.ui import strings

ROLE = {v: k for k, v in SCENES["package"].items() if isinstance(v, str)}


def _check(c, cx, cy, r):
    c.circle(cx, cy, r, WHITE, stroke=c.p["fill"], sw=max(2, r * .2))
    c.path("M%.1f %.1fL%.1f %.1fL%.1f %.1f" % (cx - r * .42, cy, cx - r * .1, cy + r * .34, cx + r * .45, cy - r * .32),
           stroke=c.p["fill"], sw=max(2, r * .24))


def _stack(c, x, y, w, areas, k, compact):
    """Draw the stack from top y; -> bottom y."""
    s = lambda f: max(13, c.w * f * k)
    cy = y
    rows = [a for a in areas if ROLE.get(a["role"]) in ("item", "bonus", "total")]
    for a in areas:
        role, t = ROLE.get(a["role"], "item"), a["text"]
        if role == "title":
            size = s(.075 if not compact else .06)
            cy = c.text(x, cy, w, t, size, 700, lines=3, lh=1.06, block=last_word(t)) + size * .45
        elif role in ("item", "bonus", "total"):
            label, value = (t + [""])[:2] if isinstance(t, list) else (t, "")
            size = s(.031)
            vw = width(value, size, 700) + 1 if value else 0
            rh_text, _ = c.block(w - size * 4.2 - vw, label, size, 700 if role != "total" else 400, lines=2, lh=1.2)
            rh = rh_text + size * (1.25 if compact else 1.6)
            if role == "total":
                cy += size * .3
                c.text(x + size * .6, cy, w - vw - size * 2, label, size, 400, c.p["muted"], lines=1)
                c.text(x + w - size * .6, cy, vw, value, size, 700, c.p["muted"], anchor="end", lines=1)
                c.rect(x + w - size * .6 - vw - 3, cy + size * .5, vw + 6, max(2, size * .09), c.p["muted"])
                cy += size * 1.7
                continue
            if not compact:
                c.rect(x, cy, w, rh, WHITE, r=rh / 2 if rh < size * 3.4 else size * .9)
            r = size * .62
            _check(c, x + (size * 1.25 if not compact else r), cy + rh / 2, r)
            lx = x + (size * 2.6 if not compact else r * 2 + size * .6)
            c.text(lx, cy + (rh - rh_text) / 2, w - (lx - x) - vw - size * 1.4, label, size, 700, lines=2, lh=1.2)
            if value:
                c.text(x + w - size * (1.1 if not compact else 0), cy + rh / 2 - size * .6, vw, value, size, 700,
                       c.p["accent_text"], anchor="end", lines=1)
            cy += rh + size * (.45 if not compact else .1)
            if compact and a is not rows[-1]:
                c.rect(x, cy - size * .05, w, max(1.5, size * .05), c.p["line"])
        elif role == "price":
            size = s(.13 if not compact else .1)
            cy += size * .12
            cy = c.text(x + w / 2, cy, w, t, size, 700, anchor="middle", lines=2, lh=1.0) + size * .12
        elif role in ("price_monthly", "first_year"):
            size = s(.032)
            cy = c.text(x + w / 2, cy, w, t, size, 400, c.p["muted"], anchor="middle", lines=2) + size * .35
        elif role == "multiplier":
            size = s(.033)
            cy += size * .3
            h, _ = c.block(w - size * 2.4, t, size, 700, lines=2)
            c.rect(x + w * .08, cy, w * .84, h + size * 1.1, c.p["tint"], r=size * .6)
            c.text(x + w / 2, cy + size * .55, w * .84 - size * 2, t, size, 700, c.p["accent_text"], anchor="middle", lines=2)
            cy += h + size * 1.6
        elif role == "guarantee":
            size = s(.031)
            cy += size * .5
            h, s2 = c.block(w - size * 3, t, size, 700, lines=3, lh=1.25)
            ph = h + size * 1.4
            c.rect(x, cy, w, ph, c.p["fill"], r=min(ph / 2, size * 1.8))
            c.text(x + w / 2, cy + size * .7, w - size * 3, t, size, 700, anchor="middle", on=c.p["fill"], lines=3, lh=1.25)
            cy += ph + size * .7
        else:
            size = s(.026)
            cy = c.text(x + w / 2, cy, w, t, size, 400, c.p["muted"], anchor="middle", lines=2, lh=1.3) + size * .5
    return cy


def _fit(c, x, y, w, areas, room, compact):
    for k in (1.15, 1.06, 1.0, .93, .86, .79, .72, .66, .6, .54, .48):
        m = c.mark()
        bot = _stack(c, x, y, w, areas, k, compact)
        c.back(m)
        if bot - y <= room:
            return k, bot - y
    return k, bot - y


def draw(c, b, a, over, screen):
    pad = c.w * .07
    x, w = pad, c.w - 2 * pad
    if a.get("look") != "balicek-foto":
        k, h = _fit(c, x, pad, w, over, c.h - 2 * pad, False)
        _stack(c, x, (c.h - h) / 2, w, over, k, False)
        return
    top = c.h * .4
    src = next(iter(previews(b)), None)
    words = str(b.get("industry") or "") + " " + " ".join(str((src or {}).get(f) or "") for f in ("scene", "kind"))
    own = {" ".join(t.split()) for ar in over for t in strings(ar)}
    rows = [r for r in sum(split_areas(b, src), []) if not {" ".join(t.split()) for t in strings(r)} <= own] if src else []
    if rows:
        # the band is a preview: the sample's own picture shows every row (the stack below the parts), so keep what fits
        for n in range(len(rows), 0, -1):
            m = c.mark()
            zarizeni.shot(c, zarizeni.device_for(src, True), 0, 0, c.w, top, rows[:n], words)
            if c.clean(m) or n == 1:
                break
            c.back(m)
        if not c.clean(m):
            c.bad.append("obrazovka je z ukázky %02d-%s.svg: zkrať její 1. řádek" % (b["assets"].index(src) + 1, src["slug"]))
    else:
        scena.photo(c, 0, 0, c.w, top, words)
    c.rect(0, top, c.w, c.h - top, c.p["canvas"])
    c.rect(0, top, c.w, max(3, c.h * .006), mix(c.p["canvas"], c.p["ink"], .08))
    k, h = _fit(c, x, top + pad * .6, w, over, c.h - top - pad * 1.1, True)
    _stack(c, x, top + pad * .6 + (c.h - top - pad * 1.1 - h) / 2, w, over, k, True)
