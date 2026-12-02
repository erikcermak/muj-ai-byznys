#!/usr/bin/env python3
"""The one page fetcher: fetch a URL safely and save its text for the checker.

stranka.py URL … [--slozka <zdroje>]  ->  <zdroje>/<klic>.txt + index.json. With --najdi <zdroje>/hledam.txt also
1 evidence row per hit; sentences never pass the shell, the file is deleted once read (exit 2 if it is elsewhere).
fetch(url) -> dict(ok, url, status, title, text, brand, truncated, cut_at_1mb, error), never raises.
uloz(url, slozka): najdi.py's door for 1 URL. krok(url, t0, limit, typy): 1 guarded hop (obrazky_znacka).
Invariants: http/https on 80/443; each hop (≤ 3 redirects) re-resolved, refused unless ALL addresses are public,
connected to the checked IP; ≤ 1 MB; 10 s from t0, a watchdog shuts the socket (drips too; not DNS); text/html;
no cookies, auth or key; 20 000 chars kept, Cc/Cf dropped.
"""
import argparse, hashlib, html.parser, http.client, ipaddress, re, socket, ssl, sys, threading, time
from collections import Counter, namedtuple
from contextlib import suppress
from pathlib import Path
from urllib.parse import urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from najdi import CAS, NEPRELOZENO, SLOZKA, kod, najdi, radky  # noqa: E402  the save + evidence door (najdi.py)
from shoda import cisty  # noqa: E402

MAX_BYTES = 1024 * 1024
DEADLINE_S = 10.0
MAX_REDIRECTS = 3
MAX_TEXT_CHARS = 20000
MIN_TEXT_CHARS = 200
READ_BYTES = 16384
HTML_TYPES = ("text/html", "application/xhtml+xml")
UA = "Mozilla/5.0 (compatible; muj-ai-byznys)"
REDIRECTS = (301, 302, 303, 307, 308)
HLEDAM = "hledam.txt"
Krok = namedtuple("Krok", "status location content_type body big")


class Refused(Exception):
    pass


def _public_ips(host, port):
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise Refused(NEPRELOZENO)
    ips = []
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        if not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback or ip.is_link_local or ip.is_private:
            raise Refused("adresa není veřejná")  # one private answer poisons the whole name
        ips.append(str(ip))
    if not ips:
        raise Refused(NEPRELOZENO)
    return ips


def _check(url):
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise Refused("jen http a https")
    if p.username or p.password:
        raise Refused("adresa s heslem")
    port = p.port or (443 if p.scheme == "https" else 80)
    if port not in (80, 443):
        raise Refused("jen porty 80 a 443")
    host = p.hostname.rstrip(".").lower()
    try:
        ipaddress.ip_address(host)
        literal = True
    except ValueError:
        literal = False
    return p, host, port, _public_ips(host, port), literal


class _Hlidac:
    """Shuts the hop's sockets at the deadline: a byte drip resets every per-read timeout."""

    def __init__(self, s):
        self.socks, self.fired = [], False
        self.t = threading.Timer(s, self._fire)
        self.t.daemon = True
        self.t.start()

    def add(self, sock):
        self.socks.append(sock.dup())  # survives wrap_socket; shutdown reaches the shared connection
        if self.fired:
            self._fire()

    def _fire(self):
        self.fired = True
        for s in list(self.socks):
            with suppress(OSError):
                s.shutdown(socket.SHUT_RDWR)

    def stop(self):
        self.t.cancel()
        for s in self.socks:
            s.close()


class _PinnedHTTP(http.client.HTTPConnection):
    def __init__(self, host, ip, port, timeout, hlidac):
        super().__init__(host, port, timeout=timeout)
        self._ip, self._h = ip, hlidac

    def connect(self):
        self.sock = socket.create_connection((self._ip, self.port), self.timeout)
        self._h.add(self.sock)


class _PinnedHTTPS(_PinnedHTTP):
    def connect(self):
        super().connect()  # the watchdog holds the raw socket, so a stalled handshake ends too
        self.sock = ssl.create_default_context().wrap_socket(self.sock, server_hostname=self.host)


def _left(t0):
    left = DEADLINE_S - (time.monotonic() - t0)
    if left <= 0:
        raise Refused(CAS)
    return left


def _get(url, t0, hlidac):
    p, host, port, ips, _ = _check(url)
    cls = _PinnedHTTPS if p.scheme == "https" else _PinnedHTTP
    conn = cls(host, ips[0], port, _left(t0), hlidac)
    path = (p.path or "/") + ("?" + p.query if p.query else "")
    conn.request("GET", path, headers={"Host": p.netloc.split("@")[-1], "User-Agent": UA,
                                       "Accept": "text/html,application/xhtml+xml", "Accept-Encoding": "identity"})
    return conn, conn.getresponse()


def _read_capped(resp, t0, limit=MAX_BYTES):
    """(first `limit` bytes of the body, True when more was left unread)."""
    buf, read = bytearray(), getattr(resp, "read1", None) or resp.read
    while len(buf) < limit:
        _left(t0)
        chunk = read(min(READ_BYTES, limit - len(buf)))
        if not chunk:
            return bytes(buf), False
        buf += chunk
    _left(t0)
    return bytes(buf), bool(resp.read(1))


def krok(url, t0, limit=MAX_BYTES, typy=None):
    """1 GET hop under the address guard and the t0 deadline; raises Refused/OSError/HTTPException.
    A non-200 reply has no body; `typy` refuses another Content-Type before the body is read."""
    h = _Hlidac(_left(t0))
    try:
        conn, resp = _get(url, t0, h)
        try:
            if h.fired:  # a shut socket reads as a clean end
                raise Refused(CAS)
            ctype = resp.getheader("Content-Type") or ""
            if resp.status != 200:
                return Krok(resp.status, resp.getheader("Location"), ctype, b"", False)
            if typy and ctype.split(";")[0].strip().lower() not in typy:
                raise Refused("není to HTML stránka")
            k = Krok(200, None, ctype, *_read_capped(resp, t0, limit))
            if h.fired:
                raise Refused(CAS)
            return k
        finally:
            conn.close()
    except (OSError, http.client.HTTPException) as e:
        if h.fired:
            raise Refused(CAS) from e
        raise
    finally:
        h.stop()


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
            self.in_head = False  # HTML may leave out </head>: the first body tag (or text) ends it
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
                self.parts.append(data if data.strip() else " ")  # whitespace between tags


def _extract(raw, charset):
    doc = raw.decode(charset or "utf-8", errors="replace")
    t = _Text()
    t.feed(doc)
    text = re.sub(r"[ \t\r\f\v]+", " ", cisty("".join(t.parts)))
    text = re.sub(r"(?m)^ ?\| ", "", re.sub(r" *\n\s*", "\n", text)).strip()
    colors = Counter(c.upper() for c in re.findall(r"#[0-9a-fA-F]{6}\b", doc))
    brand = dict(t.meta, top_hex_colors=[c for c, _ in colors.most_common(8)])
    return cisty(t.title).strip()[:200], text[:MAX_TEXT_CHARS], brand, len(text) > MAX_TEXT_CHARS


def fetch(url):
    t0, hops = time.monotonic(), 0
    try:
        while True:
            k = krok(url, t0, typy=HTML_TYPES)
            if k.status in REDIRECTS:
                hops += 1
                if not k.location or hops > MAX_REDIRECTS:
                    raise Refused("moc přesměrování")
                url = urljoin(url, k.location)
                continue
            if k.status != 200:
                return {"ok": False, "url": url, "status": k.status, "error": "stránka vrátila %d" % k.status}
            m = re.search(r"charset=([\w-]+)", k.content_type)
            title, text, brand, cut = _extract(k.body, m.group(1) if m else None)
            r = {"ok": True, "url": url, "status": 200, "title": title, "text": text, "brand": brand, "truncated": cut, "cut_at_1mb": k.big}
            if k.big:
                r["note"] = "stránka je větší než 1 MB, přečtený je jen začátek"
            return r
    except Refused as e:
        return {"ok": False, "url": url, "error": str(e)}
    except ValueError:
        return {"ok": False, "url": url, "error": "neplatná adresa"}
    except (OSError, http.client.HTTPException, ssl.SSLError, LookupError) as e:
        return {"ok": False, "url": url, "error": "spojení selhalo (%s)" % type(e).__name__}


def soubor(key):
    """Slug plus a key hash, so „a.cz/x-y“ and „a.cz/x/y“ never share one file."""
    slug = re.sub(r"[^a-z0-9.]+", "-", key).strip("-")[:100]
    return "%s-%s.txt" % (slug, hashlib.sha256(key.encode("utf-8")).hexdigest()[:10])


def uloz(url, slozka=SLOZKA):
    """The fetch dict of url, plus `klic` and `soubor` when saved."""
    return najdi([url], (), slozka).stranky[0]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="stranka.py")
    ap.add_argument("url", nargs="*")
    ap.add_argument("--slozka", default=SLOZKA)
    ap.add_argument("--najdi", metavar=HLEDAM)
    a, rest = ap.parse_known_intermixed_args(argv)
    try:
        vety = _vety(a.najdi, a.slozka) if a.najdi is not None else []  # first: it deletes hledam.txt
        if rest:
            raise Refused("CHYBA: neznámý argument: %s" % " ".join(rest))
        if not a.url:
            raise Refused("CHYBA: chybí adresa stránky")
    except Refused as e:
        print(e)
        return 2
    v = najdi(a.url, vety, a.slozka)
    for line in radky(v):
        print(line)
    return kod(v)


def _vety(soubor, slozka):
    """Sentences of <slozka>/hledam.txt, deleted once read; Refused = exit 2 (a file elsewhere is never deleted)."""
    p = Path(soubor).resolve()
    if p.name != HLEDAM or p.parent != Path(slozka).resolve():
        raise Refused("CHYBA: věty patří do souboru %s přímo ve složce zdrojů (--slozka)" % HLEDAM)
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        raise Refused("CHYBA: soubor %s není: věty do něj napiš nástrojem Write, 1 na řádek" % p)
    with suppress(OSError):
        p.unlink()
    vety = [v.strip() for v in cisty(text).splitlines() if v.strip()]
    if not vety:
        raise Refused("CHYBA: soubor s větami je prázdný: napiš do něj věty ze stránky, 1 na řádek")
    return vety


if __name__ == "__main__":
    sys.exit(main())
