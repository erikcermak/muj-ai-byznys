"""The one door for HTML Claude writes (web.html, the demo): parse against an allowlist and rebuild it.

Invariant: clean_html returns a page rebuilt from the tokens it checked, headed by a strict CSP, with
no script, handler, form, frame, refresh, comment or outside load but Google Fonts CSS and the brief's
own files. The gallery frames and links only that rebuilt copy, so the page shown is the page checked.
"""
import html, re
from html.parser import HTMLParser

MAX_BYTES = 512 * 1024
CSP = ("default-src 'none'; img-src 'self' data: file:; style-src 'unsafe-inline' https://fonts.googleapis.com; "
       "font-src https://fonts.gstatic.com; base-uri 'none'; form-action 'none'")
TAGS = set("""html head body title style meta link main header footer nav section article aside div span p h1 h2 h3
h4 h5 h6 a strong b em i small br hr ul ol li img figure figcaption blockquote details summary button label table
thead tbody tr th td sup sub mark svg g path circle ellipse rect line polyline polygon defs lineargradient
radialgradient stop clippath mask""".split())
VOID = {"meta", "link", "br", "hr", "img"}
GLOBAL = {"class", "id", "lang", "dir", "role", "title", "hidden", "style"}
PER = {"a": {"href"}, "img": {"src", "alt", "width", "height", "loading", "decoding"}, "details": {"open"},
       "th": {"colspan", "rowspan"}, "td": {"colspan", "rowspan"}, "button": {"type"}, "html": {"lang"},
       "meta": {"charset", "name", "content"}, "link": {"rel", "href", "crossorigin"}}
SVG = set("""xmlns viewbox width height d cx cy r rx ry x y x1 y1 x2 y2 fx fy points fill stroke stroke-width
stroke-linecap stroke-linejoin stroke-miterlimit stroke-dasharray stroke-dashoffset fill-rule clip-rule opacity
fill-opacity stroke-opacity transform offset stop-color stop-opacity gradientunits gradienttransform clip-path
mask aria-hidden focusable""".split())
SVG_TAGS = {"svg", "g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon", "defs", "lineargradient",
            "radialgradient", "stop", "clippath", "mask"}
FONT_CSS = re.compile(r"https://fonts\.googleapis\.com/css2?\?[\w%&=:;,.+@-]+")
CSS_BAD = re.compile(r"<|\\|@import|@font-face|@namespace|image-set|expression\s*\(|behavior|-moz-binding|"
                     r"content\s*:\s*(\"[^\"]|'[^'])", re.I)
CSS_URL = re.compile(r"url\(\s*([\"']?)\s*(.*?)\s*\1\s*\)", re.I | re.S)
WORDS = ("alt", "title", "aria-label")


def _url(v):
    return re.sub(r"[\s\x00-\x1f]", "", v or "")


class _Page(HTMLParser):
    def __init__(self, files):
        super().__init__(convert_charrefs=True)
        self.files, self.out, self.err, self.words, self.css = files, [], [], [], []
        self.stack, self.viewport, self.ids = [], False, set()

    def _bad(self, why):
        if why not in self.err:
            self.err.append(why)

    def _css(self, s):
        m = CSS_BAD.search(s)
        if m:
            return self._bad("CSS obsahuje „%s“ (bez \\, @import, @font-face, image-set a textu v content:)" % m.group(0)[:20])
        for _, u in CSS_URL.findall(s):
            if not (u.startswith("data:image/") or u in self.files):
                self._bad("CSS url(%s) nesmí, jen obrázky z briefu" % u[:40])
        if re.search(r"url\s*\(", CSS_URL.sub("", s), re.I):
            self._bad("CSS má url( bez závorky na konci")
        self.css.append(s)

    def _attr(self, tag, k, v):
        """Czech reason why this attribute may not stay, or None."""
        svg = tag in SVG_TAGS
        if k.startswith("on") or (k not in GLOBAL | PER.get(tag, set()) | (SVG if svg else set()) and not k.startswith("aria-")):
            return "<%s> nesmí mít atribut „%s“" % (tag, k)
        u = _url(v).lower()
        if "javascript:" in u or "vbscript:" in u or ("data:" in u and not u.startswith("data:image/")):
            return "<%s %s> nesmí vést na „%s“" % (tag, k, v[:30])
        if k == "href" and tag == "a" and not (u.startswith("#") or (u.startswith("mailto:") and "@" in u)):
            return "odkaz „%s“ nesmí, jen #kotva nebo mailto: s adresou" % v[:40]
        if k == "src" and not (u.startswith("data:image/") or _url(v) in self.files):
            return "obrázek „%s“ nesmí, jen obrázky z briefu" % v[:40]
        if tag == "link" and ((k == "rel" and v != "stylesheet") or (k == "href" and not FONT_CSS.fullmatch(_url(v)))):
            return "<link> jen rel=\"stylesheet\" s Google Fonts"
        if tag == "meta" and ((k == "name" and v != "viewport") or (k == "content" and "width=device-width" not in v)):
            return "<meta> jen charset nebo name=\"viewport\""
        return None

    def handle_starttag(self, tag, attrs, end=False):
        if tag not in TAGS:
            return self._bad("<%s> nesmí (bez skriptů, formulářů, rámců a médií)" % tag)
        keep = []
        for k, v in attrs:
            v = "" if v is None else v
            why = self._attr(tag, k, v)
            if why:
                self._bad(why)
                continue
            if k == "style":
                self._css(v)
            if k in ("fill", "stroke", "stop-color"):
                self.css.append(v)
            if k in WORDS:
                self.words.append(v)
            if k == "id":
                self.ids.add(v)
            keep.append(' %s="%s"' % (k, html.escape(v, quote=True)))
        if tag == "meta" and dict(attrs).get("name") == "viewport":
            self.viewport = True
        if tag == "meta" and not keep:
            return
        self.out.append("<%s%s%s>" % (tag, "".join(keep), " /" if end and tag in SVG_TAGS else ""))
        if not end and tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs, end=True)

    def handle_endtag(self, tag):
        if tag in TAGS and tag not in VOID and tag in self.stack:
            while self.stack:
                t = self.stack.pop()
                self.out.append("</%s>" % t)
                if t == tag:
                    break

    def handle_data(self, data):
        if self.stack and self.stack[-1] == "style":
            self._css(data)
            self.out.append(data)
        else:
            self.words.append(data)
            self.out.append(html.escape(data, quote=False))


def clean_html(raw, files=frozenset()):
    """(rebuilt page, Czech problems, visible words, CSS colour sources, has viewport, ids)."""
    p = _Page(set(files))
    p.feed(raw)
    p.close()
    while p.stack:
        p.out.append("</%s>" % p.stack.pop())
    words = [" ".join(w.split()) for w in p.words if w.split()]
    csp = '<meta http-equiv="Content-Security-Policy" content="%s">' % html.escape(CSP)  # first: the parser puts it in head
    return "<!doctype html>\n" + csp + "".join(p.out) + "\n", p.err, words, p.css, p.viewport, p.ids
