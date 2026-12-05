"""Pieces every kind drawer of kresleni.vec shares: the title, the logo rule (avatar + header name), the drawn picture
area, skeleton lines, the hero group (with a dark brand's glow) and a turned group. Drawers only; callers use
kresleni.vec.nakresli.
Logo rule (here, once): a wordmark sits in headers at a readable width, a sign (or the sign cut from a wordmark) in
round avatars; a light-ink logo always on a dark plate, a dark-ink one on a light plate. No logo: the name in the heading
weight in headers, its initial on the accent in avatars. A logo whose ink cannot be read is never placed.
"""
import base64

import znacka
from znacka import lum

from kresleni.barvy import DARK
from kresleni.platno import WHITE, esc, fit, mix, width

STIN = ' filter="url(#st)"'
SEDA, SEDA2 = "#DADDE3", "#EEF0F3"  # neutral placeholders, never a brand or report colour
CITELNE = 14  # px: a wordmark drawn lower than this is no longer readable, the name is written instead


def titul(c, x, y, w, v, size, radku=3, on=None, anchor="start", fill=None, nejmin=22):
    """The product's own title at `y`, else 2 calm bars; -> bottom y. A title that cannot fit marks a problem (the
    door then draws without it and counts the retry)."""
    if v["title"]:
        return c.text(x, y, w, v["title"], size, 700, fill, anchor, radku, 1.12, on=on, floor=nejmin)
    left = x - w / 2 if anchor == "middle" else x
    for i, k in enumerate((.86, .58)):
        ww = w * k
        c.rect(left + (w - ww) / 2 if anchor == "middle" else left, y + size * (.15 + i * .85), ww, size * .42,
               mix(on, WHITE, .55) if on else SEDA, r=size * .21)
    return y + size * 1.7


def logo(v):
    """{png, w, h, shape, ink, mark} of the drawing's logo, None without one or when its ink cannot be read."""
    src = v.get("logo") or ""
    try:
        r = znacka.rozbor(base64.b64decode(src.split(",", 1)[1])) if src.startswith("data:image/png;base64,") else None
    except (ValueError, IndexError):
        r = None
    return dict(r, png=src) if r and r["ink"] else None


def deska(c, ink):
    """The plate under a logo: dark under light ink (never below the DARK floor), white under dark ink."""
    if ink == "dark":
        return WHITE
    return c.p["canvas"] if c.p.get("tma") else tmavsi("#5A606C", .6)


def _obrazek(c, x, y, w, h, src):
    c.add('<image href="%s" x="%.1f" y="%.1f" width="%.1f" height="%.1f" preserveAspectRatio="xMidYMid meet"/>'
          % (esc(src), x, y, w, h))


def avatar(c, cx, cy, r, v, fill=None):
    """The round logo slot: the sign on its plate, else the name's initial on the accent, else a grey person."""
    lg = logo(v)
    znak = lg and (lg["mark"] and "data:image/png;base64," + base64.b64encode(lg["mark"]).decode()
                   or (lg["png"] if lg["shape"] == "mark" else None))
    if znak:
        c.circle(cx, cy, r, deska(c, lg["ink"]), stroke=SEDA if lg["ink"] == "dark" else None, sw=2)
        _obrazek(c, cx - r * .68, cy - r * .68, r * 1.36, r * 1.36, znak)
    elif v["name"]:
        f = fill or c.p["fill"]
        c.circle(cx, cy, r, f)
        c.text(cx, cy - r * .62, r * 1.6, v["name"].strip()[0].upper(), r * 1.1, 700, anchor="middle", lines=1, on=f)
    else:
        c.circle(cx, cy, r, SEDA)
        c.icon("user", cx - r * .6, cy - r * .62, r * 1.2, stroke=WHITE, sw=2.4)


def jmeno(c, x, y, w, v, size=26, fill=None):
    """The business in a header: its wordmark on a plate at a readable width, else its sign on a plate before its name in
    bold, else the name, else a grey bar; -> the right edge."""
    lg = logo(v)
    if lg and lg["shape"] == "mark" and w > size * 3:
        s = size * 1.25
        c.rect(x, y - size * .2, s, s, deska(c, lg["ink"]), r=s * .22, stroke=SEDA if lg["ink"] == "dark" else None, sw=1.5)
        _obrazek(c, x + s * .12, y - size * .2 + s * .12, s * .76, s * .76, lg["png"])
        x, w = x + s + size * .4, w - s - size * .4
        if not v["name"]:
            return x - size * .4
    if lg and lg["shape"] == "wordmark":
        h = min(size * 1.15, (w - size * .8) * lg["h"] / lg["w"])
        if h >= CITELNE:
            lw, pad = h * lg["w"] / lg["h"], size * .4
            c.rect(x, y - pad * .3, lw + 2 * pad, h + pad * 1.2, deska(c, lg["ink"]), r=(h + pad) * .3,
                   stroke=SEDA if lg["ink"] == "dark" else None, sw=1.5)
            _obrazek(c, x + pad, y + pad * .3, lw, h, lg["png"])
            return x + lw + 2 * pad
    if v["name"]:
        s, ls = fit(v["name"], w, size, 700, 1)
        c.text(x, y, w, v["name"], size, 700, fill, lines=1)
        return x + width(ls[0], s, 700)
    c.skel(x, y + size * .3, w * .55, size * .55, SEDA)
    return x + w * .55


def obrazek(c, x, y, w, h, v, r=0, ikona=.3):
    """The picture area: a calm drawn scene in the accent with the topic sign."""
    c.clip(x, y, w, h, r)
    f = c.p["fill"]
    c.rect(x, y, w, h, mix(f, WHITE, .78))
    c.circle(x + w * .86, y + h * .2, min(w, h) * .09, c.p["gold"])
    c.path("M%.1f %.1fQ%.1f %.1f %.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (x, y + h * .72, x + w * .35, y + h * .5, x + w, y + h * .78,
                                                                  x + w, y + h, x, y + h), fill=mix(f, WHITE, .5))
    c.path("M%.1f %.1fQ%.1f %.1f %.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (x, y + h * .9, x + w * .62, y + h * .66, x + w, y + h * .8,
                                                                  x + w, y + h, x, y + h), fill=mix(f, WHITE, .2))
    if ikona:
        s = min(w, h) * .44
        c.circle(x + w * ikona, y + h * .44, s * .62, WHITE)
        c.icon(v["ikona"], x + w * ikona - s * .4, y + h * .44 - s * .4, s * .8, stroke=f, sw=2)
    c.end()


def radky(c, x, y, w, n, krok, h=12, fill=None):
    for i in range(n):
        c.skel(x, y + i * krok, w * (1, .86, .94, .6)[i % 4], h, fill)


def _zare(c):
    """A dark brand's glow behind everything, once: the brand accent fading into the dark scene."""
    if not c.p.get("tma") or any('id="zare"' in s for s in c.parts):
        return
    c.parts.insert(0, '<defs><radialGradient id="zare" cx="50%%" cy="38%%" r="62%%"><stop offset="0" stop-color="%s" '
                      'stop-opacity=".55"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient></defs>'
                      '<rect width="%d" height="%d" fill="url(#zare)"/>' % (c.p["glow"], c.p["glow"], c.w, c.h))


def hero(c, otevrit=True):
    """Open (or close) the hero group: the 1 sign a viewer must see first."""
    if otevrit:
        _zare(c)
    c.add('<g id="hero">' if otevrit else "</g>")


def otoc(c, deg, cx=540, cy=540):
    c.add('<g transform="rotate(%g %.1f %.1f)">' % (deg, cx, cy))


def tmavsi(f, k):
    """f mixed toward black by k, stopped before it turns into a forbidden dark surface."""
    while k > 0 and lum(mix(f, "#000000", k)) < DARK + 0.003:
        k -= 0.02
    return mix(f, "#000000", max(k, 0))
