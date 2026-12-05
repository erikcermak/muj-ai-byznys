"""The way's record in a drawing: the texts Claude wrote and obrazky_moznosti_texty passed, in the drawer's named slots.

Each drawer module exports MISTA = {kind: ((slot id, kde stems regex[, 1 = takes the rest]), ...)}; kresleni.vec merges
them. rozdel(mista, texty) -> {id: text}: a text whose `role` (the record's „kde“) names a slot's stems goes to the first
free one, the rest fill the free slots marked 1 in order, extra texts are left out (never cut). v["zaznam"] = the way has a passing record:
then no grey placeholder bar is drawn, an empty slot is a real shape (tvar) or nothing. Without one the old look stays.
"""
import re

from obrazky_druh import plosne

from kresleni.platno import WHITE, fit, mix, width
from kresleni.vec import kus


def rozdel(mista, texty):
    """{slot id: text} of 1 drawing from the record's [{role, text}]."""
    out, rest = {}, []
    for t in texty or []:
        kde = plosne(t.get("role") or "").lower()
        hit = next((m[0] for m in mista if m[0] not in out and re.search(m[1], kde)), None)
        if hit:
            out[hit] = t["text"]
        else:
            rest.append(t["text"])
    for m in mista:
        if rest and m[0] not in out and m[2:]:
            out[m[0]] = rest.pop(0)
    return out


def text(v, slot):
    return (v.get("sloty") or {}).get(slot)


def vejde(t, w, size, weight=400, lines=1, floor=15):
    s, ls = fit(t, w, size, weight, lines, floor)
    return len(ls) <= lines and all(width(l, s, weight) <= w + .5 for l in ls)


def pis(c, x, y, w, t, size, weight=400, fill=None, anchor="start", lines=1, on=None, floor=15):
    """A record text only when it fits its box, else nothing (never cut); -> the bottom y."""
    if not t or not vejde(t, w, size, weight, lines, floor):
        return y
    return c.text(x, y, w, t, size, weight, fill, anchor, lines, on=on, floor=floor)


def ma(v):
    return bool(v.get("zaznam"))


def tvar(c, druh, x, y, w, h, fill=None):
    """A real shape where a slot has no text: foto (a photo tile), graf (rising bars), prepinac (a toggle that is on),
    fajfka (a tick), hvezdy (5 stars); anything else draws nothing."""
    f = fill or c.p["fill"]
    if druh == "foto":
        kus.obrazek(c, x, y, w, h, {"ikona": None}, min(w, h) * .12, ikona=False)
    elif druh == "graf":
        n = 5
        bw = w / (n * 1.6)
        for i in range(n):
            bh = h * (.35 + .13 * i)
            c.rect(x + i * bw * 1.6, y + h - bh, bw, bh, mix(f, WHITE, .5 - .1 * i), r=min(4, bw / 4))
    elif druh == "prepinac":
        s = min(h, w / 2)
        c.rect(x, y + (h - s) / 2, s * 1.9, s, f, r=s / 2)
        c.circle(x + s * 1.9 - s / 2, y + h / 2, s * .38, WHITE)
    elif druh == "fajfka":
        s = min(w, h) / 2
        c.tick(x + s, y + h / 2, s, f)
    elif druh == "hvezdy":
        s = min(h, w / 5.5)
        for i in range(5):
            c.star(x + s / 2 + i * s * 1.1, y + h / 2, s / 2)


def radek(c, x, y, w, v, slot, size, h=12, weight=400, fill=None, lines=1, on=None, misto=None, sedy=None, anchor="start"):
    """1 slot as text; empty: a grey bar (`sedy` = its fill) without a record, else the shape `misto` or nothing.
    -> the bottom y."""
    t = text(v, slot)
    if t and vejde(t, w, size, weight, lines, min(size, 16)):
        return c.text(x, y, w, t, size, weight, fill, anchor, lines, on=on, floor=min(size, 16))
    if ma(v):
        if misto:
            tvar(c, misto, x if anchor == "start" else x - w / 2, y, w, max(h, size))
        return y + max(h, size)
    left = x - w / 2 if anchor == "middle" else x
    c.skel(left, y + (size - h) / 2, w, h, sedy)
    return y + size


def radky(c, x, y, w, n, krok, h=12, fill=None, v=None, sloty=(), size=None, ink=None, on=None, misto=None):
    """kus.radky without a record; with one each slot of `sloty` is 1 text line (`krok` apart), an empty one a shape."""
    if not (v and ma(v)):
        return kus.radky(c, x, y, w, n, krok, h, fill)
    for i, s in enumerate(sloty):
        if text(v, s):
            pis(c, x, y + i * krok, w, text(v, s), size or krok * .7, fill=ink, on=on, floor=12)
        elif misto and i == 0:
            tvar(c, misto, x, y, w * .4, krok * .8)


def titul(c, x, y, w, v, size, radku=3, on=None, anchor="start", fill=None, nejmin=22, slot="nadpis", misto=None):
    """kus.titul, but with a record the slot's text stands in for a missing title and no grey bars are drawn."""
    if v["title"] or not ma(v):
        return kus.titul(c, x, y, w, v, size, radku, on, anchor, fill, nejmin)
    t = text(v, slot)
    if t and vejde(t, w, size, 700, radku, min(nejmin, 16)):
        return c.text(x, y, w, t, size, 700, fill, anchor, radku, 1.12, on=on, floor=min(nejmin, 16))
    if misto:
        tvar(c, misto, x - w / 2 if anchor == "middle" else x, y, w * .5, size)
    return y + size * 1.2


def jmeno(c, x, y, w, v, size=26, fill=None):
    """kus.jmeno, without its grey bar once the way has a record; -> the right edge."""
    lg = kus.logo(v)
    if v["name"] and lg and lg["shape"] == "mark" and vejde(v["name"], w, size, 700):  # the avatar beside it shows the sign
        c.text(x, y, w, v["name"], size, 700, fill, lines=1)
        return x + width(v["name"], size, 700)
    if v["name"] or lg or not ma(v):
        return kus.jmeno(c, x, y, w, v, size, fill)
    return x
