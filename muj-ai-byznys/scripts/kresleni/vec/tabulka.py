"""Kinds made of numbers or parts: tabulka (a spreadsheet: formula bar, column letters, row numbers, a selected cell, a
total row and a small bar chart), report (a cover beside a page with a chart and ticked findings), balicek (an open
box with several products standing out of it). drawer(c, v) draws on 1080 px; v as kresleni.vec.nakresli makes it. Words: the record's slot texts (vec.sloty), the
ui words, the title and the name.
"""
from kresleni import znaky as Z
from kresleni.platno import WHITE, mix
from kresleni.vec import sloty as S
from kresleni.vec.kus import tmavsi, SEDA, SEDA2, STIN, avatar, hero, otoc, radky

HLAVA = "#F1F3F4"
_RADEK = r"radek|polozk|zaznam|zakazn|objedn|klient|produkt|jmen"
_ZJISTENI = r"zjisten|bod|vysled|doporuc|polozk|radek|zaver"
_KUS = r"produkt|soucast|polozk|cast|bonus|modul|obsah|kus|dil"
MISTA = {
    "tabulka": (("nadpis", r"nadpis|titul|nazev|hlavni"), ("vzorec", r"vzorec|funkc|formul|bunk"),
                ("soucet", r"soucet|celkem|suma|vysled"),) + tuple(("r%d" % i, _RADEK, 1) for i in range(1, 5)),
    "report": (("nadpis", r"nadpis|titul|nazev|hlavni"), ("podtitul", r"podtit|podnadpis|perex|popis"),
               ("obdobi", r"obdobi|datum|mesic|rok|verze|stitek"), ("z1", _ZJISTENI, 1), ("z2", _ZJISTENI, 1), ("z3", _ZJISTENI, 1)),
    "balicek": (("nadpis", r"nadpis|titul|nazev|hlavni"), ("podtitul", r"podtit|podnadpis|perex|popis|slogan"),
                ("cena", r"cena|hodnot|sleva|zdarma|usetr"), ("k1", _KUS, 1), ("k2", _KUS, 1), ("k3", _KUS, 1)),
}


def _bunky(c, v, gx, cw, ty, rh):
    """The data rows of a sheet with a record: labels running over column B, data bars, status dots and ticks."""
    for r in range(2, 7):
        ry = ty + r * rh
        if not S.pis(c, gx + 20, ry + 16, cw * 2 - 40, S.text(v, "r%d" % (r - 1)), 21, floor=18) > ry + 16:
            c.tick(gx + cw + cw / 2, ry + rh / 2, 13, mix(c.p["fill"], WHITE, .3))
        k = (.7, .45, .9, .3, .6)[r - 2]
        c.rect(gx + 2 * cw + 18, ry + 16, (cw - 36) * k, 28, mix(c.p["fill"], WHITE, .45), r=4)
        c.circle(gx + 3 * cw + 34, ry + rh / 2, 10, (Z.ONLINE, c.p["gold"], Z.ONLINE, c.p["fill"], Z.ONLINE)[r - 2])
        if r % 2:
            c.tick(gx + 4 * cw + 34, ry + rh / 2, 13)


def _fx(c, x, y, col):
    c.path("M%d %dC%d %d %d %d %d %dM%d %dL%d %dM%d %dL%d %dM%d %dL%d %d" % (
        x + 8, y + 32, x + 8, y + 6, x + 14, y + 2, x + 24, y + 4, x + 2, y + 15, x + 18, y + 15, x + 24, y + 16, x + 40, y + 34,
        x + 40, y + 16, x + 24, y + 34), stroke=col, sw=3.2)


def tabulka(c, v):
    x, y, w, h = 40, 170, 1000, 720
    c.rect(x, y, w, h, WHITE, r=20, extra=STIN)
    c.rect(x, y, w, 56, SEDA2, r=20)
    c.rect(x, y + 36, w, 20, SEDA2)
    for i in range(6):
        c.rect(x + 24 + i * 52, y + 16, 34, 24, SEDA, r=6)
    fy = y + 66
    c.rect(x + 20, fy, 110, 40, WHITE, r=6, stroke=SEDA, sw=2)
    _fx(c, x + 146, fy + 2, c.p["muted"])
    c.rect(x + 200, fy, w - 220, 40, WHITE, r=6, stroke=SEDA, sw=2)
    if S.ma(v):
        S.pis(c, x + 220, fy + 8, w - 250, S.text(v, "vzorec"), 20, floor=18)
    else:
        c.skel(x + 220, fy + 14, 260, 12)
    gx, cw, gy, rh = x + 56, 188, fy + 56, 60
    c.rect(x, gy, w, 40, HLAVA)
    for i in range(5):
        c.text(gx + i * cw + cw / 2, gy + 8, 30, "ABCDE"[i], 22, 700, c.p["muted"], "middle", 1)
        c.rect(gx + i * cw, gy, 2, 40 + rh * 8, SEDA)
    ty = gy + 40
    for r in range(8):
        ry = ty + r * rh
        c.rect(x, ry, 56, rh, HLAVA)
        c.text(x + 28, ry + 18, 40, str(r + 1), 22, 400, c.p["muted"], "middle", 1)
        c.rect(x, ry + rh - 2, w, 2, SEDA2)
    S.titul(c, gx + 20, ty + 12, cw * 3, v, 30, 1, fill=c.p["accent_text"], nejmin=16)
    hero(c)
    c.rect(gx + 2, ty + rh, cw * 5 - 2, rh - 2, c.p["fill"])
    hero(c, False)
    for i in range(5):
        if S.ma(v):
            c.icon(("file-text", "check", "trending-up", "circle-check", "star")[i], gx + 22 + i * cw, ty + rh + 14, 30,
                   stroke=WHITE, sw=2.4)
        else:
            c.skel(gx + 24 + i * cw, ty + rh + 24, (120, 90, 110, 80, 100)[i], 12, mix(c.p["fill"], WHITE, .6))
    if S.ma(v):
        _bunky(c, v, gx, cw, ty, rh)
    for r in range(2, 7 * (not S.ma(v))):
        for i in range(5):
            c.skel(gx + 24 + i * cw, ty + r * rh + 24, ((100, 70, 120, 90)[(r + i) % 4]) * (1 if i else 1.2), 12)
    tr = ty + 7 * rh
    c.rect(gx + 2, tr, cw * 5 - 2, rh - 2, c.p["tint"])
    c.text(gx + 20, tr + 16, cw - 30, v["ui"][0], 24, 700, lines=1)
    if S.ma(v):
        S.pis(c, gx + 5 * cw - 20, tr + 16, cw * 2 - 40, S.text(v, "soucet"), 24, 700, c.p["accent_text"], "end", floor=18)
    else:
        c.skel(gx + 4 * cw + 24, tr + 22, 110, 16, c.p["fill"])
    c.rect(gx + 2 * cw, ty + 4 * rh, cw, rh, "none", stroke=c.p["fill"], sw=5)
    c.rect(gx + 3 * cw - 8, ty + 5 * rh - 8, 16, 16, c.p["fill"], stroke=WHITE, sw=3)
    bx, by = x + w - 330, ty + 2 * rh + 20
    c.rect(bx, by, 290, 230, WHITE, r=14, extra=STIN)
    for i, k in enumerate((.35, .55, .45, .75, 1)):
        c.rect(bx + 30 + i * 50, by + 200 - 160 * k, 34, 160 * k, mix(c.p["fill"], WHITE, .6 - i * .14), r=5)
    c.rect(bx + 20, by + 202, 250, 3, SEDA)


def report(c, v):
    f = c.p["fill"]
    otoc(c, 5, 760, 600)
    x, y = 500, 290
    c.rect(x, y, 520, 620, WHITE, r=16, extra=STIN)
    c.text(x + 44, y + 40, 300, v["ui"][0], 32, 700, fill=c.p["accent_text"], lines=1)
    for i, k in enumerate((.36, .52, .44, .7, 1)):
        c.rect(x + 50 + i * 82, y + 300 - 180 * k, 56, 180 * k, mix(f, WHITE, .7 - i * .15) if i < 4 else f, r=8)
    c.rect(x + 40, y + 304, 440, 4, SEDA)
    c.path("M%d %dL%d %dL%d %dL%d %d" % (x + 80, y + 200, x + 166, y + 170, x + 252, y + 180, x + 424, y + 96), stroke=c.p["gold"], sw=7)
    for i in range(3):
        yy = y + 350 + i * 82
        c.tick(x + 70, yy + 22, 24)
        if S.ma(v):
            S.pis(c, x + 114, yy + 2, 350, S.text(v, "z%d" % (i + 1)), 22, lines=2, floor=18)
        else:
            radky(c, x + 114, yy + 6, 330 - i * 40, 2, 28, 12)
    c.end()
    x, y, w, h = 60, 190, 420, 680
    hero(c)
    c.rect(x, y, w, h, f, r=12, extra=STIN)
    hero(c, False)
    c.rect(x + 44, y + h - 130, w - 88, 3, mix(f, WHITE, .45))
    b = S.titul(c, x + 44, y + 60, w - 88, v, 46, 4, on=f, nejmin=22)
    t = S.text(v, "podtitul")
    if t and S.vejde(t, w - 88, 24, 400, 3, 18) and b + c.block(w - 88, t, 24, 400, 3, floor=18)[0] < y + h - 160:
        b = c.text(x + 44, b + 14, w - 88, t, 24, lines=3, on=f, floor=18)
    t = S.text(v, "obdobi")
    t = t if t and S.vejde(t, w - 88 - 42, 22, 700, 1, 18) else None
    if t:
        c.pill(x + 44, y + h - 196, t, 22, fill=tmavsi(f, .25), maxw=w - 88)
    if not S.ma(v):
        c.icon(v["ikona"], x + 44, max(b + 30, y + 330), 150, stroke=WHITE, sw=1.6)
    elif b + 130 <= y + h - (210 if t else 140):
        c.icon(v["ikona"], x + 44, b + 24, 100, stroke=WHITE, sw=1.8)
    avatar(c, x + 74, y + h - 70, 28, v, tmavsi(f, .2))
    if v["name"]:
        c.text(x + 116, y + h - 88, w - 150, v["name"], 24, 700, lines=1, on=f)


def balicek(c, v):
    f = c.p["fill"]
    for deg, cx, k, ic, kus, tx, tw in ((-14, 390, .55, "play", "k2", -96, 112), (10, 690, .75, "book-open", "k3", -16, 112),
                                        (-2, 540, .35, "list-checks", "k1", -90, 180)):
        otoc(c, deg, cx, 420)
        c.rect(cx - 130, 230, 260, 360, mix(f, WHITE, k), r=14, extra=STIN)
        c.rect(cx - 104, 256, 208, 150, WHITE, r=10)
        t = S.text(v, kus)
        if t and S.vejde(t, tw, 21, 700, 3, 18):  # side cards: only the part the front card leaves free
            c.icon(ic, cx + tx, 268, 36, sw=2.4)
            c.text(cx + tx, 314, tw, t, 21, 700, lines=3, floor=18)
        else:
            c.icon(ic, cx - 40, 291, 80, sw=2.4)
        if not S.ma(v):
            radky(c, cx - 100, 430, 200, 2, 30, 12, WHITE)
        c.end()
    c.path("M220 500L860 500L820 440L260 440Z", fill=mix(f, WHITE, .45))
    hero(c)
    c.rect(220, 500, 640, 380, f, r=14, extra=STIN)
    hero(c, False)
    c.rect(330, 500, 60, 380, mix(f, WHITE, .3))
    b = S.titul(c, 430, 540, 400, v, 42, 4, on=f, nejmin=20)
    t = S.text(v, "podtitul")
    if t and S.vejde(t, 400, 22, 400, 2, 18) and b + 12 + c.block(400, t, 22, 400, 2, floor=18)[0] <= 800:
        c.text(430, b + 12, 400, t, 22, lines=2, on=f, floor=18)
    if v["name"]:
        avatar(c, 456, 830, 22, v, tmavsi(f, .2))
        c.text(490, 814, 340, v["name"], 22, 700, lines=1, on=f)
    c.path("M860 560L900 600", stroke=SEDA, sw=3)
    c.rect(870, 590, 170, 64, WHITE, r=12, extra=STIN)
    c.circle(892, 622, 8, SEDA)
    c.text(910, 604, 120, v["ui"][0], 24, 700, lines=1)
    t = S.text(v, "cena")
    if t and S.vejde(t, 136, 22, 700, 3, 18):
        hh, _ = c.block(136, t, 22, 700, 3, floor=18)
        c.rect(870, 668, 170, hh + 28, WHITE, r=12, extra=STIN)
        c.text(887, 682, 136, t, 22, 700, c.p["accent_text"], lines=3, floor=18)
