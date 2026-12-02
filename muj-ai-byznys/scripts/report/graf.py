"""THE money chart (owner ruling 12, look of V8-casopis-v3): money in the pocket month by month, red below 0, green
above, 1 marked point where it comes back. Used by the full report and the short version alike.

graf(d) -> Graf(html, popis, veta) | None, d = kontrola/penize.py penize() dict; None when it holds no months.
- html: <div class="graf"> with an aria-hidden inline SVG (no script, no style=, no id, no clipPath) + <p class="sr">.
- popis: the same numbers as plain sentences (screen readers, print, PDF); veta: the one sentence about when.
Invariants: every number is the calculator's (running total of prijem − vydaje, rounded to whole units); the return
month is penize()'s `navrat`, never recounted; no calendar dates. Styling lives in graf.css (classes gf-*).
"""
from fractions import Fraction
from html import escape
from typing import NamedTuple

from .dlazdice import v_mesici
from .graf_stitky import H, W, _box, _castka, _cbox, _clear, _hit, _inside, _place, _poradi, _samples, _text, _w
from .verze import kontrola

X0, X1, TOP, BOT = 30, 372, 38, 270
MON, CRS = 16, 17  # font sizes of month labels and the crossing label (graf.css)
NBSP = " "


class Graf(NamedTuple):
    html: str
    popis: str
    veta: str


def _cele(x):
    """Whole units, half away from zero."""
    return int((abs(x) * 2 + 1) // 2) * (-1 if x < 0 else 1)


def _dot(cls, x, y, r):
    return '<path class="%s" d="M%.1f,%.1fa%s,%s 0 1,0 %s,0a%s,%s 0 1,0 -%s,0Z"/>' % (cls, x - r, y, r, r, 2 * r, r, r, 2 * r)


def _cesta(segs):
    return "".join("M%.1f,%.1fL%.1f,%.1f" % (a + b) for a, b in segs)


def _vety(bal, navrat, prvni, mena):
    """(popis lines, veta): plain Czech, the calculator's months only."""
    lines = []
    for n, v in enumerate(bal[1:], 1):
        amount = _castka(abs(v), mena, NBSP, False)
        lines.append("Po %d. měsíci %s." % (n, "jsi %s v mínusu" % amount if v < 0 else "máš v kapse %s" % amount
                                           if v > 0 else "jsi na nule"))
    last = len(bal) - 1
    back = _navrat(bal, navrat)
    if back:
        veta = "Peníze se ti vrátí %s." % v_mesici(back)
    elif min(bal) >= 0:
        veta = ("V mínusu nebudeš, první peníze ti přijdou %s." % v_mesici(prvni["n"]) if prvni
                else "S těmihle čísly ti zatím žádné peníze nepřijdou.")
    else:
        end = _castka(abs(bal[-1]), mena, NBSP, False)
        veta = ("Po %d. měsíci máš v kapse %s." % (last, end) if bal[-1] >= 0 else  # dipped after an early return
                "Po %d. měsíci jsi %s%s v mínusu." % (last, "pořád " if max(bal[1:]) <= 0 else "", end))
        if navrat and navrat["n"] > last:
            veta += " Peníze se ti vrátí až %s." % v_mesici(navrat["n"])
        elif not navrat:
            kontrola()
            from penize import HORIZONT  # noqa: E402
            veta += (" S těmihle čísly se ti vložené peníze nevrátí ani za %d měsíců. Pomůže víc hodin týdně nebo "
                     "dražší způsob výdělku." % HORIZONT)
        veta = veta.strip()
    return lines + ([veta] if veta else []), veta


def _navrat(bal, navrat):
    """The marked month: penize()'s navrat when the chart shows it and climbs out of the minus there."""
    if not navrat or navrat["n"] > len(bal) - 1:
        return None
    n = navrat["n"]
    return n if bal[n - 1] < 0 <= bal[n] else None


def graf(d):
    """THE money chart of 1 plan from penize()'s dict; None when the calculator gave nothing to draw."""
    if not d or not d.get("mesice"):
        return None
    mena = d.get("mena") or ""
    bal, run = [0], Fraction(0)
    for m in d["mesice"]:
        run += Fraction(str(m["prijem"])) - Fraction(str(m["vydaje"]))
        bal.append(_cele(run))
    lines, veta = _vety(bal, d.get("navrat"), d.get("prvni_penize"), mena)
    back = _navrat(bal, d.get("navrat"))
    svg = _svg(bal, back, mena)
    popis = " ".join(lines)
    html = '<div class="graf">%s<p class="sr">%s</p></div>' % (svg, escape(popis))
    return Graf(html, popis, veta)


def _svg(bal, back, mena):
    n = len(bal) - 1
    lo_v, hi_v = min(bal), max(bal)
    span = (hi_v - lo_v) or 1
    # room under a minus low for its amount
    lo, hi = min(lo_v - (0.34 if lo_v < 0 else 0) * span, -0.25 * span), max(hi_v + 0.12 * span, 0.25 * span)
    if back:  # room above 0 for the 3-line crossing label
        hi = max(hi, -1.2 * lo)
    X = lambda i: X0 + (X1 - X0) * i / n  # noqa: E731
    Y = lambda v: TOP + (hi - v) * (BOT - TOP) / (hi - lo)  # noqa: E731
    z = Y(0)
    pts = [(X(i), Y(v)) for i, v in enumerate(bal)]
    # the line cut at every zero crossing, so each piece has 1 sign (no clipPath: the page allowlist has none)
    cut = [(pts[0], bal[0])]
    for i in range(1, len(bal)):
        a, b = bal[i - 1], bal[i]
        if (a < 0 < b) or (b < 0 < a):
            t = a / (a - b)
            cut.append(((pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t, z), 0))
        cut.append((pts[i], b))
    up = [(p, q) for (p, u), (q, v) in zip(cut, cut[1:]) if u >= 0 and v >= 0 and (u or v)]
    dn = [(p, q) for (p, u), (q, v) in zip(cut, cut[1:]) if u <= 0 and v <= 0 and (u or v)]
    area_up = "M%.1f,%.1f" % (cut[0][0][0], z) + "".join("L%.1f,%.1f" % (p[0], min(p[1], z)) for p, _ in cut)
    area_dn = "M%.1f,%.1f" % (cut[0][0][0], z) + "".join("L%.1f,%.1f" % (p[0], max(p[1], z)) for p, _ in cut)
    close = "L%.1f,%.1fZ" % (cut[-1][0][0], z)
    g = ['<svg class="gf" viewBox="0 0 %d %d" aria-hidden="true">' % (W, H),
         '<path class="gf-zu" d="M%d,%dH%dV%.1fH%dZ"/>' % (X0 - 14, TOP - 26, X1 + 14, z, X0 - 14),
         '<path class="gf-zd" d="M%d,%.1fH%dV%dH%dZ"/>' % (X0 - 14, z, X1 + 14, BOT + 8, X0 - 14),
         _text("gf-zl up", X0 - 6, TOP - 8, "v plusu"), _text("gf-zl dn", X0 - 6, BOT + 2, "v mínusu"),
         '<path class="gf-au" d="%s%s"/>' % (area_up, close), '<path class="gf-ad" d="%s%s"/>' % (area_dn, close),
         '<path class="gf-0" d="M%d,%.1fH%d"/>' % (X0 - 14, z, X1 + 14),
         _text("gf-0t e", X1 + 14, z + 16, "0" + (" " + mena if mena else ""))]
    if up:
        g.append('<path class="gf-l up" d="%s"/>' % _cesta(up))
    if dn:
        g.append('<path class="gf-l dn" d="%s"/>' % _cesta(dn))
    taken = [_box(X0 - 6, TOP - 8, _w("v plusu", 15), 15, "s"), _box(X0 - 6, BOT + 2, _w("v mínusu", 15), 15, "s"),
             _box(X1 + 14, z + 16, _w("0 " + mena, 13), 13, "e")] + [(x - 5, y - 5, x + 5, y + 5) for x, y in pts[1:]]
    months = [_text("gf-m c f", X0, H - 12, "start")]
    taken.append(_box(X0, H - 12, _w("start", MON), MON, "c"))
    low = min(range(1, n + 1), key=lambda i: bal[i])
    for i in _poradi(n, [n, back or n, 1]):
        s = "%d. měsíc" % i
        w = _w(s, MON)
        anchor = "e" if X(i) + w / 2 > W - 2 else "c"
        box = _box(W - 2 if anchor == "e" else X(i), H - 12, w, MON, anchor)
        if not any(_hit(box, t, 0) for t in taken):  # the boxes carry 3 units each side already
            taken.append(box)
            months.append(_text("gf-m %s" % anchor, X(i) if anchor == "c" else W - 2, H - 12, s))
    line, keep = _samples(pts) + _samples([(X0, z), (X1, z)]), {n, back or n, low}
    order = _poradi(n, [n, back or n, low, 1])[:None if n <= 5 else 4]  # keep first; 6+ months: ≤4 amounts
    marks, labels = [], [] if back else _place(order, bal, pts, mena, taken, line, z)
    if back:
        a, b = bal[back - 1], bal[back]
        cx = pts[back - 1][0] + (pts[back][0] - pts[back - 1][0]) * a / (a - b)
        taken.append((cx - 11, z - 11, cx + 11, z + 11))
        words = ("Tady se ti", "peníze vrátí", v_mesici(back))
        w = max(_w(s, CRS) for s in words)
        spots = [(an, tx, y0) for y0 in (70, 50, 90, 110, 130, 150) if y0 + 54 < z
                 for an, tx in (("s", cx - 8), ("e", cx - 6), ("e", cx - 16))] or [("s", cx - 8, 70)]
        ok = lambda b: _inside(b) and _clear(b, line, 6) and not any(_hit(b, t) for t in taken)  # noqa: E731
        best = None  # the first free spot that leaves room for every kept amount, else the one that keeps most
        for anchor, tx, y0 in [sp for sp in spots if ok(_cbox(*sp, w))] or spots[:1]:
            got = _place(order, bal, pts, mena, taken + [_cbox(anchor, tx, y0, w)],
                         line + _samples([(cx, z - 9), (cx, y0 + 42)]), z)
            score = (sum(i in keep for i, _ in got), len(got))
            if best is None or score > best[0]:
                best = (score, anchor, tx, y0, got)
            if score[0] == len(keep):
                break
        _, anchor, tx, y0, labels = best
        marks += ['<path class="gf-lead" d="M%.1f,%.1fV%d"/>' % (cx, z - 9, y0 + 42), _dot("gf-xo", cx, z, 10),
                  _dot("gf-x", cx, z, 5.5)]
        marks += [_text("gf-xt %s%s" % (anchor, " k" if i == 2 else ""), tx, y0 + 18 * i, s) for i, s in enumerate(words)]
    g += [_dot("gf-pt %s" % ("dn" if v < 0 else "up"), x, y, 5) for (x, y), v in zip(pts[1:], bal[1:])]
    g += marks + [t for _, t in labels] + months
    g.append("</svg>")
    return "\n".join(g)


