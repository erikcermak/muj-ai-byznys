"""The page shell both report pages share (prehled.html, kratce.html): the fixed top bar, the side menu, the community
band, the door pills, the zoom picture door, the pinned style/script bundle and the document head with its CSP.

Callers: stranka.py (the full report) and kratce_html.py (the short version). A page brings only its body; everything a
browser or the check pins (CSP, hashes, head, door links) is built here once. An edited style or script fails its
pinned hash at render (`bundle`), not in the browser.
"""
import base64, hashlib, json
from pathlib import Path
from urllib.parse import urlsplit

from . import html
from .html import esc
from .odkazy import CALL, JOIN, JOIN_REL

HERE = Path(__file__).parent
KONTRAKT = json.loads((HERE / "kontrakt.json").read_text(encoding="utf-8"))
SCENES = json.loads((HERE.parent / "obrazky-sceny.json").read_text(encoding="utf-8"))
AI_LABEL = SCENES["gallery"][KONTRAKT["head"]["lang"]]["ai_label"]  # the gallery's own label, „Ilustrace vytvořená AI.“

CHEV = '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="#1d4ed8" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>'
ICON_PDF = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>'
ICON_MENU = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
ICON_FLAG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1zM4 22v-7"/></svg>'
ICON_CAL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M8 2v4m8-4v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/></svg>'
ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
CALL_LABEL = "Konzultace zdarma"  # owner ruling 18, 2026-12-02
ICON_X = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'


ICON_ZOOM = ('<span class="zoom-i" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<path d="M3 11a8 8 0 1 0 16 0a8 8 0 1 0-16 0M21 21l-4.35-4.35M11 8v6M8 11h6"/></svg></span>')


class Pics(html.Pics):
    """The one picture door of the page: every picture is a zoom button (zoom.css, script.part opens it large), and
    every AI-made one carries the AI label under it; a code-drawn SVG is not AI (obrazky_galerie.py:139). `zoom` and
    `ai_label` are its words, Czech until a page in another language sets its own."""
    zoom, ai_label = "Zvětšit obrázek", AI_LABEL

    def img(self, pic, cls=""):
        cap, zoom = pic["caption"].strip(), self.zoom
        tag = '<button class="zoom" type="button" aria-label="%s">%s%s</button>' % (
            esc("%s: %s" % (zoom, cap) if cap else zoom), super().img(pic, cls), ICON_ZOOM)
        if Path(pic["file"]).suffix.lower() == ".svg":
            return tag
        return '<div>%s<span class="note">%s</span></div>' % (tag, esc(self.ai_label))


def _stars():
    """5 lucide stars as 1 SVG: no ★ character, so the star ban (bezpecnost.RATED) still holds for plan text."""
    pts = ((12, 2), (15.09, 8.26), (22, 9.27), (17, 14.14), (18.18, 21.02), (12, 17.77), (5.82, 21.02), (7, 14.14), (2, 9.27), (8.91, 8.26))
    d = "".join("M" + "L".join("%g %g" % (x + 24 * i, y) for x, y in pts) + "Z" for i in range(5))
    return '<svg class="rate-s" viewBox="0 0 120 24" fill="#fbbf24" aria-hidden="true"><path d="%s"/></svg>' % d


# The community band's fixed chrome (owner ruling 5, 2026-12-02): Skool icon + 5 stars, no rating text
# (html-design/web-hero-S1). Class „rate“ is chrome (kontrakt.json), so its numbers are not plan numbers.
SKOOL = ('<img class="band-logo" src="data:image/png;base64,%s" alt="Skool" width="44" height="44">'
         % base64.b64encode((HERE / "img" / "logo-skool.png").read_bytes()).decode())
def rate(label="5 hvězdiček"):
    """The 5 stars; `label` is what a screen reader says."""
    return '<p class="rate">%s<span class="sr">%s</span></p>' % (_stars(), esc(label))


RATE = rate()


def pill(cls, href, label):
    """A door link (odkazy.JOIN or CALL), always a .pill; the community one ends with the arrow (ruling 18)."""
    end = ARROW if href == JOIN else ""
    return '<a class="pill %s" href="%s" target="_blank" rel="%s">%s%s</a>' % (cls, esc(href), JOIN_REL, label, end)


def adresa(url):
    """A door link as print text, „skool.com/aitvurci“: no scheme, no query (odkazy.py stays the one source)."""
    u = urlsplit(url)
    return esc(u.netloc.removeprefix("www.") + u.path.rstrip("/"))


def band(sid, title, cta, adresy=False, volat=True):
    """The community band: Skool icon, 5 stars, the title (markup) and both door pills. `sid` None is the bridge under
    the money (a region with a plain heading, vydelek.MOST); `adresy` adds the addresses as text for paper; volat=False
    leaves out the free-call pill and its address (the 1-button band under the places, plan 2026-12-02 F9)."""
    head = '<h2 id="%s-h">%s</h2>' % (sid, title) if sid else '<p class="most-h">%s</p>' % title
    call = ' <span>Konzultaci zdarma si domluvíš na %s</span>' % adresa(CALL) if volat else ""
    url = '<p class="url"><span>Přidej se na %s</span>%s</p>' % (adresa(JOIN), call) if adresy else ""
    inner = ('<div class="band-t"><div class="band-top">%s%s</div>%s</div><div class="band-acts">%s%s</div>%s'
             % (SKOOL, RATE, head, pill("pill-white", JOIN, esc(cta)), pill("pill-quiet", CALL, CALL_LABEL) if volat
                else "", url))
    if sid:
        return '<section class="band" id="%s" aria-labelledby="%s-h">%s</section>' % (sid, sid, inner)
    return '<div class="band most" role="region" aria-label="Komunita AI Tvůrci">%s</div>' % inner


def b64sha(s):
    return base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode()


def bundle(files, pin, fonts=(("@FONT@", "inter-latin-ext.woff2"),), parts=("script.part",), script_pin=None):
    """(style body, script body) exactly as they sit in their tags: the css `files` joined, each font marker replaced
    by base64 of its file, and the script `parts` joined. RuntimeError when either differs from its pinned hash (`pin` =
    style, `script_pin` = script, default the full report's)."""
    css = "".join((HERE / f).read_text(encoding="utf-8") for f in files)
    for marker, font in fonts:
        css = css.replace(marker, base64.b64encode((HERE / font).read_bytes()).decode())
    css, js = "\n" + css, "\n" + "".join((HERE / f).read_text(encoding="utf-8") for f in parts)
    if b64sha(css) != pin or b64sha(js) != (script_pin or KONTRAKT["script_sha256"]):
        raise RuntimeError("a change of %s or %s needs a new hash in kontrakt.json" % (", ".join(files), ", ".join(parts)))
    return css, js


def menu(items):
    """The side menu's list items from [(section id, label)]; script.part marks the one in view."""
    return "".join('<li><a href="#%s" data-toc><span class="n" aria-hidden="true">%d</span><span>%s</span></a></li>'
                   % (sid, i, esc(label)) for i, (sid, label) in enumerate(items, 1))


def top(home, brand="Můj AI byznys"):
    """The fixed top bar: menu button (phone), `brand` linking to #`home`, the community and call pills, print."""
    return f"""<header class="top">
<div class="top-in">
<button class="menu-btn" id="menu-btn" type="button" aria-controls="side" aria-expanded="false" aria-label="Obsah plánu" hidden>{ICON_MENU}</button>
<a class="brand" href="#{home}"><span class="mark" aria-hidden="true">AI</span><span class="brand-t"><b>{esc(brand)}</b></span><span class="sr">{esc(brand)}, na začátek</span></a>
<div class="acts">
{pill("pill-go", JOIN, "Chci začít vydělávat s AI")}
{pill("pill-call", CALL, ICON_CAL + '<span class="call-t">%s</span>' % CALL_LABEL)}
<button class="pill pill-soft" type="button" data-print hidden>{ICON_PDF}Stáhnout jako PDF</button>
</div>
</div>
</header>"""


def side(items):
    """The side menu (desktop list, phone drawer) and its backdrop, from [(section id, label)]."""
    return f"""<aside class="side" id="side" aria-label="Obsah plánu">
<div class="side-head"><span class="toc-t">Obsah</span><button class="side-close" id="menu-close" type="button" aria-label="Zavřít obsah" data-close>{ICON_X}</button></div>
<nav class="toc-box" aria-label="Obsah plánu"><p class="toc-t">Obsah</p>
<ol class="toc" id="toc">{menu(items)}</ol>
</nav>
<div class="side-foot"><button class="pill pill-soft" type="button" data-print hidden>{ICON_PDF}Stáhnout jako PDF</button></div>
</aside>
<div class="backdrop" data-close aria-hidden="true"></div>"""


def document(title, css, js, style_pin, body, script_pin=None, lang=None):
    """The whole document: head and CSP from kontrakt.json (the page's own `title`, hashes and language), then the body."""
    csp = KONTRAKT["csp"].format(script=script_pin or KONTRAKT["script_sha256"], style=style_pin)
    h = KONTRAKT["head"]
    meta = h["meta"]
    return ('<!doctype html>\n<html lang="%s">\n<head>\n<meta charset="utf-8">\n'
            '<meta http-equiv="Content-Security-Policy" content="%s">\n'
            '<meta name="viewport" content="%s">\n<meta name="color-scheme" content="%s">\n'
            '<meta name="robots" content="%s">\n<meta name="referrer" content="%s">\n'
            "<title>%s</title>\n<style>%s</style>\n</head>\n<body>\n%s<script>%s</script>\n</body>\n</html>\n"
            % (lang or h["lang"], csp, meta["viewport"], meta["color-scheme"], meta["robots"], meta["referrer"], esc(title),
               css, body, js))
