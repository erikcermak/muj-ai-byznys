"""The checker's reading of prehled.html and its text helpers: what the page shows, split into plan text and chrome.

Page() is an HTMLParser; `shown_text(md)` is what the page shows for 1 piece of plan markdown (as html.inl).
"""
import base64, binascii, hashlib, json, re, unicodedata
from html import escape
from html.parser import HTMLParser
from pathlib import Path

from .html import BIDI, RATING, URL, safe_url, shows, unrated

HERE = Path(__file__).parent
KONTRAKT = json.loads((HERE / "kontrakt.json").read_text(encoding="utf-8"))
VOID = {"img", "input", "meta", "path", "rect"}
INLINE = {"a", "b", "s", "strong", "span"}
NUM = re.compile(r"\d+(?:[  ]\d{3})*(?:,\d+)?")
DATA_SVG = re.compile(r"data:image/svg\+xml;base64,([A-Za-z0-9+/=]+)")
DATA_FOTO = r"data:image/(?:png|jpeg|webp);base64,[A-Za-z0-9+/=]+"  # a photo or logo inside a drawing: pixels, never text
# inside an SVG only #ids, embedded photos and the embedded font may be pointed at; anything else is an outside load
VEN = re.compile(r"""(?<![\w-])href\s*=\s*(?=\S)(?!["']\s*(?:#|%s["']))|url\(\s*(?!['"]?\s*(?:#|data:font/woff2;base64,))|@import"""
                 % DATA_FOTO, re.I)
CDATA = re.compile(r"<!\[CDATA\[(.*?)\]\]>", re.S)
_CISLA = r"[\s\d.,+-]*"
KRESBA = {"d": re.compile(r"\s*(?:[Mm][MmLlHhVvCcSsQqTtAaZzEe\s\d.,+-]*)?"), "points": re.compile(_CISLA)}  # drawing numbers, never shown text
KRESBA["transform"] = KRESBA["gradienttransform"] = re.compile(
    r"\s*(?:(?:matrix|translate|scale|rotate|skewX|skewY)\s*\([\s\d.,eE+-]*\)[\s,]*)*")


class Page(HTMLParser):
    """Tags, attributes, text, tables and links of the page; text under a chrome class or tag is kept apart from plan
    text. `flat` is every text node in order with a newline at each block tag, so inline tags never split a match;
    a table cell is [text, badge text]; `cards` is the text of each card (a kontrakt.json section id); `chips` is
    the whole text of each first-step chip (.hs-w, or a stray .hs-d/.hs-c); `pole` is the ways chart (pole.py) as
    {field key: [[number, name, main]]}, None without a chart, and `zpusoby` the ways table rows in the same form.
    `sections`: the card ids of this page (kontrakt.json; default the full page's). They also say which page it is:
    `spec` is that page's part of the contract (kratce, else the full report's)."""
    CHROME_TAGS = {"header", "aside", "button", "title", "style", "script", "caption"}

    def __init__(self, sections=None):
        super().__init__(convert_charrefs=True)
        self.stack, self.tags, self.plan, self.all, self.flat, self.ids = [], [], [], [], [], set()
        self.bodies, self.tables, self.cell = {"style": [], "script": []}, [], False
        self.chrome_cls = set(KONTRAKT["chrome_classes"])
        self.cards, self.card, self.sections = {}, None, set(sections or KONTRAKT["sections"])
        self.spec = KONTRAKT["kratce"] if self.sections == set(KONTRAKT["kratce"]["sections"]) else KONTRAKT
        self.chips = []
        self.pole, self.zpusoby, self.way = None, [], None

    def chrome(self):
        return any(c for _, c, _ in self.stack)

    def _open(self, tag, attrs, void):
        a = dict(attrs)
        self.tags.append((tag, attrs, [t for t, _, _ in self.stack], [x for _, _, x in self.stack]))
        if a.get("id"):
            self.ids.add(a["id"])
        if tag not in INLINE:
            self.flat.append("\n")
        if tag in self.bodies:
            self.bodies[tag].append("")
        elif tag == "table":
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self.tables[-1].append([])
        elif tag in ("th", "td") and self.tables and self.tables[-1]:
            self.tables[-1][-1].append(["", ""])
            self.cell = True
        if tag in ("details", "section") and a.get("id") in self.sections and not void:
            self.card = (a["id"], len(self.stack))
            self.cards.setdefault(a["id"], [])
        cls = set((a.get("class") or "").split())
        if "hs-w" in cls or (cls & {"hs-d", "hs-c"} and not any("hs-w" in x for _, _, x in self.stack)):
            self.chips.append("")
        if cls & {"pole", "pc"} and self.pole is None:
            self.pole = {}
        if cls & {"pc", "zp-r"} and not void:
            self.way = ["", "", bool(cls & {"pc-on", "zp-on"})]
            if "pc" in cls:
                key = next((c[2:] for _, _, x in self.stack for c in x if c.startswith("k-")), "")
                self.pole.setdefault(key, []).append(self.way)
            else:
                self.zpusoby.append(self.way)
        c = tag in self.CHROME_TAGS or bool(cls & self.chrome_cls)
        if not void:
            self.stack.append((tag, c, cls))

    def handle_starttag(self, tag, attrs):
        self._open(tag, attrs, tag in VOID)

    def handle_startendtag(self, tag, attrs):
        self._open(tag, attrs, True)

    def handle_endtag(self, tag):
        if tag not in INLINE:
            self.flat.append("\n")
        if tag in ("th", "td"):
            self.cell = False
        if tag in ("li", "tr"):
            self.way = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break
        if self.card and len(self.stack) <= self.card[1]:
            self.card = None

    def handle_data(self, d):
        top = self.stack[-1][0] if self.stack else None
        if top in self.bodies:
            self.bodies[top][-1] += d
            return
        if top == "title":
            return
        self.all.append(d)
        self.flat.append(d)
        if self.card:
            self.cards[self.card[0]].append(d)
        if self.cell:
            c = self.tables[-1][-1][-1]
            c[0] += d
            if any("badge" in x for _, _, x in self.stack):
                c[1] += d
        if self.chips and any(x & {"hs-w", "hs-d", "hs-c"} for _, _, x in self.stack):
            self.chips[-1] += d
        if self.way is not None:
            for i, c in ((0, "zn"), (1, "zt")):
                if any(c in x for _, _, x in self.stack):
                    self.way[i] += d
        if not self.chrome():
            self.plan.append(d)

    def values(self):
        """Every attribute value as the browser reads it, without pure drawing numbers (`kresba`); an SVG data: picture
        as the texts and values inside it (`svg_texty`)."""
        for _, attrs, _, _ in self.tags:
            for k, v in attrs:
                m = DATA_SVG.fullmatch(v or "")
                if m:
                    yield from svg_texty(svg_kod(m.group(1)) or "")
                elif v and not v.startswith("data:") and not kresba(k, v):
                    yield v


def kresba(name, value):
    """True when the attribute is a drawing one and its value is nothing but drawing numbers."""
    rx = KRESBA.get(name)
    return rx is not None and rx.fullmatch(value) is not None


def svg_kod(b64):
    """The markup of a base64 SVG, or None when a check can't read all a browser would (not UTF-8, a DTD) or it points
    outside itself (`VEN`)."""
    try:
        s = base64.b64decode(b64, validate=True).decode("utf-8")
    except (binascii.Error, ValueError):
        return None
    return None if re.search(r"<!(?:DOCTYPE|ENTITY)", s, re.I) or "\0" in s or VEN.search(s) else s


class _Svg(HTMLParser):
    """The texts of 1 SVG: each element's text joined over its <tspan>s, once as written and once with a space between
    them (drawn apart), and each attribute value that is no pure drawing."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.kus = [], [""]

    def konec(self):
        self.out += [" ".join(x.split()) for x in {"".join(self.kus), " ".join(self.kus)}]
        self.kus = [""]

    def handle_starttag(self, tag, attrs):
        if tag != "tspan":
            self.konec()
        self.kus.append("")
        self.out += [v for k, v in attrs if v and not kresba(k, v) and not re.fullmatch(DATA_FOTO, v)]

    def handle_endtag(self, tag):
        if tag != "tspan":
            self.konec()
        self.kus.append("")

    def handle_data(self, d):
        self.kus[-1] += d

    handle_comment = handle_pi = unknown_decl = handle_decl = lambda self, d: self.out.append(d)


def svg_texty(markup):
    p = _Svg()
    p.feed(CDATA.sub(lambda m: escape(m.group(1)), markup))
    p.close()
    p.konec()
    return [x for x in p.out if x]


def pevne():
    """The short page's own fixed sentences, `spaced`, each cut where a number or a name is filled in (both languages)."""
    from . import kratce, kratce_fakta, kratce_slova, kratce_slova_dole, kratce_text
    out, rada = set(), [kratce_slova.CS, kratce_slova.SK, kratce_slova_dole.SLOVA, kratce_text.SLOVA, kratce_fakta.DATA,
                        kratce.KROKY, kratce.MISTA_MOST]
    while rada:
        x = rada.pop()
        if isinstance(x, str):
            out |= {spaced(shown_text(y)) for y in re.split(r"%[sd%]|\{\w+\}", x)}
        elif isinstance(x, (dict, list, tuple)):
            rada += x.values() if isinstance(x, dict) else x
    return out - {""}


def mimo(hay, needle, texts):
    """True when `needle` stands in `hay` as whole words anywhere outside the `texts`."""
    if not has(hay, needle):
        return False
    kryto = [m.span() for t in texts if needle in t for m in re.finditer(r"(?<!\w)%s(?!\w)" % re.escape(t), hay)]
    return any(not any(a <= m.start() and m.end() <= b for a, b in kryto)
               for m in re.finditer(r"(?<!\w)%s(?!\w)" % re.escape(needle), hay))


def b64sha(s):
    return base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode()


def squash(s):
    """Text without any whitespace, case-folded: the page's inline tags and no-break spaces never break a match."""
    return re.sub(r"[\s ]+", "", s or "").casefold()


def norm(s):
    """NFKC, then no format (Cf) character: a zero-width or soft-hyphen split never hides an address or a number."""
    return "".join(c for c in unicodedata.normalize("NFKC", s or "") if unicodedata.category(c) != "Cf")


def spaced(s):
    """norm + case-folded, no ** or ~~, 1 space per whitespace run, „44 %“ as „44%“ (typeset adds that space): for
    whole-word matching."""
    return re.sub(r"\s+", " ", norm(s).replace("**", "").replace("~~", "")).strip().casefold().replace(" %", "%")


def has(hay, needle):
    return re.search(r"(?<!\w)%s(?!\w)" % re.escape(needle), hay) is not None


def shown_text(md):
    """What the page shows for 1 piece of plan markdown (as `inl`): no stars, scores or bidi, links as `shows`."""
    def one(m):
        url, text = m.group(2) or m.group(0), m.group(1)
        tail = "." if url.endswith(".") else ""
        url = url[:-1] if tail else url
        return shows(url, text) + tail if safe_url(url) else m.group(0)
    s = md or ""
    s = unrated(s) if RATING.search(s) else s
    return BIDI.sub("", URL.sub(one, s)).replace("**", "").replace("~~", "")


def nums(s):
    return {re.sub(r"[  ]", "", n) for n in NUM.findall(s)}
