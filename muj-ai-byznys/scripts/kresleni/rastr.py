"""PNG from a drawn picture (an .svg this package wrote), with Pillow only: for the PDF, which takes raster images.

Knows exactly the SVG subset Platno writes: rect (rx), circle, ellipse, path (M L H V C Q A Z, absolute and
relative), g (translate/scale/rotate, inherited fill/stroke, a clip-path rect), text with tspans in URW Gothic.
Shadows (filter) are left out. png(svg_path, out_path, longest) -> out_path; raises ValueError on anything else.
"""
import math, re
import xml.etree.ElementTree as ET
from pathlib import Path

FONTS = Path(__file__).resolve().parent.parent / "report" / "fonts"
NS = "{http://www.w3.org/2000/svg}"
INHERIT = ("fill", "stroke", "stroke-width", "stroke-linecap", "opacity")
SS = 2  # drawn at 2x, then scaled down: smooth edges


def _mul(a, b):
    return (a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1], a[0] * b[2] + a[2] * b[3],
            a[1] * b[2] + a[3] * b[3], a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5])


def _transform(s):
    m = (1, 0, 0, 1, 0, 0)
    for name, args in re.findall(r"(\w+)\(([^)]*)\)", s or ""):
        v = [float(x) for x in re.split(r"[ ,]+", args.strip())]
        if name == "translate":
            m = _mul(m, (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0))
        elif name == "scale":
            m = _mul(m, (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0))
        elif name == "rotate":
            r, (cx, cy) = math.radians(v[0]), (v[1:3] if len(v) == 3 else (0, 0))
            c, s_ = math.cos(r), math.sin(r)
            m = _mul(m, (1, 0, 0, 1, cx, cy))
            m = _mul(m, (c, s_, -s_, c, 0, 0))
            m = _mul(m, (1, 0, 0, 1, -cx, -cy))
        else:
            raise ValueError("transform " + name)
    return m


def _pt(m, x, y):
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def _arc(x0, y0, rx, ry, rot, large, sweep, x, y):
    """Points along an SVG elliptical arc (endpoint form), start point excluded."""
    if rx == 0 or ry == 0:
        return [(x, y)]
    phi = math.radians(rot)
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (x0 - x) / 2, (y0 - y) / 2
    x1, y1 = cp * dx + sp * dy, -sp * dx + cp * dy
    rx, ry = abs(rx), abs(ry)
    lam = x1 * x1 / (rx * rx) + y1 * y1 / (ry * ry)
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    co = math.sqrt(max(0, num / (rx * rx * y1 * y1 + ry * ry * x1 * x1))) * (-1 if large == sweep else 1)
    cx1, cy1 = co * rx * y1 / ry, -co * ry * x1 / rx
    cx, cy = cp * cx1 - sp * cy1 + (x0 + x) / 2, sp * cx1 + cp * cy1 + (y0 + y) / 2
    a1 = math.atan2((y1 - cy1) / ry, (x1 - cx1) / rx)
    da = math.atan2((-y1 - cy1) / ry, (-x1 - cx1) / rx) - a1
    if sweep and da < 0:
        da += 2 * math.pi
    elif not sweep and da > 0:
        da -= 2 * math.pi
    n = max(4, int(abs(da) * 12))
    out = []
    for i in range(1, n + 1):
        a = a1 + da * i / n
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        out.append((cp * ex - sp * ey + cx, sp * ex + cp * ey + cy))
    return out


def _path(d):
    """[(points, closed)] of a path's subpaths, curves flattened."""
    subs, cur, i, cmd, x, y, sx, sy = [], None, 0, None, 0.0, 0.0, 0.0, 0.0
    NUM = re.compile(r"[\s,]*(-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)")
    FLAG = re.compile(r"[\s,]*([01])")

    def num(flag=False):
        nonlocal i
        m = (FLAG if flag else NUM).match(d, i)
        if not m:
            raise ValueError("path " + d[i:i + 12])
        i = m.end()
        return float(m.group(1))
    while True:
        while i < len(d) and d[i] in " ,\n\t":
            i += 1
        if i >= len(d):
            break
        if d[i].isalpha():
            cmd = d[i]
            i += 1
        rel, c = cmd.islower(), cmd.upper()
        ox, oy = (x, y) if rel else (0, 0)
        if c == "Z":
            if cur:
                subs.append((cur, True))
            cur, x, y = None, sx, sy
            continue
        if c == "M":
            if cur:
                subs.append((cur, False))
            x, y = ox + num(), oy + num()
            sx, sy, cur = x, y, [(x, y)]
            cmd = "l" if rel else "L"
            continue
        if cur is None:
            cur = [(x, y)]
        if c == "L":
            x, y = ox + num(), oy + num()
            cur.append((x, y))
        elif c == "H":
            x = ox + num()
            cur.append((x, y))
        elif c == "V":
            y = (y if rel else 0) + num()
            cur.append((x, y))
        elif c in ("C", "Q"):
            pts = [(ox + num(), oy + num()) for _ in range(3 if c == "C" else 2)]
            p0 = (x, y)
            for k in range(1, 13):
                t = k / 12
                if c == "C":
                    b = [(1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3]
                    q = [p0] + pts
                else:
                    b = [(1 - t) ** 2, 2 * (1 - t) * t, t * t]
                    q = [p0] + pts
                cur.append((sum(w * p[0] for w, p in zip(b, q)), sum(w * p[1] for w, p in zip(b, q))))
            x, y = pts[-1]
        elif c == "A":
            rx, ry, rot, large, sweep = num(), num(), num(), int(num(True)), int(num(True))
            nx, ny = ox + num(), oy + num()
            cur += _arc(x, y, rx, ry, rot, large, sweep, nx, ny)
            x, y = nx, ny
        else:
            raise ValueError("path " + cmd)
    if cur:
        subs.append((cur, False))
    return subs


def _ellipse(cx, cy, rx, ry):
    return [(cx + rx * math.cos(a * math.pi / 32), cy + ry * math.sin(a * math.pi / 32)) for a in range(64)]


def _rounded(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    if r <= 0:
        return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        pts += [(cx + r * math.cos(math.radians(a0 + k * 10)), cy + r * math.sin(math.radians(a0 + k * 10))) for k in range(10)]
    return pts


def _f(e, k, d=0.0):
    v = e.get(k)
    return float(v) if v not in (None, "") else d


class _R:
    def __init__(self, root, longest):
        from PIL import Image, ImageDraw, ImageFont
        self.Image, self.ImageDraw, self.ImageFont = Image, ImageDraw, ImageFont
        vb = [float(v) for v in root.get("viewBox").split()]
        self.k = SS * longest / max(vb[2], vb[3])
        self.size = (round(vb[2] * self.k), round(vb[3] * self.k))
        self.clips = {c.get("id"): c for c in root.iter(NS + "clipPath")}
        self.fonts = {}

    def color(self, v, op):
        if not v or v == "none":
            return None
        from PIL import ImageColor
        c = ImageColor.getrgb(v)
        return c[:3] + (round(255 * op),)

    def font(self, size, weight):
        key = (round(size), weight >= 600)
        if key not in self.fonts:
            self.fonts[key] = self.ImageFont.truetype(str(FONTS / ("URWGothic-Demi.otf" if key[1] else "URWGothic-Book.otf")), key[0])
        return self.fonts[key]

    def shape(self, img, subs, st, m):
        dr = self.ImageDraw.Draw(img, "RGBA")
        op = float(st.get("opacity") or 1)
        fill, stroke = self.color(st.get("fill", "#000"), op), self.color(st.get("stroke"), op)
        sc = math.sqrt(abs(m[0] * m[3] - m[1] * m[2])) * self.k
        for pts, closed in subs:
            p = [_pt(m, *q) for q in pts]
            p = [(a * self.k, b * self.k) for a, b in p]
            if fill and len(p) > 2:
                dr.polygon(p, fill=fill)
            if stroke:
                w = max(1, round(float(st.get("stroke-width") or 1) * sc))
                dr.line(p + ([p[0]] if closed else []), fill=stroke, width=w, joint="curve")
                if st.get("stroke-linecap") == "round" and not closed:
                    for a, b in (p[0], p[-1]):
                        dr.ellipse((a - w / 2, b - w / 2, a + w / 2, b + w / 2), fill=stroke)

    def text(self, img, e, st, m):
        dr = self.ImageDraw.Draw(img, "RGBA")
        size, weight = _f(e, "font-size", 16), int(e.get("font-weight") or 400)
        sc = math.sqrt(abs(m[0] * m[3] - m[1] * m[2]))
        f = self.font(size * sc * self.k, weight)
        runs = [(e.text or "", st.get("fill", "#000"))] + [(t.text or "", t.get("fill", st.get("fill", "#000"))) for t in e]
        runs += [(t.tail, st.get("fill", "#000")) for t in e if t.tail]
        whole = sum(f.getlength(t) for t, _ in runs)
        x, y = _pt(m, _f(e, "x"), _f(e, "y"))
        x, y = x * self.k, y * self.k
        x -= {"middle": whole / 2, "end": whole}.get(e.get("text-anchor"), 0)
        for t, col in runs:
            dr.text((x, y), t, font=f, fill=self.color(col, float(st.get("opacity") or 1)), anchor="ls")
            x += f.getlength(t)

    def walk(self, img, e, st, m):
        tag = e.tag.replace(NS, "")
        if tag in ("defs", "clipPath", "title", "style", "filter"):
            return
        st = dict(st, **{k: e.get(k) for k in INHERIT if e.get(k) is not None})
        m = _mul(m, _transform(e.get("transform")))
        if tag in ("svg", "g"):
            ref = re.match(r"url\(#([^)]+)\)", e.get("clip-path") or "")
            if not ref:
                for ch in e:
                    self.walk(img, ch, st, m)
                return
            layer = self.Image.new("RGBA", img.size, (0, 0, 0, 0))
            for ch in e:
                self.walk(layer, ch, st, m)
            mask = self.Image.new("L", img.size, 0)
            for c in self.clips[ref.group(1)]:
                self._mask(mask, c, m)
            img.alpha_composite(self.Image.composite(layer, self.Image.new("RGBA", img.size, (0, 0, 0, 0)), mask))
            return
        if tag == "text":
            self.text(img, e, st, m)
            return
        self.shape(img, self._subs(e), st, m)

    def _mask(self, mask, c, m):
        dr = self.ImageDraw.Draw(mask)
        for pts, _ in self._subs(c):
            dr.polygon([(a * self.k, b * self.k) for a, b in (_pt(m, *q) for q in pts)], fill=255)

    def _subs(self, e):
        tag = e.tag.replace(NS, "")
        if tag == "rect":
            return [(_rounded(_f(e, "x"), _f(e, "y"), _f(e, "width"), _f(e, "height"), _f(e, "rx")), True)]
        if tag == "circle":
            return [(_ellipse(_f(e, "cx"), _f(e, "cy"), _f(e, "r"), _f(e, "r")), True)]
        if tag == "ellipse":
            return [(_ellipse(_f(e, "cx"), _f(e, "cy"), _f(e, "rx"), _f(e, "ry")), True)]
        if tag == "path":
            return _path(e.get("d") or "")
        if tag == "line":
            return [([(_f(e, "x1"), _f(e, "y1")), (_f(e, "x2"), _f(e, "y2"))], False)]
        if tag in ("polyline", "polygon"):
            v = [float(x) for x in re.split(r"[ ,]+", (e.get("points") or "").strip())]
            return [(list(zip(v[::2], v[1::2])), tag == "polygon")]
        raise ValueError("SVG element " + tag)


def png(svg, out, longest=1400):
    """Draw the .svg `svg` as a PNG at `out` (longest side `longest` px); -> out."""
    root = ET.parse(svg).getroot()
    r = _R(root, longest)
    img = r.Image.new("RGBA", r.size, (255, 255, 255, 255))
    r.walk(img, root, {"fill": "#000"}, (1, 0, 0, 1, 0, 0))
    img = img.convert("RGB").resize((r.size[0] // SS, r.size[1] // SS), r.Image.LANCZOS)
    img.save(out, "PNG", optimize=True)
    return out
