"""Kinds held in the hand: ebook (a 3D cover with its spine and page block), planovac (a spiral-bound week planner),
tisk (printed sheets with tick boxes and a name line), obraz (a framed picture with its wall label).
drawer(c, v) draws on 1080 px; v as kresleni.vec.nakresli makes it. Words: the record's slot texts (vec.sloty), the
ui words, the title and the name.
"""
from kresleni.platno import WHITE, mix
from kresleni.vec import sloty as S
from kresleni.vec.kus import tmavsi, SEDA, STIN, avatar, hero, obrazek, otoc, radky

PAPIR, KROUZEK = "#F6F1E7", "#8A93A3"
_BOD = r"bod|polozk|ukol|krok|otazk|radek|kontrol|kolonk"
_UKOL = r"ukol|udalost|termin|polozk|blok|aktivit|radek|plan"
MISTA = {
    "ebook": (("nadpis", r"nadpis|titul|nazev|hlavni"), ("podtitul", r"podtit|podnadpis|perex|popis|slogan"),
              ("stitek", r"stitek|bonus|zdarma|cena|nalepk"), ("autor", r"autor|jmen")),
    "planovac": (("nadpis", r"nadpis|titul|nazev|hlavni"), ("cil", r"cil|motto|poznam|citat"),
                 ("u1", _UKOL, 1), ("u2", _UKOL, 1), ("u3", _UKOL, 1)),
    "tisk": (("nadpis", r"nadpis|titul|nazev|hlavni"),) + tuple(("b%d" % i, _BOD, 1) for i in range(1, 6)),
    "obraz": (("nadpis", r"nadpis|titul|nazev|hlavni"), ("napis", r"napis|citat|motto|text na|obraz"),
              ("popis", r"popis|technik|rozmer|material|podtit|text")),
}


def _pruh(c, x, y, w, h, fill):
    """A flat parallelogram face of a book."""
    c.path("M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (x, y, x + w, y + h * .04, x + w, y + h * 1.04, x, y + h), fill=fill)


def ebook(c, v):
    x, y, w, h = 330, 190, 440, 640
    f = c.p["fill"]
    c.path("M%d %dQ540 %d %d %dQ540 %d %d %dZ" % (x - 40, y + h + 40, y + h + 80, x + w + 70, y + h + 40, y + h + 10, x - 40,
                                                   y + h + 40), fill=mix(c.p["canvas"], "#7A808C", .25))
    _pruh(c, x + w, y, 34, h, PAPIR)
    for i in range(5):
        c.path("M%.1f %.1fL%.1f %.1f" % (x + w + 4, y + 40 + i * 120, x + w + 30, y + 42 + i * 125), stroke="#E2D9C6", sw=2)
    c.path("M%.1f %.1fL%.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (x, y + h, x + w, y + h, x + w + 34, y + h + 26, x + 30, y + h + 26),
           fill="#EDE5D3")
    hero(c)
    c.rect(x, y, w, h, f, r=6)
    hero(c, False)
    c.rect(x, y, 34, h, tmavsi(f, .22), r=6)
    c.rect(x + 34, y, 6, h, mix(f, WHITE, .35))
    b = S.titul(c, x + 66, y + 46, w - 100, v, 46, 4, on=f, nejmin=22)
    t = S.text(v, "podtitul")
    if t and S.vejde(t, w - 100, 22, 400, 2, 18) and b + c.block(w - 100, t, 22, 400, 2, floor=18)[0] < y + h - 280:
        b = c.text(x + 66, b + 12, w - 100, t, 22, lines=2, on=f, floor=18)
    iw = w - 100
    ih = min(iw * 3 / 4, y + h - 110 - b - 24)
    iw = ih * 4 / 3
    obrazek(c, x + 66, b + 24, iw, ih, v, 10)
    avatar(c, x + 92, y + h - 58, 24, v, tmavsi(f, .2))
    if v["name"]:
        c.text(x + 128, y + h - 74, w - 170, v["name"], 22, 700, lines=1, on=f)
    elif S.ma(v):
        S.pis(c, x + 128, y + h - 74, w - 170, S.text(v, "autor"), 22, 700, on=f, floor=18)
    t = S.text(v, "stitek")
    if t and S.vejde(t, 112, 21, 700, 3, 18):
        c.circle(x + w + 4, y + h - 210, 74, WHITE, stroke=f, sw=5)
        hh, _ = c.block(112, t, 21, 700, 3, floor=18)
        c.text(x + w + 4, y + h - 210 - hh / 2, 112, t, 21, 700, c.p["accent_text"], "middle", 3, floor=18)


def planovac(c, v):
    x, y, w, h = 170, 220, 740, 690
    c.rect(x + 14, y + 14, w, h, mix(c.p["fill"], WHITE, .6), r=22)
    c.rect(x, y, w, h, WHITE, r=22, extra=STIN)
    hero(c)
    c.rect(x, y, w, 150, c.p["fill"], r=22)
    hero(c, False)
    c.rect(x, y + 120, w, 30, c.p["fill"])
    for i in range(9):
        cx = x + 50 + i * 80
        c.circle(cx, y + 26, 11, c.p["canvas"])
        c.path("M%.1f %.1fC%.1f %.1f %.1f %.1f %.1f %.1f" % (cx, y + 30, cx - 26, y + 30, cx - 26, y - 34, cx, y - 34),
               stroke=KROUZEK, sw=8)
    S.titul(c, x + 40, y + 52, w - 150, v, 40, 2, on=c.p["fill"], nejmin=20)
    avatar(c, x + w - 62, y + 86, 32, v, tmavsi(c.p["fill"], .2))
    gx, gw, gy = x + 30, (w - 60) / 7, y + 180
    for i in range(7):
        cx = gx + i * gw
        if i == 0:
            c.text(cx + 6, gy, gw - 8, v["ui"][0], 22, 700, lines=1)
        elif S.ma(v):
            c.circle(cx + gw / 2, gy + 13, 8, c.p["tint"])
        else:
            c.skel(cx + 12, gy + 6, gw * .6, 14)
        c.rect(cx, gy + 44, 2, h - (300 if S.ma(v) else 260), mix(SEDA, WHITE, .3))
        for r in range(3):
            ry = gy + 70 + r * 140
            if S.ma(v):
                _den(c, v, r, i, cx, ry, gw)
            elif (i + r) % 3 == 0:
                c.rect(cx + 8, ry, gw - 16, 88, mix(c.p["fill"], WHITE, (.55, .75, .4)[r]), r=10)
            elif (i * 2 + r) % 4 == 1:
                c.tick(cx + 28, ry + 30, 16)
                c.skel(cx + 50, ry + 24, gw - 64, 10)
            else:
                c.skel(cx + 12, ry + 24, gw - 28, 10, mix(SEDA, WHITE, .3))
    for r in range(4):
        c.rect(gx, gy + 54 + r * 140, w - 60, 2, mix(SEDA, WHITE, .4))
    if S.ma(v):
        S.pis(c, x + 40, y + h - 50, w - 80, S.text(v, "cil"), 21, 700, c.p["accent_text"], floor=18)


def _den(c, v, r, i, cx, ry, gw):
    """1 cell of a planner with a record: a task block over 3 days with its text, else a tick or nothing."""
    od = (0, 2, 4)[r]
    if i == od:
        f = mix(c.p["fill"], WHITE, (.72, .82, .65)[r])
        c.rect(cx + 8, ry, gw * 3 - 16, 88, f, r=10)
        c.rect(cx + 8, ry, 8, 88, c.p["fill"], r=4)
        S.pis(c, cx + 28, ry + 10, gw * 3 - 50, S.text(v, "u%d" % (r + 1)), 20, 700, lines=3, floor=16)
    elif not od < i < od + 3 and (i * 2 + r) % 4 == 1:
        c.tick(cx + gw / 2, ry + 44, 18)


def tisk(c, v):
    for deg, k in ((-9, .55), (6, .75)):
        otoc(c, deg, 540, 560)
        c.rect(270, 170, 560, 760, mix(c.p["fill"], WHITE, k), r=14, extra=STIN)
        c.end()
    x, y, w, h = 250, 160, 580, 780
    c.rect(x, y, w, h, WHITE, r=14, extra=STIN)
    hero(c)
    c.rect(x + 36, y + 40, w - 72, 160, c.p["fill"], r=12)
    hero(c, False)
    S.titul(c, x + 66, y + 64, w - 132, v, 40, 3, on=c.p["fill"], nejmin=20)
    jy = y + 236
    c.text(x + 40, jy, 120, v["ui"][0], 26, 700, lines=1)
    c.rect(x + 160, jy + 30, w - 200, 3, SEDA)
    for i in range(5):
        ry = jy + 70 + i * 82
        c.rect(x + 40, ry, 44, 44, WHITE, r=8, stroke=c.p["fill"], sw=4)
        if i < 2:
            c.path("M%d %dl12 14l20 -26" % (x + 50, ry + 22), stroke=c.p["fill"], sw=7)
        if S.ma(v):
            S.pis(c, x + 106, ry + 6, w - 160, S.text(v, "b%d" % (i + 1)), 22, lines=2, floor=18)
        else:
            radky(c, x + 110, ry + 8, w - 170, 2, 24, 10)
    c.icon(v["ikona"], x + w - 120, y + h - 120, 80, sw=2)
    avatar(c, x + 62, y + h - 58, 22, v)
    if v["name"]:
        S.jmeno(c, x + 96, y + h - 70, w - 250, v, 20, c.p["muted"])
    otoc(c, 32, 900, 760)
    c.rect(876, 560, 46, 330, "#F2C14E", r=8, extra=STIN)
    c.path("M876 890L922 890L899 940Z", fill="#F1DDBC")
    c.rect(876, 560, 46, 40, mix(c.p["fill"], WHITE, .3), r=8)
    c.end()


def obraz(c, v):
    x, y, w = 150, 200, 500
    h = w * 5 / 4
    c.rect(x + 10, y + 14, w, h, mix(c.p["canvas"], "#7A808C", .3), r=6)
    hero(c)
    c.rect(x, y, w, h, c.p["fill"], r=6)
    hero(c, False)
    c.rect(x + 22, y + 22, w - 44, h - 44, WHITE)
    obrazek(c, x + 50, y + 50, w - 100, (w - 100) * 5 / 4, v)
    t = S.text(v, "napis")
    if t and S.vejde(t, 300, 30, 700, 3, 20):
        hh, _ = c.block(300, t, 30, 700, 3, floor=20)
        c.rect(x + 70, y + 520 - hh, w - 140, hh + 40, WHITE, r=14, extra=STIN)
        c.text(x + w / 2, y + 540 - hh, 300, t, 30, 700, c.p["accent_text"], "middle", 3, floor=20)
    p = S.text(v, "popis")
    p = p if p and S.vejde(p, 248, 19, 400, 3, 18) else None
    lx, ly = 700, 520 if p else 560
    c.rect(lx, ly, 300, 300 if p else 220, WHITE, r=10, extra=STIN)
    b = S.titul(c, lx + 26, ly + 26, 248, v, 28, 3, nejmin=16)
    if p:
        b = c.text(lx + 26, b + 8, 248, p, 19, fill=c.p["muted"], lines=3, floor=18)
    avatar(c, lx + 46, max(b, ly + 140) + 26, 18, v)
    if v["name"]:
        S.jmeno(c, lx + 74, max(b, ly + 140) + 12, 200, v, 18, c.p["muted"])
