"""Platform signs of the drawn pictures and their colours, in 1 place: the red round play, the duration badge, the
progress line, the subscribe pill, the feed header, the call-to-action bar, the reaction rows and the unread dot.

Platform marks keep their own colours and are never brand-recoloured (`BARVY` is the exempt set of the report-colour
rule). No wordmarks and no logos: a generic red ROUND play, never the rounded-rectangle logo. Every text on a mark
goes through Platno, so it passes 4.5:1. Words come only from obrazky_druh.ui(kind, lang).
"""
from kresleni.platno import WHITE

YT_RED, YT_PILL, YT_TRACK, YT_BADGE, YT_GREY = "#FF0000", "#CC0000", "#D9D9D9", "#4D4D4D", "#F2F2F2"
FB_BLUE, FB_BAR, FB_GREY, FB_LINE = "#0866FF", "#F0F2F5", "#65676B", "#CED0D4"
IG = ("#FEDA75", "#FA7E1E", "#D62976", "#962FBF", "#4F5BD5")
UNREAD, ONLINE, HEART = "#1A73E8", "#31A24C", "#FF3040"
STAR, MAP_LAND, CAL_BLUE = "#FBBC04", "#E8EAED", "#3F6FD8"  # a maps profile's stars and map, a web calendar's blocks
BARVY = {x.lower() for x in (YT_RED, YT_PILL, YT_TRACK, YT_BADGE, YT_GREY, FB_BLUE, FB_BAR, FB_GREY, FB_LINE, UNREAD, ONLINE,
                             HEART, STAR, MAP_LAND, CAL_BLUE) + IG}


def play(c, cx, cy, r):
    """The red round play: a red disc, a white triangle."""
    c.circle(cx, cy, r, YT_RED)
    c.path("M%.1f %.1fL%.1f %.1fL%.1f %.1fZ" % (cx - r * .3, cy - r * .42, cx + r * .48, cy, cx - r * .3, cy + r * .42), fill=WHITE)


def doba(c, right, bottom, s=1):
    """The grey duration badge of a thumbnail, without digits: 2 short white marks."""
    w, h = 96 * s, 40 * s
    c.rect(right - w, bottom - h, w, h, YT_BADGE, r=8 * s)
    for i, k in enumerate((.3, .22)):
        c.rect(right - w + 16 * s + i * 42 * s, bottom - h / 2 - 4 * s, w * k, 8 * s, WHITE, r=4 * s)


def postup(c, x, y, w, podil=.38, h=8):
    """The red progress line under a thumbnail."""
    c.rect(x, y, w, h, YT_TRACK)
    c.rect(x, y, w * podil, h, YT_RED)
    c.circle(x + w * podil, y + h / 2, h * 1.4, YT_RED)


def odebirat(c, right, y, slovo, size=26):
    """The subscribe pill, right-aligned at `right`; -> its width."""
    return c.pill(right, y, slovo, size, fill=YT_PILL, anchor="end")[0]


def ig_kruh(c, cx, cy, r):
    """The story ring of an IG avatar: wedges in the 5 IG colours (no gradient, so the PDF rasteriser draws it too)."""
    import math
    n = len(IG)
    for i, col in enumerate(IG):  # yellow at the bottom left, purple at the top right
        a0, a1 = math.radians(135 - 360 * i / n), math.radians(135 - 360 * (i + 1) / n)
        p = lambda a: (cx + r * math.cos(a), cy + r * math.sin(a))  # noqa: E731
        (x0, y0), (x1, y1) = p(-a0), p(-a1)
        c.path("M%g %gL%g %gA%g %g 0 0 1 %g %gZ" % (cx, cy, x0, y0, r, r, x1, y1), fill=col)
    c.circle(cx, cy, r * .86, WHITE)


def hlava(c, x, y, w, sponzor, ig=False):
    """The 2nd line of a feed header: the sponsored word and a small globe (FB) or nothing more (IG)."""
    c.text(x, y, w - 40, sponzor, 22, fill=FB_GREY, lines=1)
    if not ig:
        c.icon("globe", x + w - 30, y + 2, 22, stroke=FB_GREY, sw=2.4)


def cta(c, x, y, w, slovo, nadpis=None):
    """The grey call-to-action bar of an ad: a headline (or 2 bars) left, the grey button right; -> its bottom."""
    h = 104
    c.rect(x, y, w, h, FB_BAR)
    bw = c.pill(x + w - 20, y + 28, slovo, 20, fill=FB_GREY, anchor="end", maxw=w * .5)[0]
    if nadpis:
        c.text(x + 22, y + 24, w - bw - 64, nadpis, 26, 700, lines=2, lh=1.1, floor=15)
    else:
        c.skel(x + 22, y + 34, (w - bw) * .5, 14, FB_LINE)
        c.skel(x + 22, y + 62, (w - bw) * .35, 12, FB_LINE)
    return y + h


def reakce(c, x, y, w, ig=False):
    """The reaction row: like, comment, share (FB) or heart, comment, send and bookmark (IG)."""
    if ig:
        for i, (ic, col) in enumerate((("heart", HEART), ("message-circle", "#262626"), ("send", "#262626"))):
            c.icon(ic, x + i * 62, y, 40, stroke=col, sw=2.2, fill=HEART if not i else "none")
        c.icon("bookmark", x + w - 44, y, 40, stroke="#262626", sw=2.2)
        return
    c.circle(x + 14, y - 26, 14, FB_BLUE)
    c.icon("thumbs-up", x + 6, y - 34, 16, stroke=WHITE, sw=2.6)
    c.skel(x + 36, y - 32, 60, 12, FB_LINE)
    c.rect(x, y - 6, w, 2, FB_LINE)
    for i, ic in enumerate(("thumbs-up", "message-circle", "share-2")):
        c.icon(ic, x + w * (i * 2 + 1) / 6 - 17, y + 10, 34, stroke=FB_GREY, sw=2.2)


def neprecteno(c, cx, cy, r=9):
    """The blue unread dot of an inbox row."""
    c.circle(cx, cy, r, UNREAD)
