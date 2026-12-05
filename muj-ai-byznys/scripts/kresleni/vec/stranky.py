"""Kinds opened as a page: web (a browser and the same site on a phone), kurz (a player beside a ticked lesson list),
komunita (overlapping member avatars above feed cards), email (a phone inbox with unread dots beside a 30-day grid).
drawer(c, v) draws on 1080 px; v as kresleni.vec.nakresli makes it. Words: the record's slot texts (vec.sloty), the
ui words, the title and the name.
"""
from kresleni import znaky as Z
from kresleni.platno import WHITE, fit, mix, width
from kresleni.vec import sloty as S
from kresleni.vec.kus import SEDA, SEDA2, STIN, avatar, hero, obrazek, radky
from kresleni.vec.lokal import slovo
from kresleni.zarizeni import phone

_BOD = r"vyhod|karta|sluzb|bod|polozk|funkc|duvod"
_LEKCE = r"lekc|kapitol|modul|tema|obsah|dil"
_RADEK = r"predmet|zprav|e-?mail|radek|polozk|dopis"
MISTA = {
    "web": (("nadpis", r"nadpis|hero|titul|hlavni|slogan"), ("podnadpis", r"podnadpis|perex|popis|podtit"),
            ("tlacitko", r"tlacit|button|cta"), ("v1", _BOD, 1), ("v2", _BOD, 1), ("v3", _BOD, 1)),
    "kurz": (("nadpis", r"nadpis|titul|nazev|hlavni"), ("popis", r"popis|perex|podtit|text"),
             ("l1", _LEKCE, 1), ("l2", _LEKCE, 1), ("l3", _LEKCE, 1), ("l4", _LEKCE, 1)),
    "komunita": (("nadpis", r"nadpis|titul|nazev|hlavni"), ("clenove", r"clen|lid|pocet|skupin"),
                 ("autor", r"autor|jmen|kdo"), ("p1", r"prispev|post|zprav|otazk|text|obsah|tema|vlakn", 1),
                 ("p2", r"prispev|post|zprav|otazk|text|obsah|tema|vlakn", 1)),
    "email": (("nadpis", r"nadpis|titul|hlavni"), ("tlacitko", r"tlacit|button|cta"), ("serie", r"serie|kurz|dni|pocet|plan"),
              ("r1", _RADEK, 1), ("r2", _RADEK, 1), ("r3", _RADEK, 1)),
}


def _tlacitko(c, x, y, t, fill):
    """The page's white button: the record's word in the accent ink, else an arrow."""
    if t and S.vejde(t, 300, 22, 700, 1, 18):
        s, ls = fit(t, 300, 22, 700, 1, 18)
        c.rect(x, y, width(ls[0], s, 700) + 48, 52, WHITE, r=26)
        c.text(x + 24, y + 13, 300, t, 22, 700, fill or c.p["accent_text"], lines=1, floor=18)
    else:
        c.rect(x, y, 150, 52, WHITE, r=26)
        c.icon("arrow-right", x + 59, y + 10, 32, stroke=c.p["fill"], sw=2.6)


def _okno(c, x, y, w, h):
    """A browser window: 3 dots and the address bar; -> the page's top y."""
    c.rect(x, y, w, h, WHITE, r=24, extra=STIN)
    c.rect(x, y, w, 58, SEDA2, r=24)
    c.rect(x, y + 34, w, 24, SEDA2)
    for i, col in enumerate(("#FF5F57", "#FEBC2E", "#28C840")):
        c.circle(x + 34 + i * 30, y + 29, 9, col)
    c.rect(x + 150, y + 14, w - 300, 30, WHITE, r=15)
    return y + 58


def web(c, v):
    x, y, w = 50, 170, 860
    f = c.p["fill"]
    top = _okno(c, x, y, w, 640)
    avatar(c, x + 52, top + 44, 24, v)
    S.jmeno(c, x + 88, top + 30, 200, v, 24)
    for i in range(3 * (not S.ma(v))):
        c.skel(x + 360 + i * 90, top + 38, 64, 12)
    c.pill(x + w - 30, top + 18, v["ui"][0], 22, anchor="end")
    hy = top + 92
    hero(c)
    c.rect(x, hy, w, 330, f)
    hero(c, False)
    b = S.titul(c, x + 40, hy + 40, 400, v, 46, 3, on=f, nejmin=22)
    t = S.text(v, "podnadpis")
    if t and S.vejde(t, 400, 22, 400, 2, 18) and b + 14 + c.block(400, t, 22, 400, 2, floor=18)[0] <= hy + 238:
        c.text(x + 40, b + 14, 400, t, 22, lines=2, on=f, floor=18)
    if S.ma(v):
        _tlacitko(c, x + 40, hy + 250, S.text(v, "tlacitko"), None)
    else:
        c.rect(x + 40, hy + 250, 180, 52, WHITE, r=26)
        c.skel(x + 74, hy + 270, 112, 12, mix(f, WHITE, .4))
    sx, sw = x + 470, 360
    obrazek(c, sx, hy + 62, sw, sw * 9 / 16, v, 16)
    for i in range(3):
        bx = x + 40 + i * 270
        c.rect(bx, hy + 356, 240, 76, c.p["tint"], r=14)
        c.icon(("star", "check", v["ikona"])[i], bx + 18, hy + 374, 40, sw=2.2)
        if S.ma(v) and i < 2:  # the 3rd card sits under the phone
            S.pis(c, bx + 70, hy + 364, 160, S.text(v, "v%d" % (i + 1)), 19, 700, lines=3, floor=16)
        elif not S.ma(v):
            radky(c, bx + 76, hy + 380, 140, 2, 26, 10)
    px, py, pw, ph, pt = phone(c, 770, 430, 260, 540)
    c.clip(px, py, pw, ph, 30)
    py += pt
    c.rect(px, py, pw, 190, f)
    if S.ma(v):
        S.pis(c, px + 18, py + 22, pw - 36, v["title"] or S.text(v, "nadpis"), 22, 700, lines=3, on=f, floor=15)
    else:
        c.rect(px + 18, py + 30, pw * .7, 14, mix(f, WHITE, .55), r=7)
        c.rect(px + 18, py + 56, pw * .5, 14, mix(f, WHITE, .55), r=7)
    t = S.text(v, "tlacitko") if S.ma(v) else None
    t = t if t and S.vejde(t, pw - 76, 18, 700) else None
    bw = width(t, 18, 700) + 40 if t else 120
    c.rect(px + 18, py + 110, bw, 40, WHITE, r=20)
    if t:
        c.text(px + 38, py + 120, bw - 40, t, 18, 700, c.p["accent_text"], lines=1)
    obrazek(c, px + 14, py + 206, pw - 28, (pw - 28) * 9 / 16, v, 12)
    if S.ma(v):
        S.pis(c, px + 18, py + 350, pw - 36, S.text(v, "v3") or S.text(v, "podnadpis"), 19, lines=4, floor=16)
    else:
        radky(c, px + 18, py + 350, pw - 40, 3, 26, 10)
    c.end()


def kurz(c, v):
    x, y, w, h = 50, 170, 980, 730
    c.rect(x, y, w, h, WHITE, r=30, extra=STIN)
    avatar(c, x + 54, y + 48, 24, v)
    S.jmeno(c, x + 90, y + 34, 300, v, 24)
    px, py, pw = x + 30, y + 100, 580
    ph = pw * 9 / 16
    hero(c)
    c.rect(px, py, pw, ph, c.p["fill"], r=18)
    hero(c, False)
    obrazek(c, px + 16, py + 16, pw - 32, ph - 32, v, 12, .2)
    c.circle(px + pw / 2, py + ph / 2, 62, WHITE)
    c.path("M%.1f %.1fl46 30l-46 30Z" % (px + pw / 2 - 18, py + ph / 2 - 30), fill=c.p["fill"])
    b = S.titul(c, px, py + ph + 26, pw, v, 34, 2, nejmin=20)
    if S.ma(v):
        for i in range(5):
            c.rect(px + i * pw / 5, b + 14, pw / 5 - 8, 14, c.p["fill"] if i < 2 else SEDA2, r=3)
        t = S.text(v, "popis")
        if t and S.vejde(t, pw, 20, 400, 2, 18) and b + 120 + c.block(pw, t, 20, 400, 2, floor=18)[0] <= y + h - 10:
            c.text(px, b + 120, pw, t, 20, fill=c.p["muted"], lines=2, floor=18)
    else:
        c.rect(px, b + 14, pw, 14, SEDA2, r=7)
        c.rect(px, b + 14, pw * .4, 14, c.p["fill"], r=7)
    c.pill(px, b + 50, v["ui"][1], 24)
    lx, lw = x + 640, 310
    c.rect(lx, py, lw, 520, c.p["soft"], r=18)
    for i in range(5):
        ry = py + 22 + i * 98
        if i < 2:
            c.tick(lx + 44, ry + 30, 22)
        else:
            c.circle(lx + 44, ry + 30, 20, WHITE, stroke=SEDA, sw=4)
        if S.ma(v):  # the record's lessons, the current one bold; „Lekce 1“ would add a digit it never wrote
            S.pis(c, lx + 82, ry + 8, lw - 100, S.text(v, "l%d" % (i + 1)), 21, 700 if i == 0 else 400, lines=2, floor=18)
        elif i == 0:
            c.text(lx + 82, ry + 12, lw - 100, v["ui"][0], 26, 700, lines=1)
        else:
            c.skel(lx + 82, ry + 20, (180, 200, 150, 170)[i - 1], 16)
        if not S.ma(v):
            c.skel(lx + 82, ry + 52, 110, 10, SEDA)


def komunita(c, v):
    x, y, w = 90, 160, 900
    c.rect(x, y, w, 780, WHITE, r=30, extra=STIN)
    avatar(c, x + 62, y + 64, 34, v)
    b = S.titul(c, x + 116, y + 34, 500, v, 36, 2, nejmin=20)
    c.pill(x + w - 30, y + 36, v["ui"][0], 26, anchor="end")
    ay = max(b, y + 120) + 70
    hero(c)
    for i in range(6):
        c.circle(x + 90 + i * 72, ay, 52, mix(c.p["fill"], WHITE, (0, .35, .6, .2, .5, .75)[i]), stroke=WHITE, sw=7)
        c.icon("user", x + 62 + i * 72, ay - 28, 56, stroke=WHITE, sw=2.4)
    hero(c, False)
    if S.ma(v):
        S.pis(c, x + 530, ay - 26, 330, S.text(v, "clenove"), 22, 700, lines=2, floor=18)
    else:
        c.skel(x + 540, ay - 10, 200, 20, SEDA)
    for k, (fy, fh) in enumerate(((ay + 84, 260), (ay + 364, 170))):
        c.rect(x + 30, fy, w - 60, fh, c.p["soft"], r=20)
        c.circle(x + 80, fy + 50, 28, mix(c.p["fill"], WHITE, .3 + k * .3))
        if not S.ma(v):
            c.skel(x + 124, fy + 32, 160, 16)
            c.skel(x + 124, fy + 60, 100, 10, SEDA)
            radky(c, x + 60, fy + 100, 360 if not k else 640, 3 - 2 * k, 30, 12)
        elif k:
            S.pis(c, x + 124, fy + 30, w - 200, S.text(v, "p2"), 22, lines=2, floor=18)
        else:
            S.pis(c, x + 124, fy + 34, 380, S.text(v, "autor"), 22, 700, floor=18)
            S.pis(c, x + 60, fy + 96, 360, S.text(v, "p1"), 22, lines=3, floor=18)
        for i, ic in enumerate(("heart", "message-circle")):
            c.icon(ic, x + 60 + i * 70, fy + fh - 54, 34, stroke=c.p["muted"], sw=2.2)
    sw = 340
    obrazek(c, x + w - 60 - sw, ay + 104, sw, sw * 9 / 16, v, 14)


def email(c, v):
    x, y, w = 90, 250, 360
    c.rect(x, y, w, 600 if S.ma(v) else 560, WHITE, r=28, extra=STIN)
    hero(c)
    c.rect(x, y, w, 120, c.p["fill"], r=28)
    c.rect(x, y + 90, w, 30, c.p["fill"])
    hero(c, False)
    c.icon("mail", x + w / 2 - 40, y + 20, 80, stroke=WHITE, sw=2.2)
    for i in range(30):
        cx, cy = x + 52 + (i % 6) * 51, y + 168 + (i // 6) * 78
        if i < 8:
            c.tick(cx, cy, 20)
        else:
            c.circle(cx, cy, 18, WHITE, stroke=SEDA, sw=4)
    if S.ma(v):
        S.pis(c, x + 26, y + 512, w - 52, S.text(v, "serie"), 21, 700, lines=2, floor=18)
    px, py, pw, ph, pt = phone(c, 500, 110, 480, 940)
    c.clip(px, py, pw, ph, 54)
    py += pt
    c.rect(px + 20, py + 10, pw - 40, 52, Z.YT_GREY, r=26)
    c.icon("search", px + 40, py + 22, 28, stroke=c.p["muted"], sw=2.4)
    avatar(c, px + 56, py + 120, 30, v)
    Z.neprecteno(c, px + pw - 36, py + 104)
    S.jmeno(c, px + 100, py + 92, pw - 160, v, 24)
    b = S.titul(c, px + 100, py + 130, pw - 130, v, 26, 2, nejmin=16)
    iw = pw - 120
    obrazek(c, px + 100, b + 12, iw, iw * 2 / 3, v, 12)
    c.pill(px + 100, b + 26 + iw * 2 / 3, slovo(v, "tlacitko", v["ui"][0], pw - 120, 22), 22, maxw=pw - 120)
    for k in range(3):
        ry = b + 110 + iw * 2 / 3 + k * 96
        c.circle(px + 56, ry + 28, 30, (SEDA, mix(c.p["fill"], WHITE, .5), SEDA)[k])
        if S.ma(v):
            S.pis(c, px + 100, ry + 4, pw - 160, S.text(v, "r%d" % (k + 1)), 20, 700 if k < 2 else 400, lines=2, floor=18)
        else:
            c.skel(px + 100, ry + 6, 180, 16, "#9AA1AD" if k < 2 else SEDA)
            c.skel(px + 100, ry + 38, 260, 12, SEDA)
        if k < 2:
            Z.neprecteno(c, px + pw - 36, ry + 16)
    c.end()
