"""Family `video`: a video as the viewer meets it. `video-nahled` = the thumbnail alone (a still of the topic, the
title on a light panel, a play button, a progress bar); `video-prehravac` = a player page on a laptop or phone;
`video-kanal` = a channel page on a phone with a column of thumbnails.

`box()` is also the visual of an ad that shows a video, so a video offer never turns into a web page.
"""
from kresleni import scena, ui, zarizeni
from kresleni.platno import MIN, WHITE, last_word

SCALES = (1.9, 1.7, 1.52, 1.38, 1.25, 1.14, 1.04, .95, .86, .78, .7, .62, .55, .48, .42)


def _split(rows):
    """(title, the other (kind, text) items): the title is the first heading, else the first line."""
    items = ui.flat(rows)
    head = next((it for it in items if it[0] == "head"), items[0] if items else None)
    return (head[1] if head else None), [it for it in items if it is not head]


def _play(c, cx, cy, r):
    c.circle(cx, cy, r, c.p["fill"])
    c.path("M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (cx - r * .3, cy - r * .42, cx + r * .48, cy, cx - r * .3, cy + r * .42), fill=WHITE)


def _bar(c, x, y, w, h):
    c.rect(x, y, w, h, c.p["line"], r=h / 2)
    c.rect(x, y, w * .36, h, c.p["fill"], r=h / 2)
    c.circle(x + w * .36, y + h / 2, h * 1.3, c.p["fill"])


def _lines(c, x, y, w, items, s):
    """The items under a video: the first line bold like a video title, buttons and badges as pills; -> bottom y."""
    first = True
    for kd, t in items:
        if kd in ("button", "badge"):
            _, bh = c.pill(x, y, t, s, maxw=w)
            y += bh + s * .6
        elif kd == "row":
            c.tick(x + s * .55, y + s * .6, s * .55)
            y = c.text(x + s * 1.6, y, w - s * 1.6, t, s, 700, lines=3, lh=1.25) + s * .5
        else:
            y = c.text(x, y, w, t, s * (1.15 if first else 1), 700 if first else 400, None if first else c.p["muted"],
                       lines=3, lh=1.25) + s * .55
            first = False
    return y


def _thumb(c, x, y, w, h, title, rest, words, k, floor):
    """One thumbnail filling the box; -> True when its text fits above `floor`."""
    scena.photo(c, x, y, w, h, words)
    bar = max(4, h * .018)
    bottom = min(y + h, floor) - bar * 4
    pw, p = w * .6, min(w, h) * .07
    c.rect(x, y, pw, h, c.p["canvas"], op=.94)
    size = max(MIN, min(w, h * 1.8) * .085 * k)
    cy = y + p
    if title:
        cy = c.text(x + p, cy, pw - 1.6 * p, title, size, 700, lines=4, lh=1.06, block=last_word(title)) + size * .35
    cy = _lines(c, x + p, cy, pw - 1.6 * p, rest, max(MIN, size * .42))
    _play(c, x + pw + (w - pw) / 2, y + h / 2, min(w - pw, h) * .2)
    _bar(c, x + p * .6, min(y + h, floor) - bar * 2.2, w - p * 1.2, bar)
    return cy <= bottom


def _player(c, x, y, w, h, rows, k, words):
    title, rest = _split(rows)
    th = min(w * 9 / 16, h * .56)
    ok = _thumb(c, x, y, w, th, title, [], words, k * 1.15, y + th)
    s = max(MIN, w * (.024 if w >= 640 else .05) * k)
    p = w * .05
    cy = _lines(c, x + p, y + th + p, w - 2 * p, rest, s)
    c.circle(x + p + s, cy + s, s, c.p["fill"])
    c.rect(x + p + s * 2.6, cy + s * .55, w * .3, s * .9, c.p["frame"], r=s * .45)
    return ok and cy + s * 2.4 <= y + h


def _channel(c, x, y, w, h, rows, k, words):
    title, rest = _split(rows)
    s = max(MIN, w * (.024 if w >= 640 else .05) * k)
    p = w * .05
    bh = w * .26
    c.rect(x, y, w, bh, c.p["tint"])
    c.rect(x, y + bh * .62, w, bh * .38, c.p["soft"])
    r = w * .1
    c.circle(x + p + r, y + bh, r, c.p["fill"], stroke=WHITE, sw=max(3, w * .012))
    cy = y + bh + r * 1.15
    if title:
        cy = c.text(x + p, cy, w - 2 * p, title, s * 1.35, 700, lines=2, lh=1.1) + s * .5
    pills = [it for it in rest if it[0] in ("button", "badge")]
    for _, t in pills:
        _, ph = c.pill(x + p, cy, t, s, maxw=w - 2 * p)
        cy += ph + s * .7
    c.rect(x, cy, w, max(1.5, w * .004), c.p["line"])
    cy += s * .9
    tw = w * .44
    for kd, t in (it for it in rest if it not in pills):
        th = tw * 9 / 16
        c.clip(x + p, cy, tw, th, r=s * .4)
        scena.photo(c, x + p, cy, tw, th, words)
        c.end()
        _play(c, x + p + tw / 2, cy + th / 2, th * .2)
        bottom = c.text(x + p * 1.6 + tw, cy, w - tw - p * 2.6, t, s * .8, 700, lines=3, lh=1.2)
        cy = max(cy + th, bottom) + s * .8
    return cy <= y + h


def _fit(c, lay, x, y, w, h, rows, words):
    for k in SCALES:
        m = c.mark()
        if lay(c, x, y, w, h, rows, k, words) and c.clean(m):
            return
        if k != SCALES[-1]:
            c.back(m)
    c.bad.append("video se nevešlo na obrazovku")


def player(c, x, y, w, h, rows, top_pad=0, words=""):
    """A video player page on a device screen (zarizeni.frame's `render`)."""
    _fit(c, _player, x, y + top_pad, w, h - top_pad, rows, words)


def channel(c, x, y, w, h, rows, top_pad=0, words=""):
    """A video channel page on a device screen (zarizeni.frame's `render`)."""
    _fit(c, _channel, x, y + top_pad, w, h - top_pad, rows, words)


def thumb(c, x, y, w, h, rows, words="", floor=None):
    """The thumbnail alone in the box; its text stays above `floor` (an ad's button band)."""
    title, rest = _split(rows)
    floor = y + h if floor is None else floor
    for k in SCALES:
        m = c.mark()
        if _thumb(c, x, y, w, h, title, rest, words, k, floor) and c.clean(m):
            return
        if k != SCALES[-1]:
            c.back(m)
    c.bad.append("nadpis videa se nevešel do náhledu")


def box(c, look, x, y, w, h, rows, words="", device=None, floor=None):
    """The video of `look` as an ad's visual: on the device the ad's scene names, else the thumbnail alone."""
    if device:
        zarizeni.shot(c, device, x, y, w, h, rows, words, bleed=True, floor=floor,
                      render=channel if look == "video-kanal" else player)
        return
    floor = y + h if floor is None else floor
    tw = min(w * .9, (floor - y) * .9 * 16 / 9)
    th, r = tw * 9 / 16, tw * .03
    tx, ty = x + (w - tw) / 2, y + (floor - y - th) / 2
    c.rect(tx + r * .4, ty + r * .6, tw, th, c.p["frame"], r=r)
    c.clip(tx, ty, tw, th, r=r)
    thumb(c, tx, ty, tw, th, rows, words)
    c.end()
    c.rect(tx, ty, tw, th, "none", r=r, stroke=c.p["frame"], sw=max(2, tw * .004))


def draw(c, b, a, over, screen):
    rows = over + screen
    words = " ".join(str(a.get(k) or "") for k in ("scene", "kind")) + " " + str(b.get("industry") or "")
    look = a.get("look")
    if look == "video-nahled":
        thumb(c, 0, 0, c.w, c.h, rows, words)
    elif look == "video-kanal":
        zarizeni.shot(c, "phone", 0, 0, c.w, c.h, rows, words, render=channel)
    else:
        zarizeni.shot(c, zarizeni.device_for(a, c.w > c.h), 0, 0, c.w, c.h, rows, words, render=player)
