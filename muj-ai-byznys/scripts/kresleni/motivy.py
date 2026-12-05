"""The drawn motif of a Rychlý ad (obrazky_motivy.py picks it): big flat objects, no small text.

draw(c, x, y, w, h, m, floor): an object below `floor` (the buttons) fails the check. cast `vec` = the delivered thing,
`svet` = the buyer's world, `vysledek` = the result there; a dark brand (`tma`) gets its own dark scene.
"""
from kresleni.platno import ICONS, WHITE, mix


def _stin(c, x, y, w, h, r=14, fill=WHITE):
    if y + h > c.motiv_floor:
        c.bad.append("předmět na obrázku sahá za tlačítko")
    c.rect(x, y, w, h, fill, r=r, extra=' filter="url(#st)"')


def _radky(c, x, y, w, n, step, tick=False):
    for i in range(n):
        yy, ww = y + i * step, w * (1, .78, .9, .66)[i % 4]
        if tick:
            c.tick(x + step * .25, yy + step * .2, step * .26)
            c.skel(x + step * .75, yy + step * .08, ww - step * .75, step * .22)
        else:
            c.skel(x, yy, ww, step * .24)


def _list(c, cx, cy, w, h, deg, icon, hlava=None):
    c.add('<g transform="rotate(%g %.1f %.1f)">' % (deg, cx, cy))
    x, y = _papir(c, cx, cy, w, h, 14)[:2]
    c.rect(x + w * .1, y + h * .08, w * .8, h * .46, hlava or c.p["tint"], r=12)
    s = min(w * .5, h * .36)
    c.icon(icon, cx - s / 2, y + h * .08 + (h * .46 - s) / 2, s, stroke=WHITE if hlava else None, sw=1.7)
    _radky(c, x + w * .12, y + h * .64, w * .76, 3, h * .1)
    c.end()


def _listy(c, cx, cy, s, m):
    for dx, deg, icon in ((-.46, -11, "pen-tool"), (.46, 11, "star"), (0, 0, m["obor"])):
        _list(c, cx + dx * s, cy + abs(dx) * s * .1, s * .62, s * .84, deg, icon, None if dx else c.p["fill"])


def _karty(c, cx, cy, s, m):
    for i, icon in enumerate(("package", m["obor"], "star")):
        w, x = s * .52, cx + (i - 1) * s * .58
        _papir(c, x, cy, w, s * .8)
        c.rect(x - w / 2 + 12, cy - s * .4 + 12, w - 24, s * .42, c.p["fill"] if i == 1 else c.p["tint"], r=12)
        k = s * .27
        c.icon(icon, x - k / 2, cy - s * .4 + 12 + (s * .42 - k) / 2, k, stroke=WHITE if i == 1 else None, sw=1.7)
        _radky(c, x - w * .38, cy + s * .12, w * .76, 2, s * .1)
        c.tick(x + w * .3, cy + s * .32, s * .045)


def _prispevky(c, cx, cy, s, m):
    for i, icon in enumerate((m["obor"], "heart", "sun", "camera", "message-circle", "star")):
        t = s * .42
        x, y = cx + (i % 3 - 1.5) * t * 1.08, cy + (i // 3 - 1) * t * 1.08
        j = (i + i // 3) % 3
        _stin(c, x, y, t, t, 16, (c.p["fill"], c.p["tint"], mix(c.p["gold"], WHITE, .55))[j])
        c.icon(icon, x + t * .22, y + t * .22, t * .56, stroke=None if j else WHITE, sw=1.7)


def _papir(c, cx, cy, w, h, r=18, fill=WHITE):
    """A card centred on cx, cy; -> its box."""
    _stin(c, cx - w / 2, cy - h / 2, w, h, r, fill)
    return cx - w / 2, cy - h / 2, w, h


def _nabidka(c, cx, cy, s, m):
    x, y, w, h = _papir(c, cx, cy, s * .78, s)
    c.rect(x, y, w, h * .2, c.p["fill"], r=18)
    c.icon(m["obor"], x + w * .07, y + h * .03, h * .14, stroke=WHITE, sw=1.8)
    c.rect(x + w * .3, y + h * .08, w * .5, h * .045, WHITE, r=8)
    for i in range(3):
        yy = y + h * (.3 + i * .12)
        c.skel(x + w * .08, yy, w * (.46, .38, .5)[i], h * .04)
        c.skel(x + w * .72, yy, w * .2, h * .04, fill=c.p["tint"])
        c.rect(x + w * .08, yy + h * .075, w * .84, 2, c.p["line"])
    c.rect(x + w * .5, y + h * .72, w * .42, h * .16, c.p["tint"], r=14)
    c.icon("banknote", x + w * .6, y + h * .72 + h * .02, h * .12, sw=1.8)
    c.tick(x + w, y + h * .95 - s * .06, s * .1)


def _seznam(c, cx, cy, s, m):
    x, y, w, h = _papir(c, cx, cy, s * .78, s)
    c.rect(cx - w * .2, y - h * .03, w * .4, h * .09, c.p["fill"], r=12)
    k = h * .22
    c.icon(m["obor"], cx - k / 2, y + h * .1, k, sw=1.7)
    _radky(c, x + w * .12, y + h * .4, w * .76, 4, h * .14, tick=True)


def _dopis(c, cx, cy, s, m):
    w, h = s * 1.25, s * .8
    x, y = cx - w / 2, cy - h * .4
    _stin(c, x + w * .1, y - h * .22, w * .8, h * .8)
    k = h * .4
    c.icon(m["obor"], cx - k / 2, y - h * .17, k, sw=1.7)
    _stin(c, x, y + h * .2, w, h * .75, 18, mix(c.p["fill"], WHITE, .72))
    c.path("M%.1f %.1fL%.1f %.1fL%.1f %.1f" % (x + 16, y + h * .25, cx, y + h * .66, x + w - 16, y + h * .25), stroke=c.p["fill"], sw=8)


def _stranka(c, cx, cy, s, m):
    x, y, w, h = _papir(c, cx, cy, s * 1.4, s * .92, 20)
    for i in range(3):
        c.circle(x + 30 + i * 28, y + 26, 8, c.p["frame2"])
    c.rect(x + w * .05, y + h * .14, w * .9, h * .4, c.p["fill"], r=14)
    k = h * .3
    c.icon(m["obor"], x + w * .72, y + h * .19, k, stroke=WHITE, sw=1.7)
    for k, v in ((.22, .42), (.35, .28)):
        c.rect(x + w * .1, y + h * k, w * v, h * .07, WHITE, r=8)
    for i in range(3):
        c.rect(x + w * (.05 + i * .31), y + h * .62, w * .28, h * .28, c.p["tint"], r=12)
        c.tick(x + w * (.19 + i * .31), y + h * .76, h * .06)


def _bubliny(c, cx, cy, s, m):
    for dx, dy, fill, icon in ((-.28, -.26, WHITE, m["obor"]), (.28, .26, c.p["fill"], "check")):
        w, h = s, s * .44
        x, y = cx + dx * s - w / 2, cy + dy * s - h / 2
        _stin(c, x, y, w, h, h * .35, fill)
        white = fill != WHITE
        c.icon(icon, x + h * .22, y + h * .2, h * .6, stroke=WHITE if white else None, sw=2)
        for i in range(2):
            c.rect(x + h * 1.05, y + h * (.3 + i * .25), w * (.46, .32)[i], h * .12, WHITE if white else c.p["skel"], r=10)


def _video(c, cx, cy, s, m):
    x, y, w, h = _papir(c, cx, cy, s * 1.5, s * .86, 22, mix(c.p["fill"], WHITE, .75))
    c.icon(m["obor"], x + w * .06, y + h * .1, h * .34, sw=1.6)
    c.circle(cx, cy, h * .22, c.p["fill"])
    c.path("M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (cx - h * .06, cy - h * .11, cx + h * .12, cy, cx - h * .06, cy + h * .11), fill=WHITE)
    c.rect(x + w * .06, y + h * .86, w * .88, 12, WHITE, r=6)
    c.rect(x + w * .06, y + h * .86, w * .4, 12, c.p["fill"], r=6)


def _zprava(c, cx, cy, s, m):
    x, y, w, h = _papir(c, cx, cy, s * .78, s)
    c.icon(m["obor"], x + w * .1, y + h * .07, h * .2, sw=1.7)
    _radky(c, x + w * .46, y + h * .11, w * .42, 2, h * .1)
    for i, v in enumerate((.42, .33, .24, .13)):
        c.rect(x + w * (.12 + i * .2), y + h * (.82 - v), w * .14, h * v, c.p["fill"] if i == 3 else mix(c.p["fill"], WHITE, .6), r=8)
    c.rect(x + w * .08, y + h * .83, w * .84, 5, c.p["line"])
    c.tick(x + w, y + h * .95 - s * .06, s * .1)


def _kalendar(c, cx, cy, s, m):
    x, y, w, h = _papir(c, cx, cy, s * 1.1, s, 20)
    c.rect(x, y, w, h * .22, c.p["fill"], r=20)
    c.icon(m["obor"], cx - h * .08, y + h * .03, h * .16, stroke=WHITE, sw=1.8)
    for i in range(12):
        bx, by = x + w * (.07 + (i % 4) * .225), y + h * (.29 + (i // 4) * .23)
        c.rect(bx, by, w * .185, h * .18, c.p["tint"], r=10)
        if i < 7:
            c.tick(bx + w * .0925, by + h * .09, h * .055)


def _hovor(c, cx, cy, s, m):
    w, h, f = s * 1.5, s * .9, c.p["fill"]
    x, r = cx - w / 2, h * .3
    _kruh(c, x + r, cy, r, "phone", f)
    for i in range(3):  # it rings
        k = r * (1.25 + i * .3)
        c.path("M%.1f %.1fA%.1f %.1f 0 0 1 %.1f %.1f" % (x + r + k * .7, cy - k * .7, k, k, x + r + k * .7, cy + k * .7),
               stroke=f, sw=s * .025, op=1 - i * .25)
    for i, v in enumerate((.3, .7, 1, .55, .85, .4)):
        c.rect(x + w * (.42 + i * .05), cy - h * .22 * v, w * .028, h * .44 * v, f, r=w * .014)
    _papir(c, x + w * .87, cy, w * .26, h)
    c.icon("bot", x + w * .8, cy - h * .42, w * .14, sw=1.8)
    _radky(c, x + w * .77, cy + h * .02, w * .2, 3, h * .13, True)


def _tok(c, cx, cy, s, m):
    w, h = s * 1.6, s * .62
    x = cx - w / 2
    _papir(c, x + w * .13, cy, w * .26, h * .72, 16)
    c.icon("mail", x + w * .05, cy - h * .2, w * .16, sw=1.8)
    _kruh(c, cx - w * .06, cy, h * .26, "bot", c.p["fill"])
    for ax in (x + w * .27, cx + w * .02):
        c.icon("arrow-right", ax, cy - w * .035, w * .07, sw=2.4)
    x = _papir(c, x + w * .79, cy, w * .42, h)[0]
    c.rect(x, cy - h / 2, w * .42, h * .2, c.p["fill"], r=18)
    c.icon(m["obor"], x + w * .03, cy - h * .47, h * .14, stroke=WHITE, sw=1.8)
    _radky(c, x + w * .04, cy - h * .2, w * .34, 4, h * .17, True)


VECI = {k: globals()["_" + k] for k in
        "listy karty prispevky nabidka seznam dopis stranka bubliny video zprava kalendar hovor tok".split()}
SIRKA = {"listy": 1.65, "karty": 1.7, "prispevky": 1.4, "dopis": 1.25, "stranka": 1.4, "bubliny": 1.6, "video": 1.5,
         "kalendar": 1.1, "hovor": 1.5, "tok": 1.6}


def _kruh(c, cx, cy, r, icon, fill=WHITE):
    _stin(c, cx - r, cy - r, 2 * r, 2 * r, r, fill)
    c.icon(icon, cx - r * .58, cy - r * .58, r * 1.16, stroke=WHITE if fill != WHITE else None, sw=1.8)


def _strom(c, x, zem, s):
    c.rect(x - s * .06, zem - s * .5, s * .12, s * .5, c.p["desk2"], r=4)
    c.circle(x, zem - s * .8, s * .38, c.p["leaf"])
    c.circle(x + s * .2, zem - s * .6, s * .26, c.p["leaf2"])


def _nebe(c, x, y, w, h, k):
    c.rect(x, y, w, h, mix(c.p["canvas"], c.p["glow"], .16) if c.p.get("tma") else mix(c.p["fill"], WHITE, k))


def _krajina(c, x, y, w, h, m, floor, k, sky, sx, sy, sr, sg):
    """Sky, sun, grass; -> (ground, size, side)."""
    zem = floor - (floor - y) * k
    _nebe(c, x, y, w, h, sky)
    c.circle(x + w * (sx, 1 - sx, .5)[m["n"]], y + (floor - y) * sy, (floor - y) * sr, mix(c.p["gold"], WHITE, sg))
    c.rect(x, zem, w, y + h - zem, mix(c.p["leaf"], c.p["canvas"] if c.p.get("tma") else WHITE, .62))
    return zem, min((zem - y) * .9, w * .5), (-1, 1, -1)[m["n"]]


def _svet(c, x, y, w, h, m, floor):
    """The obor's sign, the trouble and a clock."""
    zem, s, side = _krajina(c, x, y, w, h, m, floor, .1, .84, .14, .16, .09, .25)
    cx = x + w * (.5 + side * (.2 if m["n"] < 2 else 0))
    _strom(c, x + w * (.5 + side * .45), zem, s * .42)
    c.rect(cx - s * .04, zem - s * .2, s * .08, s * .2, c.p["desk2"])
    _stin(c, cx - s * .46, zem - s * .98, s * .92, s * .84, s * .12)
    c.icon(m["obor"], cx - s * .33, zem - s * .89, s * .66, sw=1.5)
    r = s * .23
    if m["n"] == 2:
        _kruh(c, x + r * 1.15, zem - s * .62, r, "clock", c.p["fill"])
        _kruh(c, x + w - r * 1.15, zem - s * .36, r, m["trapeni"])
        return
    ox = x + w * (.5 - side * .25)
    _kruh(c, ox - side * r * .5, zem - s * .7, r, "clock", c.p["fill"])
    _kruh(c, ox + side * r * .75, zem - s * .25, r * .95, m["trapeni"])


def _vysledek(c, x, y, w, h, m, floor):
    """The result in the buyer's place: the sign, the delivered thing, done; never a road (ARCH-6)."""
    zem, s, side = _krajina(c, x, y, w, h, m, floor, .12, .86, .16, .14, .08, .2)
    ox, vx = x + w * (.5 + side * .27), x + w * (.5 - side * .1)
    _strom(c, x + w * (.5 - side * .44), zem, s * .38)
    _stin(c, ox - s * .26, zem - s * .62, s * .52, s * .5, s * .1)
    c.icon(m["obor"], ox - s * .19, zem - s * .56, s * .38, sw=1.5)
    t = min((zem - y) * .62, w * .56 / SIRKA.get(m["vec"], .9))
    VECI[m["vec"]](c, vx, zem - t * .52, t, m)
    r = s * .15
    tx, ty = vx + side * -1 * t * .36, zem - t * .98
    _stin(c, tx - r, ty - r, 2 * r, 2 * r, r)
    c.tick(tx, ty, r * .9)


def draw(c, x, y, w, h, m, floor):
    floor, tma = min(floor or y + h, y + h), c.p.get("tma")
    if any(m.get(k) not in ICONS for k in ("obor", "znak", "trapeni")) or m.get("vec") not in VECI:
        c.bad.append("motiv obrázku má neznámý znak")
        return
    if floor - y < c.h * .2:
        c.bad.append("na motiv obrázku nezbylo místo nad tlačítkem")
        return
    c.motiv_floor = floor + 1
    c.clip(x, y, w, h)
    if m["cast"] == "vec":
        zem = floor - (floor - y) * .2
        _nebe(c, x, y, w, h, .9)
        c.rect(x, zem, w, y + h - zem, mix(c.p["desk"], c.p["canvas"], .7) if tma else c.p["desk"])
        c.rect(x, zem, w, 10, c.p["desk2"])
        s = min((floor - y) * .86, w * .9 / SIRKA.get(m["vec"], .9))
        VECI[m["vec"]](c, x + w / 2, y + (floor - y) * .5, s, m)
    else:
        {"svet": _svet, "vysledek": _vysledek}[m["cast"]](c, x, y, w, h, m, floor)
    c.end()
