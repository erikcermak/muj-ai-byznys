"""The short page's inline icons and its 2 outside buttons. Icons are lucide shapes as <path> elements only (kontrakt.json
allows svg > path): `ikona(name or markup)`; PLATFORMY[typ] = the places' icons (mista.TYPY; lucide 1.84 has no brand
marks, so the 5 networks are lucide's older outline glyphs, ISC like the rest). `skool(label)` and `volat(label)` build
the community and the free-call button; every button of the short page goes through them (ramec.pill = the check's door).
"""
import json
import re
from pathlib import Path

from .html import esc
from .odkazy import CALL, JOIN, JOIN_REL

_SVG = '<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="%s"/></svg>'
_LUCIDE = {k: v for p in sorted(Path(__file__).resolve().parent.parent.glob("ikony-lucide-*.json"))
           for k, v in json.loads(p.read_text(encoding="utf-8"))["icons"].items()}
_EL = re.compile(r"<(path|circle|rect|line)\b([^>]*?)/?>")
_AT = re.compile(r'([\w-]+)="([^"]*)"')


def _g(x):
    return "%g" % x


def _d(tag, a):
    """1 lucide element as path data (circle and rounded rect as arcs)."""
    n = lambda k, v=0.0: float(a.get(k, v))  # noqa: E731
    if tag == "path":
        return a["d"]
    if tag == "line":
        return "M%s %sL%s %s" % tuple(_g(n(k)) for k in ("x1", "y1", "x2", "y2"))
    if tag == "circle":
        cx, cy, r = n("cx"), n("cy"), n("r")
        return "M%s %sa%s %s 0 1 0 %s 0a%s %s 0 1 0 %s 0" % (_g(cx - r), _g(cy), _g(r), _g(r), _g(2 * r), _g(r), _g(r), _g(-2 * r))
    x, y, w, h = n("x"), n("y"), n("width"), n("height")
    r = min(n("rx", a.get("ry", 0)), w / 2, h / 2)
    if not r:
        return "M%s %sh%sv%sh%sz" % (_g(x), _g(y), _g(w), _g(h), _g(-w))
    arc = lambda dx, dy: "a%s %s 0 0 1 %s %s" % (_g(r), _g(r), _g(dx), _g(dy))  # noqa: E731
    return "M%s %sh%s%sv%s%sh%s%sv%s%sz" % (_g(x + r), _g(y), _g(w - 2 * r), arc(r, r), _g(h - 2 * r), arc(-r, r),
                                           _g(2 * r - w), arc(-r, -r), _g(2 * r - h), arc(r, -r))


def ikona(markup):
    """Lucide svg body markup (or a lucide name) -> 1 inline svg, each shape its own path."""
    body = _LUCIDE.get(markup, markup)
    paths = '"/><path d="'.join(_d(t, dict(_AT.findall(a))) for t, a in _EL.findall(body))  # 1 path each: relative „m“ stays put
    return _SVG % paths


PLATFORMY = {
    "instagram": ikona('<rect width="20" height="20" x="2" y="2" rx="5"/><path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"/><path d="M17.5 6.5h.01"/>'),
    "linkedin": ikona('<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-7a6 6 0 0 1 6-6z"/><rect width="4" height="12" x="2" y="9"/><circle cx="4" cy="4" r="2"/>'),
    "facebook": ikona('<path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/>'),
    "youtube": ikona('<path d="M2.5 17a24.12 24.12 0 0 1 0-10 2 2 0 0 1 1.4-1.4 49.56 49.56 0 0 1 16.2 0A2 2 0 0 1 21.5 7a24.12 24.12 0 0 1 0 10 2 2 0 0 1-1.4 1.4 49.55 49.55 0 0 1-16.2 0A2 2 0 0 1 2.5 17"/><path d="m10 15 5-3-5-3z"/>'),
    "tiktok": ikona('<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>'),
    "portal": ikona("search"), "adresar": ikona("book-open"), "trziste": ikona("store"), "skupina": ikona("users"),
    "web": ikona("globe"), "akce": ikona("calendar")}
ZPET = ikona('<path d="M15 5l-7 7 7 7"/>')
DAL = ikona('<path d="M9 5l7 7-7 7"/>')
CHEV = ikona('<path d="M6 9l6 6 6-6"/>').replace('class="ico"', 'class="chev"')
KALENDAR = ikona("calendar")


def _tlacitko(cls, href, inner):
    return '<a class="pill %s" href="%s" target="_blank" rel="%s">%s</a>' % (cls, esc(href), JOIN_REL, inner)


def skool(label, cls="b1"):
    """The community button with the Skool icon (the icon is css, kratce-zaklad.css .si, so the file holds it once)."""
    return _tlacitko(cls, JOIN, '<span class="si" aria-hidden="true"></span>' + esc(label))


def volat(label, cls="b2"):
    """The free-call button with the calendar icon."""
    return _tlacitko(cls, CALL, KALENDAR + esc(label))
