"""Kinds that talk or work for the client: chat (the client's own website with the chat widget open), hlas (a phone in
the middle of a call answered by AI: handset, sound wave, transcript, a done card), agent (an incoming e-mail with its
attachment ➜ arrow ➜ the filled record with a tick). drawer(c, v) draws on 1080 px; v as kresleni.vec.nakresli makes it.
Words: the record's slot texts (vec.sloty), else the kind's ui words, the title and the name; never a timer or a number.
"""
import math

from kresleni import znaky as Z
from kresleni.platno import WHITE, fit, mix, width
from kresleni.vec import sloty as S
from kresleni.vec.kus import SEDA, SEDA2, STIN, avatar, hero, obrazek, tmavsi
from kresleni.zarizeni import laptop, phone

_RIKA = r"prepis|volajic|asistent|dotaz|odpov|otazk|bublin|rik|zakazn|klient|host|obcan|bot"
_PTA = r"volajic|dotaz|otazk|zakazn|klient|host|obcan|navstev|uzivatel|pta"
MISTA = {
    "hlas": (("hovor", r"radek hovor|hovor nahor|stav|zahlav|hlavick"), ("p1", _RIKA, 1), ("p2", _RIKA, 1), ("p3", _RIKA, 1),
             ("hotovo", r"stitek|fajfk|label"), ("shrnuti", r"shrnut|souhrn|vysled|zapsan|karta|vyrizen|hotov|poznamk", 1),
             ("firma", r"firm|urad|nazev|jmen|kdo|komu|hovor")),
    "agent": (("predmet", r"predmet|subjekt"), ("zaznam", r"nadpis|hlavick|zahlav"), ("hotovo", r"hotov|stav|fajfk|stitek|vyrizen"),
              ("priloha", r"prilo|pdf|soubor|dokument"), ("zprava", r"text|telo|obsah|zprav|e-?mail|pozadav", 1),
              ("pole1", r"pole|polozk|radek|udaj|zaznam|hodnot|objedn|faktur|zakazk|castk|termin|datum|adres|mnozstv|zbozi|naklad", 1),
              ("pole2", r"pole|polozk|radek|udaj|zaznam|hodnot|objedn|faktur|zakazk|castk|termin|datum|adres|mnozstv|zbozi|naklad", 1),
              ("pole3", r"pole|polozk|radek|udaj|zaznam|hodnot|objedn|faktur|zakazk|castk|termin|datum|adres|mnozstv|zbozi|naklad", 1)),
    "chat": (("nadpis", r"nadpis|hero|titul|hlavni|slogan"), ("tlacitko", r"tlacit|button"), ("hlavicka", r"hlavick|zahlav|okn|widget"),
             ("o1", r"bot|asistent|odpov|chatbot|ai\b", 1), ("d1", _PTA, 1), ("o2", r"bot|asistent|odpov|chatbot|ai\b", 1),
             ("web", r"web|strank|nazev|menu|logo|firm|obec|urad")),
}


def _bublina(c, x, y, w, t, prava, maxy, size=22):
    """1 chat bubble, right = the business's in the accent; -> its bottom y, or y when it would pass maxy (not drawn)."""
    s, ls = fit(t, w - 44, size, 400, 4, 15)
    bw, bh = max(width(l, s) for l in ls) + 46, s * .92 + (len(ls) - 1) * s * 1.24 + s * .3 + 30
    if y + bh > maxy or len(ls) > 4 or bw > w + 2.5:
        return y
    bx = x + w - bw if prava else x
    f = c.p["fill"] if prava else c.p["tint"]
    c.rect(bx, y, bw, bh, f, r=min(26, bh / 2))
    c.text(bx + 23, y + 15, bw - 44, t, s, lines=4, on=f if prava else None, floor=15)
    return y + bh


def _tecky(c, x, y, prava=False, w=0):
    bx = x + w - 112 if prava else x
    f = c.p["fill"] if prava else c.p["tint"]
    c.rect(bx, y, 112, 56, f, r=28)
    for i in range(3):
        c.circle(bx + 32 + i * 24, y + 28, 7, mix(f, WHITE, .45) if prava else mix(c.p["fill"], WHITE, .25 + i * .2))
    return y + 56


def _napis(c, x, y, w, v, slot, alt, size, weight=700, on=None, anchor="start", lines=2, fill=None):
    """The slot's text when it fits, else `alt` (an ui word, the title or the name); nothing without both."""
    t = S.text(v, slot)
    t = t if t and S.vejde(t, w, size, weight, lines) else alt
    return c.text(x, y, w, t, size, weight, fill, anchor, lines, on=on, floor=15) if t else y


def _vedle(c, x, y, w, v, size, t=None):
    """The header beside an avatar that already shows the logo sign: the record's text or the name in words."""
    t = t or v["name"]
    if t and S.vejde(t, w, size, 700):
        c.text(x, y, w, t, size, 700, lines=1)
    elif not t:
        S.jmeno(c, x, y, w, v, size)


def hlas(c, v):
    f = c.p["fill"]
    x, y, w, h, top = phone(c, 300, 96, 480, 950)
    c.clip(x, y, w, h, 56)
    c.rect(x, y, w, 560 - y, f)
    _napis(c, 540, 186, w - 60, v, "hovor", v["ui"][0], 24, 400, on=f, anchor="middle", lines=1)
    avatar(c, 540, 290, 58, v, tmavsi(f, .18))
    c.circle(540, 290, 66, "none", stroke=mix(f, WHITE, .5), sw=4)
    _napis(c, 540, 366, w - 60, v, "firma", v["name"], 30, on=f, anchor="middle")
    hero(c)
    for i in range(24):
        a = abs(math.sin(i * .55) * math.cos(i * .21)) * .85 + .15
        c.rect(334 + i * 17.5, 485 - 42 * a, 9, 84 * a, mix(f, WHITE, .75 if i % 3 else .95), r=4.5)
    hero(c, False)
    py, bw = 584, w - 52
    tx = [S.text(v, k) for k in ("p1", "p2", "p3")]
    if any(tx):
        for i, t in enumerate(x for x in tx if x):
            py = _bublina(c, x + 26, py, bw, t, i % 2 == 1, 860) + 14
    else:
        py = _tecky(c, x + 26, py) + 14
        _tecky(c, x + 26, py, True, bw)
    cy = 880
    c.rect(x + 20, cy, w - 40, 124, WHITE, r=24, stroke=SEDA, sw=2)
    c.tick(x + 72, cy + 62, 30, Z.ONLINE)
    b = _napis(c, x + 118, cy + 16, w - 160, v, "hotovo", v["ui"][1], 26, lines=1)
    _napis(c, x + 118, b + 4, w - 160, v, "shrnuti", v["title"], 20, 400, lines=2, fill=c.p["muted"])
    c.end()
    hero(c)
    c.circle(846, 262, 80, f, stroke=WHITE, sw=8)
    hero(c, False)
    c.icon("phone", 806, 222, 80, stroke=WHITE, sw=2.2)


def _pole(c, x, y, w, v, slot):
    c.rect(x, y, w, 62, c.p["soft"], r=14, stroke=c.p["tint"], sw=2)
    t = S.text(v, slot)
    if t:
        S.pis(c, x + 18, y + 17, w - 74, t, 22, floor=14)
    elif not S.ma(v):
        c.skel(x + 18, y + 25, w * .5, 12)
    c.tick(x + w - 30, y + 31, 15, Z.ONLINE)


def agent(c, v):
    f = c.p["fill"]
    x, y, w, h = 60, 170, 960, 740
    c.rect(x, y, w, h, WHITE, r=30, extra=STIN)
    avatar(c, x + 56, y + 46, 26, v)
    _vedle(c, x + 96, y + 30, 360, v, 26)
    c.rect(x, y + 92, w, 2, SEDA2)
    ex, ey, ew = x + 36, y + 128, 330
    c.rect(ex, ey, ew, 520, WHITE, r=20, stroke=SEDA, sw=2)
    c.circle(ex + 44, ey + 44, 26, c.p["tint"])
    c.icon("mail", ex + 30, ey + 30, 28, stroke=f, sw=2.2)
    c.circle(ex + ew - 34, ey + 44, 9, Z.UNREAD)
    b = _napis(c, ex + 24, ey + 90, ew - 48, v, "predmet", v["title"], 26, lines=3)
    if S.text(v, "zprava"):
        S.pis(c, ex + 24, b + 14, ew - 48, S.text(v, "zprava"), 21, fill=c.p["muted"], lines=5)
    elif not S.ma(v):
        S.kus.radky(c, ex + 24, b + 22, ew - 48, 4, 30, 12)
    ay = ey + 410
    c.rect(ex + 24, ay, ew - 48, 84, c.p["soft"], r=16, stroke=c.p["tint"], sw=2)
    c.rect(ex + 42, ay + 14, 44, 56, WHITE, r=6, stroke=f, sw=3)
    c.rect(ex + 42, ay + 48, 44, 22, f, r=4)
    if S.text(v, "priloha"):
        S.pis(c, ex + 102, ay + 14, ew - 186, S.text(v, "priloha"), 19, 700, lines=2, floor=13)
    rx, rw = x + 600, 324
    hero(c)
    c.rect(rx, ey, rw, 84, f, r=20)
    c.rect(rx, ey + 50, rw, 34, f)
    c.circle(540, 470, 62, f)
    hero(c, False)
    c.path("M%d %dL%d %d" % (ex + ew + 16, 470, 476, 470), stroke=mix(f, WHITE, .45), sw=10)
    c.path("M604 470L%d 470M%d 444L%d 470L%d 496" % (rx - 22, rx - 44, rx - 18, rx - 44), stroke=f, sw=12)
    c.icon("bot", 510, 440, 60, stroke=WHITE, sw=2.2)
    _napis(c, rx + 24, ey + 24, rw - 48, v, "zaznam", v["ui"][0], 28, on=f, lines=1)
    c.rect(rx, ey + 84, rw, 436, WHITE, stroke=SEDA, sw=2)
    for i, k in enumerate(("pole1", "pole2", "pole3", "")):
        _pole(c, rx + 24, ey + 112 + i * 82, rw - 48, v, k)
    c.tick(rx + 46, ey + 474, 22, Z.ONLINE)
    _napis(c, rx + 82, ey + 458, rw - 100, v, "hotovo", v["ui"][1], 26, lines=1)


def chat(c, v):
    f = c.p["fill"]
    x, y, w, h, _ = laptop(c, 20, 150, 1040, 770)
    c.clip(x, y, w, h, 6)
    avatar(c, x + 46, y + 38, 22, v)
    _vedle(c, x + 80, y + 24, 330, v, 24, S.text(v, "web"))
    c.path("".join("M%.1f %.1fh30" % (x + w - 62, y + 26 + i * 11) for i in range(3)), stroke=c.p["ink"], sw=3.4)
    hy = y + 80
    hero(c)
    c.rect(x, hy, w, 330, f)
    hero(c, False)
    b = S.titul(c, x + 40, hy + 40, 430, v, 44, 3, on=f, nejmin=20)
    if S.text(v, "tlacitko"):
        c.pill(x + 40, max(b + 24, hy + 236), S.text(v, "tlacitko"), 22, fill=tmavsi(f, .25), maxw=420)
    else:
        c.rect(x + 40, max(b + 24, hy + 236), 150, 52, WHITE, r=26)
        c.icon("arrow-right", x + 98, max(b + 24, hy + 236) + 10, 32, stroke=f, sw=2.6)
    for i in range(3):
        obrazek(c, x + 40 + i * 168, hy + 360, 150, 130, v, 14, .5 if i == 1 else False)
    wx, wy, ww, wh = x + w - 390, y + 96, 360, h - 120
    c.rect(wx, wy, ww, wh, WHITE, r=26, extra=STIN)
    c.clip(wx, wy, ww, wh, 26)
    c.rect(wx, wy, ww, 86, f)
    c.end()
    c.circle(wx + 46, wy + 43, 26, WHITE)
    c.icon("bot", wx + 30, wy + 27, 32, stroke=f, sw=2.2)
    c.circle(wx + 66, wy + 62, 8, Z.ONLINE, stroke=WHITE, sw=3)
    _napis(c, wx + 86, wy + 28, ww - 110, v, "hlavicka", None, 22, on=f, lines=1)
    by, iw = wy + 108, ww - 40
    sl = [(k, S.text(v, k)) for k in ("o1", "d1", "o2") if S.text(v, k)]
    sl = sl[1::-1] if [k for k, _ in sl] == ["o1", "d1"] else sl  # 1 question + 1 answer: the guest asks first
    if sl:
        for k, t in sl:
            by = _bublina(c, wx + 20, by, iw, t, k == "d1", wy + wh - 96, 21) + 14
    else:
        if v["title"]:
            by = _bublina(c, wx + 20, by, iw, v["title"], False, wy + wh - 96, 21) + 14
        _tecky(c, wx + 20, by, True, iw)
    iy = wy + wh - 76
    c.rect(wx + 16, iy, ww - 96, 56, Z.YT_GREY, r=28)
    c.text(wx + 40, iy + 16, ww - 150, v["ui"][0], 21, fill=c.p["muted"], lines=1, floor=14)
    c.circle(wx + ww - 46, iy + 28, 28, f)
    c.icon("send", wx + ww - 62, iy + 12, 32, stroke=WHITE, sw=2.4)
    c.end()
