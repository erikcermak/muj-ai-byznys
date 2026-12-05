"""Kinds seen on a platform: video (a watch-page card), reklama (a FB feed ad, every 2nd an IG one), posts (a profile
grid on a phone); mapy and schuzky live in kresleni.vec.lokal and are re-exported here. drawer(c, v) draws on 1080 px;
v as kresleni.vec.nakresli makes it. Words: the record's slot texts (vec.sloty), the ui words, the title and the name.
"""
from kresleni import znaky as Z
from kresleni.platno import WHITE, fit, mix, width
from kresleni.vec import lokal
from kresleni.vec import sloty as S
from kresleni.vec.kus import STIN, avatar, hero, obrazek
from kresleni.vec.lokal import mapy, schuzky, slovo  # noqa: F401  drawers of KRESBY
from kresleni.zarizeni import phone

_POST = r"prispev|post|dlazdic|obrazk|foto|reel"
MISTA = dict(lokal.MISTA, **{
    "video": (("nadpis", r"nadpis|titul|nazev|hlavni"), ("napis", r"napis|nahled|miniatur|thumbnail|obrazk"),
              ("kanal", r"kanal|jmen|firm|autor"), ("popis", r"popis|text|podtit|perex|obsah", 1),
              ("delka", r"delk|minut|cas|stopaz")),
    "reklama": (("cta", r"pod obrazk|odkaz|lista|cta"), ("nadpis", r"nadpis|titul|hlavni|slogan"),
                ("text", r"text|popis|prispev|obsah|telo", 1), ("tlacitko", r"tlacit|button"),
                ("reakce", r"reakc|lajk|komentar|sdilen|pocet")),
    "posts": (("nadpis", r"nadpis|titul|hlavni"), ("bio", r"bio|popis|profil|o nas|perex"), ("tlacitko", r"tlacit|button"),
              ("p1", _POST, 1), ("p2", _POST, 1), ("p3", _POST, 1)),
})


class _Bez:
    """The canvas without placeholder bars: platform signs (kresleni.znaky) drawn for a way with a record."""

    def __init__(self, c):
        self.c = c

    def __getattr__(self, k):
        return getattr(self.c, k)

    def skel(self, *a, **k):
        pass


def _doba(c, v, right, bottom):
    """The duration badge of a way with a record: its length text, else a small white play sign."""
    t = S.text(v, "delka")
    t = t if t and S.vejde(t, 260, 20, 700, 1, 18) else None
    s, ls = fit(t or "", 260, 20, 700, 1, 18)
    w = width(ls[0], s, 700) + 30 if t else 60
    c.rect(right - w, bottom - 40, w, 40, Z.YT_BADGE, r=8)
    if t:
        c.text(right - w + 15, bottom - 31, w - 28, t, 20, 700, lines=1, on=Z.YT_BADGE, floor=18)
    else:
        c.path("M%.1f %.1fl16 10l-16 10Z" % (right - 38, bottom - 30), fill=WHITE)


def _napis(c, v, x, y):
    """The thumbnail's big caption on an accent block; -> True when drawn."""
    t = S.text(v, "napis")
    if not (t and S.vejde(t, 330, 38, 700, 2, 22)):
        return False
    s, ls = fit(t, 330, 38, 700, 2, 22)
    hh, _ = c.block(330, t, 38, 700, 2, floor=22)
    c.rect(x, y, max(width(r, s, 700) for r in ls) + 40, hh + 26, c.p["fill"], r=14)
    c.text(x + 20, y + 13, 330, t, 38, 700, lines=2, on=c.p["fill"], floor=22)
    return True


def video(c, v):
    c.rect(50, 150, 980, 790, WHITE, r=36, extra=STIN)
    x, y, w, h = 80, 180, 920, 517.5
    obrazek(c, x, y, w, h, v, 20, False if S.ma(v) and S.text(v, "napis") else .17)
    c.clip(x, y, w, h, 20)
    if S.ma(v):
        _doba(c, v, x + w - 18, y + h - 26)
    else:
        Z.doba(c, x + w - 18, y + h - 26)
    Z.postup(c, x, y + h - 8, w)
    c.end()
    if S.ma(v):
        _napis(c, v, x + 30, y + 30)
    hero(c)
    Z.play(c, 540, y + h / 2 - 10, 124)
    hero(c, False)
    avatar(c, 128, 768, 44, v)
    S.titul(c, 196, 724, 800, v, 40, 2, nejmin=24)
    pill = Z.odebirat(c, 1000, 832, v["ui"][0])
    if S.jmeno(c, 196, 846, 790 - pill, v, 26, c.p["muted"]) == 196:
        S.pis(c, 196, 846, 790 - pill, S.text(v, "kanal"), 26, 700, c.p["muted"], floor=20)
    if S.ma(v):
        S.pis(c, 196, 886, 790, S.text(v, "popis"), 20, fill=c.p["muted"], lines=2, floor=18)


def reklama(c, v):
    ig = v["n"] % 2 == 1
    x, y, w = 330, 160, 420
    c.circle(232, 720, 62, Z.HEART if ig else Z.FB_BLUE)
    c.icon("heart" if ig else "thumbs-up", 200, 688, 64, stroke=WHITE, sw=2.4, fill=WHITE if ig else "none")
    c.circle(860, 330, 46, Z.HEART)
    c.icon("heart", 836, 307, 48, stroke=WHITE, sw=2.4, fill=WHITE)
    c.rect(x, y, w, 800, WHITE, r=22, extra=STIN)
    if ig:
        Z.ig_kruh(c, x + 46, y + 46, 30)
        avatar(c, x + 46, y + 46, 24, v)
    else:
        avatar(c, x + 46, y + 46, 28, v)
    S.jmeno(c, x + 88, y + 18, 230, v, 24)
    Z.hlava(c, x + 88, y + 52, 230, v["ui"][0], ig)
    c.icon("ellipsis", x + w - 52, y + 30, 32, stroke=Z.FB_GREY, sw=2.4)
    my, mh = y + 92, w * 5 / 4
    t = S.text(v, "text")
    if t and S.vejde(t, w - 48, 20, 400, 2, 18):
        my, mh = c.text(x + 24, my, w - 48, t, 20, lines=2, floor=18) + 12, w
    nad = S.text(v, "nadpis") if S.ma(v) and not v["title"] else None
    nad = v["title"] or (nad if nad and S.vejde(nad, w - 56, 34, 700, 3, 16) else None)
    hero(c)
    obrazek(c, x, my, w, mh, v, ikona=not nad and .5)
    hero(c, False)
    if nad:
        c.rect(x, my, w, 190, c.p["fill"])
        S.titul(c, x + 28, my + 26, w - 56, v, 34, 3, on=c.p["fill"], nejmin=20)
        c.circle(x + w / 2, my + 330, 80, WHITE)
        c.icon(v["ikona"], x + w / 2 - 50, my + 280, 100, sw=2)
    cc = _Bez(c) if S.ma(v) else c
    bt = slovo(v, "tlacitko", v["ui"][1], w * .5, 20)
    s, ls = fit(bt, w * .5 - 38, 20, 700, 1)
    ct = S.text(v, "cta")
    ct = ct if ct and S.vejde(ct, w - width(ls[0], s, 700) - 102, 26, 700, 2, 18) else None
    b = Z.cta(cc, x, my + mh, w, bt, ct)
    Z.reakce(cc, x + 26, b + 40, w - 52, ig)
    if S.ma(v) and not ig:
        S.pis(c, x + 62, b + 2, w - 120, S.text(v, "reakce"), 18, fill=Z.FB_GREY, floor=16)
    elif S.ma(v) and b + 114 <= y + 800:
        S.pis(c, x + 26, b + 92, w - 52, S.text(v, "reakce"), 18, 700, floor=16)


def posts(c, v):
    c.circle(860, 300, 54, Z.HEART)
    c.icon("heart", 832, 273, 56, stroke=WHITE, sw=2.4, fill=WHITE)
    c.circle(214, 520, 48, c.p["fill"])
    c.icon("message-circle", 190, 496, 48, stroke=WHITE, sw=2.4)
    x, y, w, h, top = phone(c, 290, 110, 500, 940)
    c.clip(x, y, w, h, 56)
    y += top
    Z.ig_kruh(c, x + 78, y + 70, 58)
    avatar(c, x + 78, y + 70, 49, v)
    for i in range(3):
        cx = x + 200 + i * 86
        if S.ma(v):
            c.icon(("layout-grid", "users", "heart")[i], cx + 4, y + 50, 38, stroke=c.p["muted"], sw=2.2)
        else:
            c.skel(cx, y + 46, 46, 18, Z.FB_LINE)
            c.skel(cx - 8, y + 80, 62, 12, mix(Z.FB_LINE, WHITE, .4))
    S.jmeno(c, x + 26, y + 146, w - 52, v, 24)
    b = S.titul(c, x + 26, y + 184, w - 52, v, 22, 2, nejmin=15, fill=c.p["ink"])
    if S.ma(v):
        b = S.pis(c, x + 26, b + 2, w - 52, S.text(v, "bio"), 20, fill=c.p["muted"], lines=2, floor=18)
    c.pill(x + w / 2, b + 10, slovo(v, "tlacitko", v["ui"][0], w - 52, 22), 22, fill=Z.FB_BLUE, anchor="middle", maxw=w - 52)
    gy, tw = b + 80, (w - 4) / 3
    th = tw * 5 / 4
    texty = {2: S.text(v, "p1"), 3: S.text(v, "p2"), 5: S.text(v, "p3")}
    hero(c)
    for i in (1, 2, 3, 4, 5, 0, 6, 7, 8):
        tx, ty = x + (i % 3) * (tw + 2), gy + (i // 3) * (th + 2)
        t = texty.get(i)
        t = t if t and S.vejde(t, tw - 28, 22, 700, 4, 16) else None
        if i == 0:
            obrazek(c, tx, ty, tw, th, v)
        elif t:
            c.rect(tx, ty, tw, th, c.p["fill"])
            c.text(tx + 14, ty + 18, tw - 28, t, 22, 700, lines=4, on=c.p["fill"], floor=16)
        else:
            c.rect(tx, ty, tw, th, mix(c.p["fill"], WHITE, (.15, .55, .8, .35, .65, .25, .7, .45)[i - 1]))
            if i in (4, 8):
                c.icon(v["ikona"], tx + tw / 2 - 30, ty + th / 2 - 30, 60, stroke=WHITE, sw=2.4)
        if i == 0:
            hero(c, False)
    c.end()
