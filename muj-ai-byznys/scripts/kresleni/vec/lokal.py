"""Kinds of a local business: mapy (a business profile in a maps app), schuzky (a week calendar full of meetings).
drawer(c, v) draws on 1080 px; v as kresleni.vec.nakresli makes it. Words: the record's slot texts (vec.sloty), the
kind's ui words, the title and the name. Re-exported by kresleni.vec.site.
"""
from kresleni import znaky as Z
from kresleni.platno import WHITE, mix
from kresleni.vec import sloty as S
from kresleni.vec.kus import STIN, avatar, hero, radky
from kresleni.zarizeni import phone

_RECENZE = r"recenz|nazor|zakaznik|koment|hodnoc|ohlas"
_SCHUZKA = r"schuzk|termin|udalost|rezerv|hovor|konzult|blok|polozk|radek|novy|navstev"
MISTA = {
    "mapy": (("nadpis", r"nadpis|titul|kategor|obor|hlavni"), ("hodiny", r"otevir|hodin|adres|cas|hvezd"),
             ("tlacitko", r"tlacit|button|objedn"), ("r1", _RECENZE, 1), ("r2", _RECENZE, 1)),
    "schuzky": (("nadpis", r"nadpis|titul|hlavni|kalendar"), ("stav", r"stav|potvrz|stitek|oznamen|upozorn"),
                ("s1", _SCHUZKA, 1), ("s2", _SCHUZKA, 1), ("s3", _SCHUZKA, 1)),
}


def slovo(v, slot, alt, maxw, size):
    """A pill's word: the record's slot text when it fits the pill on 1 line, else `alt` (an ui word)."""
    t = S.text(v, slot)
    return t if t and S.vejde(t, maxw - size * 1.9, size, 700, 1, 16) else alt


def mapy(c, v):
    x, y, w, h, top = phone(c, 290, 110, 500, 940)
    c.clip(x, y, w, h, 56)
    y += top
    c.rect(x, y, w, 250, Z.MAP_LAND)
    for i, k in enumerate((.2, .55, .8)):
        c.rect(x, y + 250 * k, w, 12, WHITE)
        c.rect(x + w * (.25 + i * .25), y, 12, 250, WHITE)
    c.icon("map-pin", x + w / 2 - 40, y + 70, 80, stroke=WHITE, sw=2, fill=c.p["fill"])
    y += 280
    avatar(c, x + 60, y + 26, 32, v)
    S.jmeno(c, x + 106, y + 10, w - 130, v, 26)
    b = S.titul(c, x + 26, y + 76, w - 52, v, 22, 2, nejmin=15, fill=c.p["ink"])
    for i in range(5):
        c.icon("star", x + 26 + i * 36, b + 10, 30, stroke=Z.STAR, sw=1.5, fill=Z.STAR)
    if S.ma(v):
        S.pis(c, x + 214, b + 2, w - 240, S.text(v, "hodiny"), 20, fill=c.p["muted"], lines=2, floor=18)
    by = b + 80
    hero(c)
    for i in range(4):
        c.circle(x + 70 + i * (w - 140) / 3, by, 34, c.p["fill"])
    hero(c, False)
    for i, ic in enumerate(("map-pin", "phone", "globe", "bookmark")):
        cx = x + 70 + i * (w - 140) / 3
        c.icon(ic, cx - 17, by - 17, 34, stroke=WHITE, sw=2.2)
    c.pill(x + 26, by + 60, slovo(v, "tlacitko", v["ui"][0], w - 52, 22), 22, fill=c.p["fill"], maxw=w - 52)
    for i in range(2):
        ry = by + 130 + i * 110
        c.circle(x + 50, ry + 20, 22, mix(c.p["fill"], WHITE, .55) if S.ma(v) else Z.FB_LINE)
        for k in range(5):
            c.icon("star", x + 86 + k * 22, ry + 4, 18, stroke=Z.STAR, sw=1.2, fill=Z.STAR)
        if S.ma(v):
            S.pis(c, x + 86, ry + 28, w - 120, S.text(v, ("r1", "r2")[i]), 20, lines=2, floor=18)
        else:
            radky(c, x + 86, ry + 36, w - 120, 2, 22)
    c.end()


def _toast(c, v, x, y, w):
    """The booking-confirmed notification over the calendar: a tick and the record's state text."""
    t = S.text(v, "stav")
    if not (t and S.vejde(t, w - 92, 21, 700, 2, 18)):
        return
    hh, _ = c.block(w - 92, t, 21, 700, 2, floor=18)
    c.rect(x, y - hh - 36, w, hh + 36, WHITE, r=18, stroke=mix(c.p["fill"], WHITE, .6), sw=2, extra=STIN)
    c.tick(x + 38, y - hh / 2 - 18, 18, Z.ONLINE)
    c.text(x + 72, y - hh - 18, w - 92, t, 21, 700, lines=2, floor=18)


def schuzky(c, v):
    x, y, w, h = 70, 150, 940, 780
    c.rect(x, y, w, h, WHITE, r=28, extra=STIN)
    c.pill(x + 30, y + 30, v["ui"][0], 22, fill=Z.CAL_BLUE)
    S.titul(c, x + 180, y + 30, w - 300, v, 30, 1, nejmin=18, fill=c.p["ink"])
    avatar(c, x + w - 60, y + 52, 28, v)
    S.jmeno(c, x + 180, y + 78, w - 300, v, 22)
    gx, gy, gw, gh = x + 90, y + 130, (w - 120) / 5, h - 160
    for i in range(5):
        c.rect(gx + i * gw, gy, 2, gh, Z.FB_LINE)
        if S.ma(v):
            c.circle(gx + i * gw + 30, gy - 15, 9, c.p["fill"] if i == 1 else c.p["tint"])
        else:
            c.skel(gx + i * gw + 20, gy - 34, gw * .4, 14)
    for r in range(9):
        c.rect(x + 30, gy + r * gh / 8, w - 60, 1.5, Z.FB_BAR)
    new = ((1, 1), (3, 2))  # this business's fresh bookings stand out in the way colour
    slot = {(1, 1): "s1", (3, 2): "s2", (0, 0): "s3"}
    for i, r in [(i, r) for i in range(5) for r in range(4) if (i * 3 + r) % 5 in (0, 2, 3) and (i, r) not in new] + list(new):
        if (i, r) == new[0]:
            hero(c)
        f = c.p["fill"] if (i, r) in new else Z.CAL_BLUE
        bx, by = gx + i * gw + 8, gy + 12 + r * gh / 4
        c.rect(bx, by, gw - 16, gh / 4 - 30, f, r=10)
        t = S.text(v, slot.get((i, r), ""))
        if t and S.vejde(t, gw - 40, 20, 700, 4, 16):
            c.text(bx + 14, by + 12, gw - 40, t, 20, 700, lines=4, on=f, floor=16)
        elif S.ma(v):
            c.icon("video" if (i, r) in new else "user", bx + 14, by + 14, 28, stroke=WHITE, sw=2.2)
        else:
            c.skel(gx + i * gw + 22, gy + 30 + r * gh / 4, gw * .55, 12, mix(f, WHITE, .55))
    hero(c, False)
    if S.ma(v):
        _toast(c, v, x + w - 420, y + h - 22, 390)
