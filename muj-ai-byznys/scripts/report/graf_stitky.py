"""Label placement of THE money chart (graf.py): text widths, boxes and the free spot next to each point."""
from html import escape

W, H = 420, 330  # V8-casopis-v3 chart box
AMT = 19  # font size of amounts (graf.css)


def _castka(v, mena, sp=" ", sign=True):
    s = "{:,}".format(abs(v)).replace(",", sp) + (sp + mena if mena else "")
    return ("−" if v < 0 else "+" if v > 0 and sign else "") + s


# Glyph widths in em, the wider of Inter and Fraunces 400–700 (Chromium 2026-12-02); other glyphs: the rough classes.
EM = dict(zip("0123456789+− .KčEURSDměsíctarvplunTdyeoziáž", (.65, .394, .597, .617, .656, .597, .617, .551, .617,
          .617, .617, .617, .249, .243, .728, .505, .617, .702, .715, .65, .742, .886, .512, .518, .263, .505, .381, .545,
          .42, .551, .571, .269, .584, .584, .597, .571, .551, .512, .525, .525, .263, .545, .525)))


def _w(text, size):
    return size * sum(EM.get(c) or (.42 if c in "1ltrí" else .9 if c in "mwMW" else .75 if c.isupper() else .66)
                      for c in text)


def _box(x, y, w, h, anchor):
    left = x - w if anchor == "e" else x - w / 2 if anchor == "c" else x
    return (left - 3, y - h * 0.8 - 3, left + w + 3, y + 4)  # accented caps + the white text stroke


def _hit(a, b, pad=4):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def _clear(b, line, pad):
    return all(not (b[0] - pad <= x <= b[2] + pad and b[1] - pad <= y <= b[3] + pad) for x, y in line)


def _samples(pts):
    """Points every ≤3 units along the polyline, so a label box between two samples cannot sit on the line."""
    return [(p[0] + (q[0] - p[0]) * k / m, p[1] + (q[1] - p[1]) * k / m) for p, q in zip(pts, pts[1:])
            for m in [int(abs(q[0] - p[0]) + abs(q[1] - p[1])) // 3 + 1] for k in range(m + 1)]


def _inside(b):
    return b[0] >= 2 and b[2] <= W - 2 and b[1] >= 2 and b[3] <= H - 2


def _text(cls, x, y, s):
    return '<text class="%s" x="%.1f" y="%.1f">%s</text>' % (cls, x, y, escape(s))


def _cbox(anchor, tx, y0, w):
    return (tx if anchor == "s" else tx - w, y0 - 18, tx + w if anchor == "s" else tx, y0 + 40)  # 3 lines


def _place(order, bal, pts, mena, taken, line, z, cross=None):
    """[(month, amount label)] in order of importance, each at the first spot next to its point that is free of the
    line and of every earlier box (taken grows); a month with no free spot gets no amount. A label stays on its sign's
    side of the 0 line, and its centre is nearer its own point than any other point (start, months, crossing)."""
    out, near = [], pts + ([cross] if cross else [])
    for i in order:
        v, (px, py) = bal[i], pts[i]
        s = _castka(v, mena)
        w = _w(s, AMT)
        rows = (30, 42, 54, 18, 6, -4, -12) if v < 0 else (-8, -18, -28, -38, -48, -60, 8, 18, 30)  # minus below
        sides = [("c", k) for k in (0, -8, 8, -16, 16, -24, 24)] + [("e", -14), ("s", 14), ("e", -22), ("s", 22), ("e", W - 5 - px), ("s", 5 - px)]
        for dy, anchor, dx in [(dy, a, dx) for dy in rows for a, dx in sides]:
            box = _box(px + dx, py + dy, w, AMT, anchor)
            if (_inside(box) and (box[3] <= z if v > 0 else box[1] >= z if v < 0 else True) and _own(box, i, near)
                    and _clear(box, line, 3) and not any(_hit(box, t) for t in taken)):
                taken.append(box)
                out.append((i, _text("gf-v %s %s" % ("dn" if v < 0 else "up", anchor), px + dx, py + dy, s)))
                break
    return out


def _own(box, i, near):
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    dist = [(x - cx) ** 2 + (y - cy) ** 2 for x, y in near]
    return all(dist[i] < q for k, q in enumerate(dist) if k != i)


def _poradi(n, first):
    """Months to label: `first` (most important), then the latest; the collision checks drop the rest."""
    out = []
    for i in first + list(range(n, 0, -1)):
        if i not in out:
            out.append(i)
    return out
