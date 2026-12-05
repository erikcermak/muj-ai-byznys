"""A fetched page's HTML as plain text for stranka.py: _extract(raw, charset) -> (title, text, brand, cut).

Script/style/svg… skipped, table cells kept apart („ | “), Cc/Cf dropped (shoda.cisty), text cut at MAX_TEXT_CHARS.
"""
import html.parser
import re
from collections import Counter

from shoda import cisty

MAX_TEXT_CHARS = 20000


class _Text(html.parser.HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "template", "iframe"}
    HEAD_ONLY = {"head", "title", "meta", "link", "base", "style", "script", "noscript", "template", "html"}
    BLOK = {**dict.fromkeys("p br li dt dd h1 h2 h3 h4 h5 h6 div section tr".split(), "\n"), "td": " | ",
            "th": " | "}  # M1: cells never glue

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth, self.parts, self.title, self.meta, self._in_title = 0, [], "", {}, False
        self.in_head = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "head":
            self.in_head = True
        elif self.in_head and tag not in self.HEAD_ONLY:
            self.in_head = False  # no </head>: the first body tag ends it
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            k = (a.get("name") or a.get("property") or "").lower()
            if k in ("description", "theme-color", "og:site_name", "og:description") and a.get("content"):
                self.meta[k] = a["content"][:300]
        if tag in self.SKIP:
            self.depth += 1
        elif tag in self.BLOK:
            self.parts.append(self.BLOK[tag])

    def handle_endtag(self, tag):
        if tag == "head":
            self.in_head = False
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP and self.depth:
            self.depth -= 1
        elif self.BLOK.get(tag) == "\n":
            self.parts.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self.depth:
            self.in_head = self.in_head and not data.strip()
            if not self.in_head:
                self.parts.append(data if data.strip() else " ")


def _extract(raw, charset):
    doc = raw.decode(charset or "utf-8", errors="replace")
    t = _Text()
    t.feed(doc)
    text = re.sub(r"[ \t\r\f\v]+", " ", cisty("".join(t.parts)))
    text = re.sub(r"(?m)^ ?\| ", "", re.sub(r" *\n\s*", "\n", text)).strip()
    colors = Counter(c.upper() for c in re.findall(r"#[0-9a-fA-F]{6}\b", doc))
    brand = dict(t.meta, top_hex_colors=[c for c, _ in colors.most_common(8)])
    return cisty(t.title).strip()[:200], text[:MAX_TEXT_CHARS], brand, len(text) > MAX_TEXT_CHARS
