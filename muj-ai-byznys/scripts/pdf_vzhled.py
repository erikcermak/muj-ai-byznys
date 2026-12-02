"""The look of both plan PDFs (Notion-like: white page, narrow column, calm grey, teal only for links and callouts).

Page coordinates in rows and items run top-down (y from the top edge); PDF ops are bottom-up, so every
helper here takes top-down y and flips it. `draw()` turns placed rows into the ops of 1 page.
"""
import json, re
from pathlib import Path

W, H, ML, MR, MT, MB = 595.28, 841.89, 76, 76, 60, 60
INK, MUTE, LINE = (0.17, 0.17, 0.16), (0.47, 0.46, 0.44), (0.89, 0.89, 0.87)
TEAL, ORANGE, WHITE, MARK = (0.04, 0.50, 0.47), (0.76, 0.25, 0.05), (1, 1, 1), (1.0, 0.91, 0.62)
TINT, GREY_BG = (0.925, 0.962, 0.955), (0.968, 0.965, 0.955)
SIZE = {1: 28, 2: 26, 3: 20, 4: 15.5, 5: 13, 6: 13}
BODY, LEAD = 12, 18
FACES = {"R": "Regular", "B": "Bold", "I": "Italic", "X": "BoldItalic"}
K = 0.5523  # Bézier handle for a quarter circle

_RAW = {k: v for p in sorted(Path(__file__).resolve().parent.glob("ikony-lucide-*.json"))
        for k, v in json.loads(p.read_text(encoding="utf-8"))["icons"].items()}
_NUM = re.compile(r"[MmLlHhVvZz]|-?(?:\d*\.\d+|\d+)")


def rr(x, y, w, h, r, top=True, bottom=True):
    """Path of a rectangle (PDF space, y = bottom edge) with rounded corners on the chosen edges."""
    r = min(r, w / 2, h / 2)
    t, b = (r if top else 0), (r if bottom else 0)
    kt, kb = t * K, b * K
    return ("%.2f %.2f m %.2f %.2f l %.2f %.2f %.2f %.2f %.2f %.2f c %.2f %.2f l %.2f %.2f %.2f %.2f %.2f %.2f c "
            "%.2f %.2f l %.2f %.2f %.2f %.2f %.2f %.2f c %.2f %.2f l %.2f %.2f %.2f %.2f %.2f %.2f c h"
            % (x + b, y, x + w - b, y, x + w - b + kb, y, x + w, y + b - kb, x + w, y + b,
               x + w, y + h - t, x + w, y + h - t + kt, x + w - t + kt, y + h, x + w - t, y + h,
               x + t, y + h, x + t - kt, y + h, x, y + h - t + kt, x, y + h - t,
               x, y + b, x, y + b - kb, x + b - kb, y, x + b, y))


def box(x, y, w, h, r, top=True, bottom=True):
    """rr() for top-down page coordinates."""
    return rr(x, H - y - h, w, h, r, top, bottom)


def rect(x, y, w, h, c):
    return "%.3f %.3f %.3f rg %.2f %.2f %.2f %.2f re f" % (*c, x, H - y - h, w, h)


def _circle(cx, cy, r):
    k = r * K
    return ("%.3f %.3f m %.3f %.3f %.3f %.3f %.3f %.3f c %.3f %.3f %.3f %.3f %.3f %.3f c "
            "%.3f %.3f %.3f %.3f %.3f %.3f c %.3f %.3f %.3f %.3f %.3f %.3f c h"
            % (cx + r, cy, cx + r, cy + k, cx + k, cy + r, cx, cy + r, cx - k, cy + r, cx - r, cy + k, cx - r, cy,
               cx - r, cy - k, cx - k, cy - r, cx, cy - r, cx + k, cy - r, cx + r, cy - k, cx + r, cy))


def _path(d):
    bad = set(re.findall(r"[A-Za-z]", d)) - set("MmLlHhVvZz")
    if bad:
        raise ValueError("icon path command %s is not supported" % "".join(sorted(bad)))
    toks, ops, i, cmd = _NUM.findall(d), [], 0, None
    x = y = sx = sy = 0.0
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd, i = t, i + 1
            if cmd in "Zz":
                ops.append("h")
                x, y = sx, sy
            continue
        if cmd is None or cmd in "Zz":
            raise ValueError("icon path number without a command")
        rel, c = cmd.islower(), cmd.upper()
        if c in "ML":
            nx, ny = float(t) + (x if rel else 0), float(toks[i + 1]) + (y if rel else 0)
            i += 2
            ops.append("%.3f %.3f %s" % (nx, ny, "m" if c == "M" else "l"))
            if c == "M":
                sx, sy, cmd = nx, ny, "l" if rel else "L"
        else:
            v, i = float(t), i + 1
            nx, ny = (v + (x if rel else 0), y) if c == "H" else (x, v + (y if rel else 0))
            ops.append("%.3f %.3f l" % (nx, ny))
        x, y = nx, ny
    return " ".join(ops)


def _ops(svg):
    out = []
    for tag, attrs in re.findall(r"<(\w+)([^>]*)>", svg):
        a = {k: v for k, v in re.findall(r'([\w-]+)="([^"]*)"', attrs)}
        f = lambda k: float(a.get(k) or 0)  # noqa: E731
        if tag == "path":
            out.append(_path(a.get("d", "")))
        elif tag == "rect":
            out.append(rr(f("x"), f("y"), f("width"), f("height"), f("rx")))
        elif tag == "circle":
            out.append(_circle(f("cx"), f("cy"), f("r")))
        else:
            raise ValueError("icon element <%s> is not supported" % tag)
    return " ".join(out)


def _supported():
    out = {}
    for name, svg in _RAW.items():
        try:
            out[name] = _ops(svg)
        except ValueError:
            pass
    return out


ICONS = _supported()


def icon(name, x, y, size, colour):
    """Ops of 1 Lucide line icon, top-left corner at (x, y); KeyError if unknown, ValueError if it uses curves."""
    path = ICONS.get(name) or _ops(_RAW[name])
    s = size / 24
    return ("q %.3f %.3f %.3f RG 1 J 1 j %.4f 0 0 %.4f %.2f %.2f cm 1.8 w %s S Q"
            % (*colour, s, -s, x, H - y, path))


def _spans(placed):
    """Runs of consecutive rows sharing 1 box (callout or table frame): {start index: (end index, top, bottom)}."""
    out, i = {}, 0
    while i < len(placed):
        d = placed[i][1].get("deco")
        j = i
        while d and j + 1 < len(placed) and placed[j + 1][1].get("deco") is d:
            j += 1
        if d:
            out[i] = (j, bool(placed[i][1].get("top")), bool(placed[j][1].get("end")))
        i = j + 1
    return out


def draw(doc, lay, placed, links, marks, off):
    """Ops of 1 page; pictures are registered with the Doc here, so laying out twice never adds them twice."""
    ops, spans, ends = [], _spans(placed), {}
    for i, (y, row) in enumerate(placed):
        if i in spans:
            j, top, bottom = spans[i]
            d, y1 = row["deco"], placed[j][0] + placed[j][1]["h"]
            path = box(d["x0"], y, d["x1"] - d["x0"], y1 - y, d.get("r", 8), top, bottom)
            if d.get("bg"):
                ops.append("%.3f %.3f %.3f rg %s f" % (*d["bg"], path))
            if d.get("stroke"):
                ends[j] = "q %.3f %.3f %.3f RG 0.8 w %s S Q" % (*d["stroke"], path)
        items = list(row["items"])
        if "num" in row:
            n = str(off + marks[row["num"]][0] + 1)
            items.append(("t", W - MR - lay.width(n, "b", BODY), row["h"] * 0.74, n, "b", None, MUTE, BODY))
        if "dest" in row:
            p, my, _ = marks[row["dest"]]
            links.append(((ML, H - y - row["h"], W - MR, H - y), (off + p, H - my + 6)))
        for it in items:
            ops += _item(doc, lay, it, y, links)
        if i in ends:
            ops.append(ends[i])
    return ops


def _item(doc, lay, it, y, links):
    kind = it[0]
    if kind == "r":
        return [rect(it[1], y + it[2], it[3], it[4], it[5])]
    if kind == "box":
        _, x, dy, w, h, c, r, top, bottom = it
        return ["%.3f %.3f %.3f rg %s f" % (*c, box(x, y + dy, w, h, r, top, bottom))]
    if kind == "icon":
        _, x, dy, size, name, colour = it
        return [icon(name, x, y + dy, size, colour)]
    if kind == "img":
        _, x, dy, iw, ih, pic, r = it
        path = box(x, y + dy, iw, ih, r)
        return ["q %s W n %.2f 0 0 %.2f %.2f %.2f cm /%s Do Q" % (path, iw, ih, x, H - (y + dy + ih), doc.add_image(*pic)),
                "q %.3f %.3f %.3f RG 0.8 w %s S Q" % (*LINE, path)]
    _, x, dy, text, style, url, color, size = it
    out, base, cx = [], H - (y + dy), x
    if "h" in (style or ""):
        out.append(rect(x - 1, y + dy - size * 0.86, lay.width(text, style, size) + 2, size * 1.18, MARK))
    for k, t in lay.segs(text, style):
        col = ORANGE if k == "S" and t[0] in "★☆" else TEAL if t[0] == "✓" and color != WHITE else color
        out.append("BT /F%s %.2f Tf %.3f %.3f %.3f rg %.2f %.2f Td %s Tj ET" % (k, size, *col, cx, base, doc.hexed(k, t)))
        cx += doc.width(k, t, size)
    if "s" in (style or "") and cx > x:
        out.append("q %.3f %.3f %.3f RG %.2f w %.2f %.2f m %.2f %.2f l S Q"
                   % (*color, max(0.7, size * 0.06), x, base + size * 0.3, cx, base + size * 0.3))
    if url:
        links.append(((x, base - 2.5, cx, base + size * 0.8), url))
    return out


def table(lay, head, rows, x0, x1):
    """Rows of a light table for a pdf_layout.Layout: grey header (repeats on the next page), thin lines, 1 frame."""
    size, lead, pad, room = 10, 13.6, 6, x1 - x0
    n = max([len(head)] + [len(r) for r in rows])
    grid = [head + [[]] * (n - len(head))] + [r + [[]] * (n - len(r)) for r in rows]
    nat = [max(lay.width("".join(t for t, *_ in c[j]), True, size) for c in grid) + 2 * pad for j in range(n)]
    low = [min(room / n, max([lay.width(w, True, size) for c in grid for t, *_ in c[j] for w in t.split()] + [20])
               + 2 * pad) for j in range(n)]
    if sum(nat) <= room:
        ws = [v * room / sum(nat) for v in nat]
    else:
        spare = [max(a - b, 0.1) for a, b in zip(nat, low)]
        ws = [lo + (room - sum(low)) * s / sum(spare) for lo, s in zip(low, spare)]
    frame, header, per = {"stroke": LINE, "x0": x0, "x1": x1, "r": 6}, None, int((H - MT - MB - 80 - 2 * pad) // lead)
    for r, cells in enumerate(grid):
        cols = [lay.wrap(cell, size, ws[j] - 2 * pad, INK) for j, cell in enumerate(cells)]
        many = max(len(c) for c in cols)
        for part in range(0, max(many, 1), per):  # a row taller than a page goes on in pieces
            items, x, last = [], x0, part + per >= many
            height = max(min(per, many - part), 0) * lead + 2 * pad
            for j, lines in enumerate(cols):
                for k, line in enumerate(lines[part:part + per]):
                    items += [("t", x + pad + px, pad + lead * 0.74 + k * lead, t, b + ("b" if r == 0 else ""), u, c,
                               size) for px, t, b, u, c in line]
                x += ws[j]
            if r == 0:
                items.insert(0, ("box", x0, 0, room, height, GREY_BG, 6, True, False))
            if r < len(grid) - 1 and last:
                items.append(("r", x0, height - 0.5, room, 0.5, LINE))
            row = {"h": height, "items": items, "repeat": header, "deco": frame, "top": r == 0 and not part,
                   "end": r == len(grid) - 1 and last}
            if r == 0:
                header = header or dict(row)
                row["keep"] = True
            lay.rows.append(row)
    lay.space(14)
