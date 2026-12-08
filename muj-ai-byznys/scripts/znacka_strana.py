"""The person's web page read for its brand (obrazky_znacka.py, online and offline): no fetch here.

Page: meta, stylesheet links, inline styles, logo candidates (icons, then <header>/<nav>/home-link images; never footer,
clients, partners, payment marks), texts. kandidati: ≤MAX_LOGOS on the site's host, never SVG. socialni: a profile link.
"""
import re
import urllib.parse
from collections import Counter
from html.parser import HTMLParser

import znacka

MAX_LOGOS = 6
SKIP = re.compile(r"client|klient|partner|payment|platb|sponsor|sponzor|referenc|visa|mastercard|maestro|paypal|gopay|"
                  r"certifik|award|oceněn", re.I)
SOCIAL = {"facebook.com", "fb.com", "instagram.com", "linktr.ee", "tiktok.com", "youtube.com", "youtu.be", "linkedin.com",
          "x.com", "twitter.com", "threads.net", "pinterest.com", "beacons.ai", "linkin.bio", "bio.link"}

def host(url):
    h = (urllib.parse.urlsplit(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


class Page(HTMLParser):
    def __init__(self, url=""):
        super().__init__(convert_charrefs=True)
        self.host = host(url)
        self.meta, self.css, self.style, self.logos, self.text, self._tag = {}, [], [], [], [], ""
        self.open, self._a, self.inline = Counter(), [], []

    def handle_starttag(self, tag, attrs):
        a, self._tag = {k: v or "" for k, v in attrs}, tag
        if tag in ("header", "nav", "footer"):
            self.open[tag] += 1
        elif tag == "a":
            h = a.get("href", "").strip()
            u = urllib.parse.urlsplit(h)
            self._a.append(bool(h) and not h.startswith("#") and u.path in ("", "/", "/index.html") and (not u.netloc or host(h) == self.host))
        elif tag == "meta" and a.get("content"):
            self.meta[(a.get("name") or a.get("property") or "").lower()] = a["content"]
        elif tag == "link":
            rel = a.get("rel", "").lower()
            if "stylesheet" in rel and a.get("href"):
                self.css.append(a["href"])
            elif "icon" in rel and a.get("href"):
                px = max((int(n) for n in re.findall(r"(\d+)x\d+", a.get("sizes", "").lower())), default=0)
                self.logos.append(((0, 0) if "apple" in rel else (1, -px) if px >= 64 else (4, -px), a["href"]))
        elif tag == "img" and a.get("src"):
            what = " ".join(a.get(k, "") for k in ("src", "alt", "class", "id", "title"))
            logo = "logo" in what.lower()
            if not self.open["footer"] and not SKIP.search(what):
                if self.open["header"] or self.open["nav"] or any(self._a):
                    self.logos.append(((2, 0 if logo else 1), a["src"]))
                elif logo:
                    self.logos.append(((3, 0), a["src"]))
        if a.get("style"):
            self.style.append(a["style"])
        if tag in ("html", "body"):  # the page's own background decides the scheme
            self.inline.append(a.get("style", ""))

    def handle_endtag(self, tag):
        if tag in ("header", "nav", "footer") and self.open[tag]:
            self.open[tag] -= 1
        elif tag == "a" and self._a:
            self._a.pop()

    def handle_data(self, data):
        if self._tag == "style":
            self.style.append(data)
        elif self._tag in ("title", "h1", "h2", "h3", "p", "a", "button", "li") and data.strip():
            self.text.append(znacka.cisty(data))


def cti(body):
    """Page bytes as text: UTF-8, else the page's own charset, else cp1250 (Czech pages)."""
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        m = re.search(rb"charset=[\"']?([\w-]{2,20})", body[:4096], re.I)
        for enc in [m.group(1).decode("ascii")] if m else []:
            try:
                return body.decode(enc)
            except (LookupError, UnicodeDecodeError):
                pass
        return body.decode("cp1250", "replace")


def strana(html, url):
    p = Page(url)
    p.feed(html)
    p.close()
    return p


def styly(p, url):
    """The ≤4 stylesheet URLs brand() reads, in order."""
    return [urllib.parse.urljoin(url, h) for h in p.css[:4]]


def kandidati(p, url):
    """The ≤MAX_LOGOS logo URLs to try, best first: http(s), on the site's host, never SVG."""
    own, out = host(url), []
    for _, src in sorted(p.logos, key=lambda x: x[0]):
        full = urllib.parse.urljoin(url, src.strip())
        u = urllib.parse.urlsplit(full)
        if u.scheme in ("http", "https") and host(full) == own and not u.path.lower().endswith(".svg") and full not in out:
            out.append(full)
    return out[:MAX_LOGOS]


def socialni(url):
    """A social profile or link-in-bio page: its brand is the platform's."""
    h = host(url)
    return any(h == s or h.endswith("." + s) for s in SOCIAL)
