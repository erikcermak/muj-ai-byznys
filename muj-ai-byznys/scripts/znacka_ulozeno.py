"""obrazky_znacka.py offline, for a runner that fetches the files itself (plan 2026-12-08 web brand).

--plan <page.html> <final URL>  -> JSON {css: [≤4 URLs], logos: [≤MAX_LOGOS URLs, best first]} to fetch, in order.
--ulozeno <manifest.json> <work folder>  manifest {url, page, css: [{url, file}], logos: [{url, final, file}]}, files
    relative to the manifest, failed fetches left out -> the online mapping and door (obrazky_znacka.mapuj, znacka.uloz).
The URL rule of adresy.vynasi is the runner's (it fetched). Caps are checked again here; only files the page itself names are read; prints {znacka (no name or source), varovani}.
"""
import json
from pathlib import Path

import obrazky_znacka as oz
import znacka
from stranka import Refused

UZIT = ("Použití: obrazky_znacka.py --plan <page.html> <URL stránky> | --ulozeno <manifest.json> <pracovní složka>")


def _soubor(base, rel, cap):
    """Bytes of a saved file inside the manifest folder, else None (missing, outside it, over the cap)."""
    try:
        f = (base / rel).resolve()
        return f.read_bytes() if base in f.parents and f.is_file() and f.stat().st_size <= cap else None
    except (OSError, TypeError, ValueError):
        return None


def _url(u):
    if not isinstance(u, str) or not u.startswith(("http://", "https://")):
        raise Refused("adresa stránky není http(s)")
    return u


def _stranka(base, rel, url):
    html = _soubor(base, rel, oz.PAGE_MAX)
    if html is None:
        raise Refused("stránka chybí nebo je moc velká")
    return oz.strana(oz.cti(html), url)


def plan(page, url):
    p = Path(page).resolve()
    s = _stranka(p.parent, p.name, _url(url))
    return {"css": [], "logos": []} if oz.socialni(url) else {"css": oz.styly(s, url), "logos": oz.kandidati(s, url)}


def ulozeno(manifest, folder):
    m, base = json.loads(Path(manifest).read_text(encoding="utf-8")), Path(manifest).resolve().parent
    url = _url(m.get("url"))
    p = _stranka(base, m.get("page"), url)
    css = {e.get("url"): e.get("file") for e in m.get("css") or [] if isinstance(e, dict)}
    texty = [b.decode("utf-8", "replace") for u in oz.styly(p, url) if u in css for b in [_soubor(base, css[u], oz.CSS_MAX)] if b]
    loga = {e.get("url"): e for e in m.get("logos") or [] if isinstance(e, dict)}
    logo = None
    for u in oz.kandidati(p, url):  # the online order: the 1st usable candidate wins
        e = loga.get(u)
        data = e and _soubor(base, e.get("file"), oz.LOGO_MAX)
        logo = data and isinstance(e.get("final"), str) and oz.logo_z(data, e["final"], url)
        if logo:
            break
    b, msgs, _ = oz.mapuj(p, url, texty, logo or None, folder)
    return {"znacka": {k: v for k, v in b.items() if k not in ("name", "source")} if b else None, "varovani": msgs}


def cli(a):
    """-> the exit code; a failed --ulozeno still leaves the answer to question 0, as online."""
    if len(a) != 3:
        print(UZIT)
        return 2
    try:
        print(json.dumps(plan(a[1], a[2]) if a[0] == "--plan" else ulozeno(a[1], a[2]), ensure_ascii=False, indent=1))
        return 0
    except (Refused, OSError, ValueError, AttributeError) as x:
        if a[0] == "--ulozeno":
            znacka.zaznam(a[2]) or znacka.uloz_odpoved(a[2])
        print("Značku z uložené stránky nešlo přečíst (%s). Pokračuj bez značky." % (x if isinstance(x, Refused) else type(x).__name__))
        return 1
