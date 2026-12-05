"""Canvas of one no-key picture: frozen tokens, the embedded URW Gothic, exact text fit and the colour rules.

Invariants (enforced here, once): white text only on a fill with ≥4.5:1 contrast; no fill darker than DARK
(no black or navy surface), under a dark brand (`tma`) none darker than its own canvas; every <text> is one visual line with textLength = its URW Gothic width, wrapped so
that width fits its box.
"""
import base64, html, json, re
from pathlib import Path

from obrazky_nabidka import _lum
from pdf_font import Font

from kresleni.barvy import DARK, NEVER_TEXT_BG, S, TOK, WHITE, contrast, mix, paleta  # noqa: F401  re-exported

SCRIPTS = Path(__file__).resolve().parent.parent
FONTDIR = SCRIPTS / "report" / "fonts"
FAMILY = "MabGothic"  # private name: an installed URW Gothic can never hide a broken embed
FACES = {400: "URWGothic-Book", 700: "URWGothic-Demi"}
URW = {w: Font(FONTDIR / (n + ".otf")) for w, n in FACES.items()}
MIN = TOK["svg"]["text_fit"]["min_size_px"]
SIZES = {"1:1": (1080, 1080), "4:5": (1080, 1350), "9:16": (1080, 1920), "16:9": (1600, 900), "3:2": (1500, 1000),
         "4:3": (1440, 1080), "2:3": (1000, 1500), "3:4": (1080, 1440)}
HEX = re.compile(r"#[0-9A-Fa-f]{6}")
GLUE_NEXT = re.compile(r"^(\d{3}\b|Kč|€|\$|%|×|EUR|CZK)")
GLUE_SHORT = {"a", "i", "k", "o", "s", "u", "v", "z", "A", "I", "K", "O", "S", "U", "V", "Z"}


def _embed():
    def face(w, n):
        b64 = base64.b64encode((FONTDIR / (n + ".woff2")).read_bytes()).decode().replace("/", "%2F")
        return "@font-face{font-family:'%s';src:url(\"data:font/woff2;base64,%s\") format('woff2');font-weight:%d}" % (FAMILY, b64, w)
    return "".join(face(w, n) for w, n in FACES.items())


FACES_CSS = _embed()  # the @font-face rules alone, for an HTML page (galerie.html)
CSS = FACES_CSS + "text{font-family:'%s',monospace}" % FAMILY  # "/" percent-encoded: data: URLs decode it, and no "//" can look like an outside link


ICONS = {k: v for p in sorted(SCRIPTS.glob("ikony-lucide-*.json"))
         for k, v in json.loads(p.read_text(encoding="utf-8"))["icons"].items()}


def last_word(text):
    """The word that gets the colour block: the last word of 4+ letters, with its trailing punctuation."""
    ws = [w for w in text.split() if sum(ch.isalpha() for ch in w) >= 4]
    return ws[-1] if ws else None


def width(text, size, weight=400):
    """The box a line needs in the embedded URW Gothic."""
    return URW[weight].width(text, size)


def _tokens(text):
    raw = " ".join(text.replace("‑", "-").replace(" ", " ").split()).split(" ")
    out = []
    for t in raw:
        if out and (GLUE_NEXT.match(t) and re.search(r"\d$", out[-1]) or out[-1] in GLUE_SHORT
                    or re.fullmatch(r"\d+", out[-1])):
            out[-1] += " " + t
        else:
            out.append(t)
    return out


def wrap(text, w, size, weight=400):
    lines, cur = [], ""
    for t in _tokens(text):
        nxt = cur + " " + t if cur else t
        if cur and width(nxt.replace(" ", " "), size, weight) > w:
            lines.append(cur)
            cur = t
        else:
            cur = nxt
    lines.append(cur)
    return [l.replace(" ", " ") for l in lines]


def fit(text, w, size, weight=400, lines=3, floor=MIN):
    """(size, lines): the biggest size ≤ `size` whose wrap has ≤ `lines` lines that all fit `w`."""
    s = round(size, 1)  # the size written into the SVG, so the measure is the drawn width
    while True:
        ls = wrap(text, w, s, weight)
        if (len(ls) <= lines and all(width(l, s, weight) <= w for l in ls)) or s <= floor:
            return s, ls
        s = max(floor, round(s * 0.94, 1))


def esc(t):
    return html.escape(t, quote=True)


class Platno:
    def __init__(self, ratio, pal):
        self.w, self.h = SIZES[ratio]
        self.p = pal
        self.parts, self.drawn, self.bad, self.pills = [], [], [], []

    def mark(self):
        return len(self.parts), len(self.drawn), len(self.bad), len(self.pills)

    def back(self, m):
        del self.parts[m[0]:], self.drawn[m[1]:], self.bad[m[2]:], self.pills[m[3]:]

    def clean(self, m):
        """True when nothing drawn since mark m overflows its box, leaves the canvas or broke a rule."""
        return len(self.bad) == m[2] and not any(
            over or l < -0.5 or r > self.w + 0.5 or top < -0.5 or bot > self.h + 0.5
            for _, l, top, r, bot, over in self.drawn[m[1]:])

    def add(self, s):
        self.parts.append(s)

    def _fill(self, fill):
        floor = min(DARK, _lum(self.p["canvas"])) if self.p.get("tma") else DARK  # a dark brand: never below its own canvas
        if fill not in ("none",) and not fill.startswith("url(") and _lum(fill) < floor:
            self.bad.append("tmavá plocha %s (černé ani tmavě modré pozadí nikdy)" % fill)
        return fill

    def rect(self, x, y, w, h, fill, r=0, stroke=None, sw=2, op=None, extra=""):
        s = ' stroke="%s" stroke-width="%g"' % (stroke, sw) if stroke else ""
        o = ' opacity="%g"' % op if op is not None else ""
        self.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s"%s%s%s/>'
                 % (x, y, w, h, r, self._fill(fill), s, o, extra))

    def circle(self, cx, cy, r, fill, op=None, stroke=None, sw=2):
        o = ' opacity="%g"' % op if op is not None else ""
        s = ' stroke="%s" stroke-width="%g"' % (stroke, sw) if stroke else ""
        self.add('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"%s%s/>' % (cx, cy, r, self._fill(fill), o, s))

    def path(self, d, fill="none", stroke=None, sw=2, op=None):
        s = ' stroke="%s" stroke-width="%g" stroke-linecap="round" stroke-linejoin="round"' % (stroke, sw) if stroke else ""
        o = ' opacity="%g"' % op if op is not None else ""
        self.add('<path d="%s" fill="%s"%s%s/>' % (d, self._fill(fill), s, o))

    def tick(self, cx, cy, r, fill=None):
        self.circle(cx, cy, r, fill or self.p["fill"])
        self.path("M%.1f %.1fL%.1f %.1fL%.1f %.1f" % (cx - r * .45, cy, cx - r * .1, cy + r * .38, cx + r * .48, cy - r * .36),
                  stroke=WHITE, sw=max(2, r * .26))

    def star(self, cx, cy, r, fill=None):
        import math
        pts = ["%.1f %.1f" % (cx + (r if i % 2 == 0 else r * .45) * math.sin(math.pi * i / 5),
                              cy - (r if i % 2 == 0 else r * .45) * math.cos(math.pi * i / 5)) for i in range(10)]
        self.path("M" + "L".join(pts) + "Z", fill=fill or self.p["gold"])

    def skel(self, x, y, w, h=None, fill=None):
        h = h or max(8, w * 0.06)
        self.rect(x, y, w, h, fill or self.p["skel"], r=h / 2)

    def text(self, x, y, w, text, size, weight=400, fill=None, anchor="start", lines=3, lh=1.24, on=None, hi=None,
             floor=MIN, block=None):
        """Wrap `text` into the box at top `y`; -> bottom y. `on` = the fill under it (forces white), `hi` = a word in
        accent, `block` = a word set in white on an accent block (the display headline's highlight)."""
        size, ls = fit(text, w, size, weight, lines, floor)
        fill = fill or self.p["ink"]
        if on is not None:
            if not HEX.fullmatch(on) or on.lower() in NEVER_TEXT_BG or contrast(on, WHITE) < 4.5:
                self.bad.append("bílý text na %s, plocha pod bílým textem potřebuje kontrast aspoň 4,5:1" % on)
            fill = WHITE
        base = y + size * 0.92
        for i, l in enumerate(ls):
            by = base + i * size * lh
            tw = URW[weight].width(l, size)
            body = esc(l)
            if block and l.endswith(block) and on is None and anchor == "start":
                a = l[:len(l) - len(block)]
                bx, bw = x + URW[weight].width(a, size), URW[weight].width(block, size)
                self.rect(bx - size * .12, by - size * .86, bw + size * .24, size * 1.08, self.p["fill"], r=size * .08)
                body = '%s<tspan fill="%s">%s</tspan>' % (esc(a), WHITE, esc(block))
            elif hi and hi in l and on is None:
                a, _, z = l.partition(hi)
                body = '%s<tspan fill="%s">%s</tspan>%s' % (esc(a), self.p["accent_text"], esc(hi), esc(z))
            self.add('<text x="%.1f" y="%.1f" font-size="%.1f" font-weight="%d" fill="%s" text-anchor="%s" '
                     'textLength="%.2f" lengthAdjust="spacing">%s</text>' % (x, by, size, weight, fill, anchor, tw, body))
            bw = width(l, size, weight)
            left = {"middle": x - bw / 2, "end": x - bw}.get(anchor, x)
            self.drawn.append((l, left, by - size, left + bw, by, bw > w + 0.5))
        return base + (len(ls) - 1) * size * lh + size * 0.3

    def block(self, w, text, size, weight=400, lines=3, lh=1.24, floor=MIN):
        """Height `text` would take at top-of-box placement, and the size it settles on."""
        s, ls = fit(text, w, size, weight, lines, floor)
        return s * 0.92 + (len(ls) - 1) * s * lh + s * 0.3, s

    def pill(self, x, y, text, size, fill=None, anchor="start", pad=None, maxw=None, weight=700):
        """A filled pill with white text; -> (width, height)."""
        fill, pad = fill or self.p["fill"], pad or size * 0.95
        maxw = maxw or self.w - 2 * pad
        s, ls = fit(text, maxw - 2 * pad, size, weight, 1)
        tw = width(ls[0], s, weight)
        bw, bh = tw + 2 * pad, s * 2.2
        left = {"middle": x - bw / 2, "end": x - bw}.get(anchor, x)
        self.rect(left, y, bw, bh, fill, r=bh / 2)
        self.text(left + pad, y + (bh - s) / 2 - s * 0.06, tw + 1, text, s, weight, on=fill, lines=1)
        self.pills.append((left, y, left + bw, y + bh, len(self.drawn) - 1))
        return bw, bh

    def clip(self, x, y, w, h, r=0):
        """Open a group clipped to the box; close it with `end()`."""
        n = "k%d" % len(self.parts)
        self.add('<clipPath id="%s"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f"/></clipPath><g clip-path="url(#%s)">'
                 % (n, x, y, w, h, r, n))

    def end(self):
        self.add("</g>")

    def icon(self, name, x, y, size, stroke=None, sw=2.0, fill="none"):
        """A Lucide icon (24-unit grid) scaled into a size×size box at x, y."""
        k = size / 24
        self.add('<g transform="translate(%.1f %.1f) scale(%.4f)" fill="%s" stroke="%s" stroke-width="%.2f" '
                 'stroke-linecap="round" stroke-linejoin="round">%s</g>'
                 % (x, y, k, self._fill(fill), stroke or self.p["fill"], sw, ICONS[name]))

    def problems(self):
        out = list(self.bad)
        for t, l, top, r, bot, over in self.drawn:
            if over:
                out.append("text přetéká svůj rámeček: „%s“" % t)
            if l < -0.5 or r > self.w + 0.5 or top < -0.5 or bot > self.h + 0.5:
                out.append("text vybíhá z obrázku: „%s“" % t)
        for pl, pt, pr, pb, own in self.pills:
            for i, (t, l, top, r, bot, _) in enumerate(self.drawn):
                if i != own and l < pr - .5 and r > pl + .5 and top < pb - .5 and bot > pt + .5:
                    out.append("tlačítko „%s“ zakrývá text „%s“" % (self.drawn[own][0], t))
        return list(dict.fromkeys(out))

    def texts(self):
        return [t for t, *_ in self.drawn]

    def svg(self, title):
        defs = ('<defs><filter id="st" x="-20%%" y="-20%%" width="140%%" height="150%%"><feDropShadow dx="0" dy="%d" '
                'stdDeviation="%d" flood-color="%s" flood-opacity=".14"/></filter></defs>'
                % (max(6, self.w // 90), max(10, self.w // 60), S["ink"]))
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" role="img" '
                'aria-label="%s"><title>%s</title><style>%s</style>%s<rect width="%d" height="%d" fill="%s"/>%s</svg>'
                % (self.w, self.h, self.w, self.h, esc(title), esc(title), CSS, defs, self.w, self.h,
                   self.p["canvas"], "".join(self.parts)))
