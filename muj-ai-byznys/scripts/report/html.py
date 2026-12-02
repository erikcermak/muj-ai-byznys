"""Markup pieces of the page: escaping, plan markdown inline, safe links, Czech no-break spaces, pictures, rows, grids.

Every plan string reaches the page through `inl` (no stars or scores, escaped, bold, struck, links) and every picture
through `Pics`; nothing here reads Pillow. Links: https only, ASCII host, no IP (WHATWG numeric host), port, userinfo or
punycode; a link shows its own site (P4 SEC-2); an unsafe link stays plain text.
"""
import base64, html, json, re, struct
from pathlib import Path
from urllib.parse import urlsplit

BIDI = re.compile("[\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]")
NBSP = "\u00a0"
URL = re.compile(r"\[([^\]]+)\]\((https://[^)\s]+)\)|https://[^\s,)]+")
NUMERIC_LABEL = re.compile(r"[0-9]+|0[xX][0-9a-fA-F]*")
REL = "nofollow noopener noreferrer"
SCORE = r"\(\d{1,2}(?:,\d)? z (?:5|10)\)"
RATING = re.compile(r"\s*[★☆]+\s*|\s*" + SCORE)
IMAGE_MAGIC = {".png": (b"\x89PNG\r\n\x1a\n",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",), ".webp": (b"RIFF",)}
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml", ".webp": "image/webp"}
NAME = re.compile(r"[a-z]-[0-9A-Za-z][0-9A-Za-z._-]{0,80}\.(?:png|jpe?g|webp)")  # always fullmatch


def esc(s):
    """Attribute- and text-safe; bidi controls go (SEC-10)."""
    return html.escape(BIDI.sub("", s or ""), quote=True)


def _text(t):
    t = html.escape(BIDI.sub("", t), quote=False)
    return re.sub(r"~~(.+?)~~", r"<s>\1</s>", re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t))


def site(url):
    """„kidseatincolor.com“: what a link shows when the plan gives it no label."""
    return re.sub(r"^www\.", "", urlsplit(url).hostname or "")


def numeric_host(host):
    """WHATWG „ends in a number“: a browser reads 127.1, 0177.0.0.1, 0x7f.0.0.1 and 1.2.3.4. as an IPv4 address."""
    labels = host.split(".")
    if len(labels) > 1 and labels[-1] == "":
        labels.pop()
    return NUMERIC_LABEL.fullmatch(labels[-1]) is not None


def safe_url(url):
    """True for an https URL the page may link: ASCII host with a dot, no IP, port, userinfo or punycode."""
    try:
        u = urlsplit(url)
        port = u.port
    except ValueError:
        return False
    host = u.hostname or ""
    if u.scheme != "https" or port is not None or u.username or u.password or not host or "." not in host:
        return False
    if not host.isascii() or "xn--" in host or BIDI.search(url) or re.search(r"[\s\"'<>\\]", url):
        return False
    return ":" not in host and not numeric_host(host)


def shows(url, text=None):
    """What a link shows: its own site; the plan's label only when it is that same site written out (P4 SEC-2)."""
    s, t = site(url), (text or "").strip()
    return t if t and re.sub(r"^www\.", "", t.lower()) == s else s


def link(url, text=None):
    """A grey source link showing `shows(url, text)` in a new tab, or None when the URL is unsafe."""
    if not safe_url(url):
        return None
    return '<a href="%s" target="_blank" rel="%s">%s</a>' % (esc(url), REL, esc(shows(url, text)))


def inl(s):
    """Plan markdown inline -> markup: no stars or scores, **bold**, ~~struck~~, every https URL as a grey link."""
    s = unrated(s) if RATING.search(s or "") else s
    out, pos = [], 0
    for m in URL.finditer(s or ""):
        url, text, tail = m.group(2) or m.group(0), m.group(1), ""
        if url.endswith("."):
            url, tail = url[:-1], "."
        a = link(url, text)
        if a is None:
            continue
        out += [_text(s[pos:m.start()]), '<span class="src">%s</span>%s' % (a, tail)]
        pos = m.end()
    return "".join(out + [_text((s or "")[pos:])])


def unlink(model, ok):
    """(model, demoted urls): every safe plan link `ok(url)` rejects becomes the plain text it would show (`shows`), so
    the hosted page names the site but links nowhere. Same URL grammar as `inl`; the model is copied, not changed."""
    gone = []

    def text(s):
        def one(m):
            url, label = m.group(2) or m.group(0), m.group(1)
            tail = "." if url.endswith(".") else ""
            url = url[:-1] if tail else url
            if not safe_url(url) or ok(url):
                return m.group(0)
            gone.append(url)
            return shows(url, label) + tail
        return URL.sub(one, s)

    def walk(x):
        if isinstance(x, str):
            return text(x)
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        if isinstance(x, (list, tuple)):
            return type(x)(walk(v) for v in x)
        return x
    return walk(model), list(dict.fromkeys(gone))


def unrated(s):
    """Owner drop list: no stars and no „(2 z 5)“ score reaches the reader."""
    t = RATING.sub(lambda m: " " if m.group(0).strip()[:1] in "★☆" else "", s or "")
    return re.sub(r" +([.,;:])", r"\1", re.sub(r"  +", " ", t)).strip()


def typeset(body):
    """Czech line breaks: no 1-letter word at a line end, no number apart from the word, unit or % after it, no „2.“
    apart from its word; only text between tags, never inside a URL."""
    def fix(m):
        t = m.group(1)
        t = re.sub(r"(?<![\w])([ksvzouaiKSVZOUAI]) ", r"\1" + NBSP, t)
        t = re.sub(r"(\d) (?=\d{3}(?!\d))", r"\1" + NBSP, t)
        t = re.sub(r"\b(\d+) (?=[^\W\d_]|[%$×÷=])", r"\1" + NBSP, t)
        t = re.sub(r"(?<![^\s(„])(\d+(?:,\d+)?)%(?!\w)", r"\1" + NBSP + "%", t)
        # Lowercase only: „asi 14. Pak“ ends a sentence and „24. 12.“ is a date.
        return ">" + re.sub(r"\b(\d+)\. (?=[a-záäčďéěíĺľňóôřŕšťúůýž])", r"\1." + NBSP, t) + "<"
    return re.sub(r">([^<]+)<", fix, body)


# ---------------------------------------------------------------- pictures


def size(path):
    """(width, height) of a PNG, JPEG or SVG file, or None; read from the bytes, no Pillow."""
    b = Path(path).read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i < len(b) - 9:
            seg, ln = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
            if seg in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + ln
    m = re.search(rb'viewBox="[\d.\s-]*?([\d.]+)\s+([\d.]+)"', b[:2000])
    return (round(float(m.group(1))), round(float(m.group(2)))) if m else None


def is_image(f):
    """A real PNG/JPEG/WebP/SVG by its bytes, not only its name (SEC-3)."""
    b = f.read_bytes()[:1024]
    if f.suffix.lower() == ".svg":
        return re.match(rb"\s*(?:<\?xml[^>]*>\s*)?(?:<!--.*?-->\s*)*<svg\b", b, re.S) is not None
    ok = any(b.startswith(x) for x in IMAGE_MAGIC.get(f.suffix.lower(), ()))
    return ok and (f.suffix.lower() != ".webp" or b[8:12] == b"WEBP")


def pictures(obrazky, letter, root=None):
    """Every picture of 1 offer in manifest order, the cover first. A file outside `root`, a missing file or a
    non-image is skipped (SEC-3). Returns [{file, caption, letter}]."""
    d = Path(obrazky) / letter.lower() if obrazky else None
    mf = d / "manifest.json" if d else None
    if not mf or not mf.is_file():
        return []
    try:
        m = json.loads(mf.read_text(encoding="utf-8"))
    except ValueError:
        return []
    if not isinstance(m, dict):
        return []
    base = Path(root or obrazky).resolve()
    out = []
    for im in m.get("images") or []:
        name = str(im.get("file") or "") if isinstance(im, dict) else ""
        f = (d / name).resolve()
        if not name or not f.is_relative_to(base) or not f.is_file() or f.suffix.lower() not in MIME or not is_image(f):
            continue
        out.append({"file": str(f), "caption": str(im.get("caption") or ""), "letter": letter.lower()})
    return out


class Pics:
    """Picture sources: files copied to OUT/img as `<letter>-<name>` (hosted), or data: URIs (standalone, and SVG)."""

    def __init__(self, out, standalone=False):
        self.out, self.standalone, self.copies = Path(out), standalone, {}

    def src(self, pic):
        p = Path(pic["file"])
        name = "%s-%s" % (pic["letter"], p.name)
        if self.standalone or p.suffix.lower() == ".svg" or not NAME.fullmatch(name):
            return "data:%s;base64,%s" % (MIME[p.suffix.lower()], base64.b64encode(p.read_bytes()).decode())
        self.copies[name] = p
        return "img/" + name

    def img(self, pic, cls=""):
        wh = size(pic["file"])
        dims = ' width="%d" height="%d"' % wh if wh else ""
        c = ' class="%s"' % cls if cls else ""
        return '<img src="%s"%s alt="%s"%s>' % (self.src(pic), dims, esc(pic["caption"]), c)

    def write(self):
        if self.copies:
            (self.out / "img").mkdir(parents=True, exist_ok=True)
            for name, src in self.copies.items():
                (self.out / "img" / name).write_bytes(src.read_bytes())


# ---------------------------------------------------------------- blocks


def li(row):
    """{label, text, subs} -> 1 list item; the label is bold with a colon, subs are 1 nested list."""
    subs = row.get("subs") or []
    sub = "<ul>" + "".join(li(s) for s in subs) + "</ul>" if subs else ""
    val = inl(row.get("text") or "")
    if row.get("label") is None:
        return "<li>%s%s</li>" % (val, sub)
    return "<li><b>%s:</b> %s%s</li>" % (_text(row["label"]), val, sub)


def bar(pay, value):
    """Value vs what the client pays in the 1st year as a thin bar; full when paying reaches the value (nothing saved)."""
    pct = min(100.0, round(100 * pay / value, 1)) if value else 0.0
    return ('<svg class="bar" viewBox="0 0 100 8" preserveAspectRatio="none" aria-hidden="true">'
            '<rect width="100" height="8" rx="4" fill="#dbeafe"/><rect width="%s" height="8" rx="4" fill="#2563eb"/></svg>' % pct)


def grid(g, pics):
    """1 grid component: a real table, column `hl` highlighted, the price row (`price`) big."""
    hl = g.get("hl")

    def cls(i):
        return ' class="hl"' if i == hl else ""
    head = '<th class="corner" scope="col"><span class="sr">Řádek</span></th>'
    for i, col in enumerate(g["cols"]):
        pic = pics.img(col["pic"]) if col.get("pic") else ""
        badge = '<span class="badge">%s</span>' % esc(col["badge"]) if col.get("badge") else ""
        head += '<th scope="col"%s>%s%s%s</th>' % (cls(i), pic, badge, inl(col["name"]))
    body = ""
    for r in g["rows"]:
        tr = ' class="price"' if r["label"] == g.get("price") else ""
        tds = "".join("<td%s>%s%s</td>" % (cls(i), inl(c["md"]), bar(*c["bar"]) if c.get("bar") else "")
                      for i, c in enumerate(r["cells"]))
        body += '<tr%s><th scope="row">%s</th>%s</tr>\n' % (tr, inl(r["label"]), tds)
    cap = esc(g["caption"])
    return ('<div class="grid-wrap" role="region" aria-label="%s, posuň do strany" tabindex="0">'
            '<table class="grid"><caption class="sr">%s</caption><thead><tr>%s</tr></thead>'
            "<tbody>\n%s</tbody></table></div>" % (cap, cap, head, body))


def blocks(items, pics):
    """[{kind: rows|grp|note|pics|grid, …}] -> markup, 1 block per line."""
    out = []
    for b in items:
        k = b["kind"]
        if k == "rows":
            out.append('<ul class="rows">' + "".join(li(r) for r in b["rows"]) + "</ul>")
        elif k == "grp":
            out.append('<p class="grp">%s</p>' % inl(b["text"]))
        elif k == "note":
            out.append('<p class="note">%s</p>' % inl(b["text"]))
        elif k == "pics":
            out.append('<div class="pics">' + "".join(pics.img(p) for p in b["pics"]) + "</div>")
        elif k == "grid":
            out.append(grid(b, pics))
    return "\n".join(out)
