"""Family `zarizeni`: one device shot: a laptop on a desk, a phone in a hand or a tablet on a stand, in the
illustrated room; its screen shows the brief's lines as a real page.

`frame()` is also the device inside ads and posts, so every family draws devices the same way.
"""
import re

from kresleni import scena, ui
from kresleni.platno import WHITE
from obrazky_obrazovka import shows_device

PHONE_WORDS = re.compile(r"phone|mobil|smartphone|telefon", re.I)
LAPTOP_WORDS = re.compile(r"laptop|notebook|computer|desktop|monitor|screen|počítač", re.I)
TABLET_WORDS = re.compile(r"tablet|staff view|dashboard", re.I)


def device_for(a, landscape):
    """'phone' | 'laptop' | 'tablet' from the look, then the scene and kind, then the canvas shape."""
    look, scene = a.get("look") or "", " ".join(str(a.get(k) or "") for k in ("scene", "kind"))
    if PHONE_WORDS.search(look) or (not LAPTOP_WORDS.search(look) and PHONE_WORDS.search(scene)):
        return "phone"
    if re.search(r"notebook|monitor|pracovna", look) or LAPTOP_WORDS.search(scene):
        return "laptop"
    if TABLET_WORDS.search(scene) and landscape:
        return "tablet"
    return "laptop" if landscape else "phone"


def phone(c, x, y, w, h):
    """Light phone body; -> screen box (x, y, w, h, top pad)."""
    r = w * .14
    c.rect(x, y, w, h, "#E9ECF1", r=r, extra=' filter="url(#st)"')
    c.rect(x + w * .012, y + w * .012, w * .976, h - w * .024, "#C9CFD9", r=r * .95)
    b = w * .04
    sx, sy, sw, sh = x + b, y + b, w - 2 * b, h - 2 * b
    c.rect(sx, sy, sw, sh, WHITE, r=r - b)
    c.rect(x + w / 2 - w * .13, sy + w * .025, w * .26, w * .06, "#C9CFD9", r=w * .03)
    return sx, sy, sw, sh, w * .1


def laptop(c, x, y, w, h):
    """Light laptop: lid with a slim bezel, keyboard base below; -> screen box."""
    base = h * .07
    lid_h = h - base
    lid_w = w * .88
    lx = x + (w - lid_w) / 2
    c.rect(lx, y, lid_w, lid_h, "#D3D8E0", r=lid_w * .02, extra=' filter="url(#st)"')
    b = lid_w * .018
    c.path("M%.1f %.1fL%.1f %.1fQ%.1f %.1f %.1f %.1fL%.1f %.1fQ%.1f %.1f %.1f %.1fZ"
           % (x, y + lid_h, x + w, y + lid_h, x + w, y + h, x + w - base * 1.6, y + h,
              x + base * 1.6, y + h, x, y + h, x, y + lid_h), fill="#C5CBD5")
    c.rect(x + w / 2 - w * .07, y + lid_h, w * .14, base * .3, "#AEB5C1", r=base * .15)
    c.rect(lx + b, y + b, lid_w - 2 * b, lid_h - 2 * b, WHITE, r=b * .4)
    return lx + b, y + b, lid_w - 2 * b, lid_h - 2 * b, 0


def tablet(c, x, y, w, h):
    """Landscape tablet with an even bezel; -> screen box."""
    r = h * .06
    c.rect(x, y, w, h, "#D3D8E0", r=r, extra=' filter="url(#st)"')
    b = h * .045
    c.rect(x + b, y + b, w - 2 * b, h - 2 * b, WHITE, r=r * .5)
    return x + b, y + b, w - 2 * b, h - 2 * b, 0


def shows(a):
    return shows_device(a) or bool(re.search(r"device|phone|laptop|mobil|notebook", a.get("look") or ""))


FRAMES = {"phone": phone, "laptop": laptop, "tablet": tablet}
RATIO = {"phone": 2.05, "laptop": .64, "tablet": .7}  # height / width


def frame(c, kind, x, y, w, h, rows, words="", anchor="middle", floor=None, render=None):
    """Largest device of `kind` in the box, its screen filled with `rows`; -> (dx, dy, dw, dh).
    anchor "bottom" stands the device on the box bottom (a desk), else it is centred; screen text stays above `floor`.
    `render` draws the screen (default a web page, ui.screen) with ui.screen's arguments."""
    floor = c.h * .985 if floor is None else floor
    tries = [kind] + (["laptop"] if kind == "phone" and w > h * 1.2 else [])
    for i, kd in enumerate(tries):
        m = c.mark()
        r = RATIO[kd]
        dw = min(w, h / r)
        dh = dw * r
        dx = x + (w - dw) / 2
        dy = y + h - dh if anchor == "bottom" else y + (h - dh) / 2
        sx, sy, sw, sh, top = FRAMES[kd](c, dx, dy, dw, dh)
        (render or ui.screen)(c, sx, sy, sw, min(sh, floor - sy), rows, top_pad=top, words=words)  # a phone may run off the edge
        if len(c.bad) == m[2] or i == len(tries) - 1:
            return dx, dy, dw, dh
        c.back(m)


def shot(c, kind, x, y, w, h, rows, words="", bleed=False, floor=None, render=None):
    """The device in its scene filling the box: on the desk (laptop, tablet) or in a hand (phone). `bleed` (ads):
    the device fills the box, the phone running off its bottom edge, so its screen reads at a glance.
    `floor`: the screen's text ends above it (the ad's button band)."""
    if kind == "phone":
        scena.room(c, x, y, w, h, words, .74)
        dh = h * (1.25 if bleed else .9)
        dw = min(dh / RATIO["phone"], w * (.7 if bleed else .62))
        dh = dw * RATIO["phone"]
        dx, dy = x + (w - dw) / 2 - w * .03, y + h * (.05 if bleed else .06)
        c.clip(x, y, w, h)
        scena.hand_back(c, dx, dy, dw, dh)
        c.end()
        c.clip(x, y, w, h)
        frame(c, "phone", dx, dy, dw, dh, rows, words, floor=floor, render=render)
        c.end()
        c.clip(x, y, w, h)
        scena.hand_front(c, dx, dy, dw, dh)
        c.end()
        return
    desk = scena.room(c, x, y, w, h, words, .86 if bleed else .78)
    dw = w * (.96 if bleed else .8 if kind == "laptop" else .72)
    top = h * (.02 if bleed else .05)
    frame(c, kind, x + (w - dw) / 2, y + top, dw, desk - y - top + h * .06, rows, words, anchor="bottom", floor=floor,
          render=render)


def draw(c, b, a, over, screen):
    shot(c, device_for(a, c.w > c.h), 0, 0, c.w, c.h, over + screen, " ".join(str(a.get(k) or "") for k in ("scene", "kind"))
         + " " + str(b.get("industry") or ""))
