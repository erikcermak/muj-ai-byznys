"""The illustrated scene that stands where a photo would: a light room (wall, window, desk) with simple drawn props,
and the hand that holds a phone. Flat shapes in the style's tints only, no words, no photo.

`theme(words)` picks the 1 Lucide icon whose name the scene, kind or industry words name (a framed print on the wall);
none named -> a plain drawn landscape print. Every shape stays inside the box it is given (clipped).
"""
import re

from kresleni.platno import ICONS, WHITE, mix


def _stems(words):
    return {w[:-1] if w.endswith("s") and len(w) > 4 else w for w in re.findall(r"[a-z]+", (words or "").lower())}


def theme(words):
    """Icon name for the scene, or None: an icon whose full name, or one of its 4+ letter parts, is a scene word."""
    st = _stems(words)
    for name in sorted(ICONS):
        parts = name.split("-")
        if name.replace("-", "") in st or any(len(x) >= 4 and x in st for x in parts):
            return name
    return None


def _plant(c, cx, base, s):
    pot = c.p["tint"]
    c.path("M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (cx - s * .5, base - s * .7, cx + s * .5, base - s * .7,
                                                          cx + s * .38, base, cx - s * .38, base), fill=mix(pot, c.p["fill"], .25))
    for dx, dy, rot, col in ((-.42, -1.55, -38, c.p["leaf"]), (.4, -1.6, 36, c.p["leaf2"]), (0, -2.05, 0, c.p["leaf"]),
                             (-.2, -1.25, -70, c.p["leaf2"]), (.25, -1.2, 70, c.p["leaf"])):
        c.add('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s" transform="rotate(%d %.1f %.1f)"/>'
              % (cx + dx * s, base + dy * s, s * .2, s * .62, col, rot, cx + dx * s, base + dy * s))


def _mug(c, cx, base, s):
    body = mix(c.p["fill"], WHITE, .55)
    c.circle(cx + s * .42, base - s * .45, s * .2, "none", stroke=body, sw=s * .09)
    c.rect(cx - s * .38, base - s * .82, s * .76, s * .82, body, r=s * .12)
    c.rect(cx - s * .38, base - s * .82, s * .76, s * .14, mix(body, c.p["ink"], .08), r=s * .07)


def _notebook(c, x, base, s):
    c.path("M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (x, base, x + s * 1.5, base, x + s * 1.75, base - s * .32,
                                                          x + s * .25, base - s * .32), fill=WHITE)
    c.path("M%.1f %.1fL%.1f %.1f" % (x + s * .5, base - s * .16, x + s * 1.35, base - s * .16), stroke=c.p["fill"], sw=s * .05)


def _print(c, x, y, w, h, icon):
    """A framed print on the wall: the theme icon, or a calm drawn landscape."""
    c.rect(x, y, w, h, WHITE, r=w * .03, stroke=mix(c.p["wall"], c.p["ink"], .15), sw=max(2, w * .025))
    ix, iy, iw, ih = x + w * .1, y + h * .1, w * .8, h * .8
    c.rect(ix, iy, iw, ih, c.p["soft"], r=w * .02)
    if icon:
        s = min(iw, ih) * .66
        c.icon(icon, ix + (iw - s) / 2, iy + (ih - s) / 2, s, stroke=c.p["fill"], sw=1.6)
        return
    c.circle(ix + iw * .72, iy + ih * .3, iw * .1, mix(c.p["gold"], WHITE, .35))
    c.path("M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (ix, iy + ih, ix + iw * .3, iy + ih * .45, ix + iw * .55,
                                                                     iy + ih * .8, ix + iw * .75, iy + ih * .6, ix + iw, iy + ih),
           fill=mix(c.p["fill"], WHITE, .45))


def room(c, x, y, w, h, words="", horizon=.66, props=True):
    """Wall, window, desk and props filling the box; -> the desk top y (where a device stands)."""
    c.clip(x, y, w, h)
    c.rect(x, y, w, h, c.p["wall"])
    d = y + h * horizon
    wx, ww, wy, wh = x + w * .07, w * .24, y + h * .1, (d - y) * .62
    frame = mix(c.p["wall"], c.p["ink"], .12)
    c.rect(wx, wy, ww, wh, mix(c.p["fill"], WHITE, .82), stroke=frame, sw=max(3, w * .006))
    c.path("M%.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (wx, wy + wh * .8, wx + ww * .3, wy + wh * .6,
           wx + ww * .6, wy + wh * .75, wx + ww, wy + wh * .62, wx + ww, wy + wh, wx, wy + wh), fill=mix(c.p["leaf"], WHITE, .55))
    c.rect(wx + ww / 2 - w * .003, wy, w * .006, wh, frame)
    c.rect(wx, wy + wh * .45, ww, w * .006, frame)
    pw = min(w * .2, (d - y) * .5)
    _print(c, x + w * .7, y + h * .12, pw, pw * 1.22, theme(words))
    c.rect(x, d, w, y + h - d, c.p["desk"])
    c.rect(x, d, w, max(3, h * .014), c.p["desk2"])
    if props:
        s = min(w, h) * .09
        _plant(c, x + w * .9, d + s * .2, s)
        _mug(c, x + w * .1, d + s * .45, s * .8)
    c.end()
    return d


def photo(c, x, y, w, h, words="", r=0):
    """The illustrated scene where a hero photo would be: a rounded box with the room and its props."""
    c.clip(x, y, w, h, r)
    room(c, x, y, w, h, words, .62)
    s = min(w, h) * .12
    _notebook(c, x + w * .32, y + h * .86, s)
    c.end()


def hand_back(c, px, py, pw, ph):
    """Palm and wrist rising from the bottom edge behind a phone held in the right hand; drawn before the phone."""
    sk, sh = c.p["skin"], c.p["skin2"]
    c.path("M%.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1fL%.1f %.1fL%.1f %.1fZ"
           % (px + pw * .2, py + ph * .78, px + pw * .3, py + ph * .7, px + pw * .9, py + ph * .66, px + pw * 1.08, py + ph * .74,
              px + pw * 1.2, py + ph * .8, px + pw * 1.12, py + ph * .95, px + pw * 1.0, py + ph * 1.3,
              px + pw * .25, py + ph * 1.3, px + pw * .18, py + ph * .95), fill=sk)
    c.path("M%.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1f" % (px + pw * .45, py + ph * 1.3, px + pw * .5, py + ph * 1.05,
                                                     px + pw * .55, py + ph * .98, px + pw * .62, py + ph * .95),
           stroke=sh, sw=max(2, pw * .012))


def hand_front(c, px, py, pw, ph):
    """Fingertips over the left bezel and the thumb tip over the right bezel; drawn after the phone, never over its
    screen lines."""
    sk, sh = c.p["skin"], c.p["skin2"]
    for i in range(3):
        fy = py + ph * (.62 + i * .07)
        c.rect(px - pw * .05, fy, pw * .085, ph * .055, sk, r=ph * .027)
        c.rect(px - pw * .05, fy + ph * .042, pw * .05, ph * .01, sh, r=ph * .005)
    c.rect(px + pw * .955, py + ph * .7, pw * .09, ph * .1, sk, r=pw * .045)
