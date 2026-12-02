#!/usr/bin/env python3
"""Brand from the person's own web: obrazky_znacka.py <https://web> <folder>.

Prints JSON (name, texts, theme colour, most used colours, CSS colour variables, fonts) and saves
the best PNG/JPEG/WEBP logo as <folder>/znacka-logo.<ext>. Reads that page plus the stylesheets and
logo files it links, stdlib only. og:image is never the logo: it is a share banner, mostly a photo.
"""
import json, re, ssl, sys, time, urllib.parse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "kontrola"))
from stranka import MAX_REDIRECTS, REDIRECTS, Refused, krok  # noqa: E402  the one private-address guard (SEC-10)

HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
RGB = re.compile(r"rgba?\(\s*(\d{1,3})[ ,]+(\d{1,3})[ ,]+(\d{1,3})")
VAR = re.compile(r"(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{3,6}\b|rgba?\([^)]*\))")
FONT = re.compile(r"font-family\s*:\s*([^;}]+)")
TYPES = {b"\x89PNG": "png", b"\xff\xd8\xff": "jpg", b"RIFF": "webp"}


def get(url, limit=3_000_000):
    """(first `limit` bytes, final URL). Every hop goes through stranka's public-address check and pinned socket,
    10 s in total; a private, local or non-80/443 address raises Refused."""
    t0 = time.monotonic()
    for _ in range(MAX_REDIRECTS + 1):
        k = krok(url, t0, limit)
        if k.status in REDIRECTS and k.location:
            url = urllib.parse.urljoin(url, k.location)
            continue
        if k.status != 200:
            raise Refused("stránka vrátila %d" % k.status)
        return k.body, url
    raise Refused("moc přesměrování")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta, self.css, self.style, self.logos, self.text, self._tag = {}, [], [], [], [], ""

    def handle_starttag(self, tag, attrs):
        a, self._tag = {k: v or "" for k, v in attrs}, tag
        if tag == "meta" and a.get("content"):
            self.meta[(a.get("name") or a.get("property") or "").lower()] = a["content"]
        elif tag == "link":
            rel = a.get("rel", "").lower()
            if "stylesheet" in rel and a.get("href"):
                self.css.append(a["href"])
            elif "icon" in rel and a.get("href"):
                px = max((int(n) for n in re.findall(r"(\d+)x\d+", a.get("sizes", "").lower())), default=0)
                self.logos.append(((1, 0) if "apple" in rel else (2, -px), a["href"]))
        elif tag == "img" and "logo" in " ".join((a.get("src", ""), a.get("class", ""), a.get("alt", ""), a.get("id", ""))).lower():
            self.logos.append(((0, 0), a.get("src", "")))
        if a.get("style"):
            self.style.append(a["style"])

    def handle_data(self, data):
        if self._tag == "style":
            self.style.append(data)
        elif self._tag in ("title", "h1", "h2", "h3", "p", "a", "button", "li") and data.strip():
            self.text.append(re.sub(r"\s+", " ", data.strip()))


def _hex(s):
    m = HEX.fullmatch(s.strip())
    if m:
        h = m.group(1)
        return "#" + (h if len(h) == 6 else "".join(c * 2 for c in h)).upper()
    m = RGB.match(s.strip())
    return "#%02X%02X%02X" % tuple(min(int(x), 255) for x in m.groups()) if m else None


def brand(url, folder):
    html, url = get(url)
    p = Page()
    p.feed(html.decode("utf-8", "replace"))
    css = "\n".join(p.style)
    for href in p.css[:4]:
        try:
            css += "\n" + get(urllib.parse.urljoin(url, href), 1_500_000)[0].decode("utf-8", "replace")
        except Exception:
            pass
    found = [_hex(m.group(0)) for m in HEX.finditer(css)] + [_hex(m.group(0)) for m in RGB.finditer(css)]
    fonts = Counter(f.split(",")[0].strip(" '\"") for f in FONT.findall(css) if "var(" not in f)
    logo, svg = None, None
    for _, src in sorted(p.logos, key=lambda x: x[0]):
        full = urllib.parse.urljoin(url, src)
        if ".svg" in full.lower():
            svg = svg or full
            continue
        try:
            data = get(full, 5_000_000)[0]
        except Exception:
            continue
        ext = next((t for sig, t in TYPES.items() if data.startswith(sig)), None)
        if ext and len(data) > 500:
            logo = Path(folder) / ("znacka-logo." + ext)
            logo.parent.mkdir(parents=True, exist_ok=True)
            logo.write_bytes(data)
            break
    return {"source": url, "name": p.meta.get("og:site_name") or (p.text[0] if p.text else ""),
            "description": p.meta.get("description") or p.meta.get("og:description", ""),
            "theme_color": _hex(p.meta.get("theme-color", "")),
            "colors_most_used": [c for c, _ in Counter(c for c in found if c).most_common(12)],
            "css_color_variables": {k: _hex(v) for k, v in VAR.findall(css)[:30] if _hex(v)},
            "fonts": [f for f, _ in fonts.most_common(4) if f],
            "logo": logo.name if logo else None, "logo_svg_only": svg if not logo else None,
            "texts": " | ".join(dict.fromkeys(p.text))[:2500]}


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # Windows pipes are cp1250/cp1252
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) != 3:
        sys.exit("Použití (ve Windows python místo python3):\npython3 obrazky_znacka.py https://tvuj-web.cz <složka>")
    try:
        print(json.dumps(brand(sys.argv[1], sys.argv[2]), ensure_ascii=False, indent=1))
    except Refused as x:
        sys.exit("Web se nepodařilo načíst (%s). Pokračuj bez značky." % x)
    except Exception as x:
        if isinstance(getattr(x, "reason", x), ssl.SSLCertVerificationError):
            from obrazky_openrouter import CERT, explain
            sys.exit(explain(CERT, None))
        sys.exit("Web se nepodařilo načíst (%s). Pokračuj bez značky." % type(x).__name__)
