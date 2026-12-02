"""The page model -> prehled.html: the design-A skeleton (header, menu, hero, tiles, cards, band), 1 hashed style and
1 hashed script, the CSP from kontrakt.json.

page(model, pics) -> the whole document; `pics` is this module's Pics, so every AI-made picture carries the visible
AI label (ukazky.md:65). The static style and script are checked against the pinned hashes, so an edited asset fails
here, not in the browser.
"""
import base64, hashlib, json, re
from pathlib import Path

from . import html
from .html import blocks, esc, inl, typeset
from .obsah import Krok
from .odkazy import JOIN, JOIN_REL

HERE = Path(__file__).parent
KONTRAKT = json.loads((HERE / "kontrakt.json").read_text(encoding="utf-8"))
SCENES = json.loads((HERE.parent / "obrazky-sceny.json").read_text(encoding="utf-8"))
AI_LABEL = SCENES["gallery"][KONTRAKT["head"]["lang"]]["ai_label"]  # the gallery's own label, „Ilustrace vytvořená AI.“

CHEV = '<svg class="chev" viewBox="0 0 24 24" fill="none" stroke="#1d4ed8" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>'
ICON_PDF = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg>'
ICON_MENU = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
ICON_FLAG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1zM4 22v-7"/></svg>'
ICON_X = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'


ICON_ZOOM = ('<span class="zoom-i" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
             '<path d="M3 11a8 8 0 1 0 16 0a8 8 0 1 0-16 0M21 21l-4.35-4.35M11 8v6M8 11h6"/></svg></span>')


class Pics(html.Pics):
    """The one picture door of the page: every picture is a zoom button (zoom.css, script.part opens it large), and
    every AI-made one carries the AI label under it; a code-drawn SVG is not AI (obrazky_galerie.py:139)."""

    def img(self, pic, cls=""):
        cap = pic["caption"].strip()
        tag = '<button class="zoom" type="button" aria-label="%s">%s%s</button>' % (
            esc("Zvětšit obrázek: " + cap if cap else "Zvětšit obrázek"), super().img(pic, cls), ICON_ZOOM)
        if Path(pic["file"]).suffix.lower() == ".svg":
            return tag
        return '<div>%s<span class="note">%s</span></div>' % (tag, esc(AI_LABEL))


def b64sha(s):
    return base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode()


def assets():
    """(style body, script body) exactly as they sit in their tags, each matching its pinned hash."""
    font = base64.b64encode((HERE / "inter-latin-ext.woff2").read_bytes()).decode()
    css = "\n" + "".join((HERE / f).read_text(encoding="utf-8") for f in ("report.css", "report-media.css", "zoom.css", "hero.css")).replace("@FONT@", font)
    js = "\n" + (HERE / "script.part").read_text(encoding="utf-8")
    if b64sha(css) != KONTRAKT["style_sha256"] or b64sha(js) != KONTRAKT["script_sha256"]:
        raise RuntimeError("a report*.css, zoom.css, hero.css or script.part change needs a new hash in kontrakt.json")
    return css, js


def _hero_plan(md):
    return re.sub(r"(„[^“<>]*“)", r"<span>\1</span>", inl(md), count=1)


def _hero_sub(n):
    if n == 1:
        return "Z plánu ti vyšel 1 obor, tedy skupina lidí nebo firem, kterým budeš prodávat. Máš pro něj 1 nabídku."
    return ("Z plánu ti %s %d %s, tedy %s lidí nebo firem, kterým budeš prodávat. Pro každý máš 1 nabídku. Začni tou první."
            % (("vyšly", n, "obory", "skupiny") if n < 5 else ("vyšlo", n, "oborů", "skupin")))


def _hero_offers(offers):
    if not offers:
        return ""
    li = "".join('<li class="ho%s"><p class="ho-k">%s</p>%s%s%s%s</li>'
                 % (" ho-rec" if c["rec"] else "", "%s · Začni tady" % c["letter"] if c["rec"] else "Obor %s" % c["letter"],
                    '<p class="ho-o">%s</p>' % inl(c["obor"][:1].upper() + c["obor"][1:]) if c["obor"] else "",
                    '<p class="ho-n">„%s“</p>' % inl(c["name"]) if c["name"] else "",
                    '<p class="ho-s">%s</p>' % inl(c["slib"]) if c["slib"] else "",
                    '<p class="ho-p">%s</p>' % inl(c["price"]) if c["price"] else "") for c in offers)
    n = len(offers)
    return ('<ul class="hero-offers n%d" aria-label="Tvoje nabídky">%s</ul>\n' % (n if n < 4 else 4, li))


def _hero_step(step):
    """The first step as the blue band; its day and time go to the white chip when the sentence names them (obsah.Krok)."""
    text, day, when = Krok(step)
    chip = '<p class="hs-w"><span class="hs-d">%s</span> <span class="hs-c">%s</span></p>' % (day, when) if when else ""
    return ('<div class="hero-step"><span class="hs-i" aria-hidden="true">%s</span><div class="hs-t"><p class="lbl">Tvůj první krok</p>'
            '<p class="hs-s">%s</p></div>%s</div>' % (ICON_FLAG, inl(text), chip))


def section(n, s, pics):
    sid = s["id"]
    if s.get("kind") == "band":
        title = re.sub(r"</?b>", "", inl(s["title_md"]))
        return ('<section class="band" id="%s" aria-labelledby="%s-h"><h2 id="%s-h">%s</h2>'
                '<a class="pill pill-white" href="%s" target="_blank" rel="%s">%s</a></section>'
                % (sid, sid, sid, title, esc(JOIN), JOIN_REL, esc(s["cta"])))
    body = blocks(s["body"], pics)
    if s.get("kind") == "offers":
        return ('<section class="card offers" id="%s" aria-labelledby="%s-h"><div class="offers-h"><span class="num num-on" aria-hidden="true">%d</span>'
                '<div><div class="sum-l">%s</div><h2 id="%s-h">%s</h2></div></div>\n%s\n</section>'
                % (sid, sid, n, esc(s["label"]), sid, inl(s["title"]), body))
    return ('<details class="card" id="%s" data-card><summary><span class="num" aria-hidden="true">%d</span>'
            '<h2 class="sum-h"><span class="sum-l">%s</span> <span class="sum-k">%s</span></h2>%s</summary>\n'
            '<div class="body">\n%s\n</div></details>' % (sid, n, esc(s["label"]), inl(s["key"]), CHEV, body))


def body(model, pics):
    secs = model["sections"]
    menu = "".join('<li><a href="#%s" data-toc><span class="n" aria-hidden="true">%d</span><span>%s</span></a></li>'
                   % (s["id"], i, esc(s["label"])) for i, s in enumerate(secs, 1))
    cards = "\n\n".join(section(i, s, pics) for i, s in enumerate(secs, 1))
    tiles = "".join('<li class="tile"><span class="tile-k">%s</span><span class="tile-v">%s</span><span class="tile-s">%s</span></li>'
                    % (esc(k), inl(v), inl(s)) for k, v, s in model["tiles"])
    hero = model["hero"]
    offers = hero.get("offers", [])
    sub = '\n<p class="hero-sub">%s</p>' % _hero_sub(len(offers)) if offers else ""
    pic = '<div class="hero-pic">%s</div>\n' % pics.img(hero["pic"]) if hero.get("pic") else ""
    join = esc(JOIN)
    return typeset(f"""<header class="top">
<div class="top-in">
<button class="menu-btn" id="menu-btn" type="button" aria-controls="side" aria-expanded="false" aria-label="Obsah plánu" hidden>{ICON_MENU}</button>
<a class="brand" href="#plan"><span class="mark" aria-hidden="true">AI</span><span class="brand-t"><b>Můj AI byznys</b></span><span class="sr">Můj AI byznys, na začátek</span></a>
<div class="acts">
<a class="pill pill-go" href="{join}" target="_blank" rel="{JOIN_REL}">Chci začít vydělávat s AI</a>
<button class="pill pill-soft" type="button" data-print hidden>{ICON_PDF}Stáhnout jako PDF</button>
</div>
</div>
</header>
<div class="wrap">
<aside class="side" id="side" aria-label="Obsah plánu">
<div class="side-head"><span class="toc-t">Obsah</span><button class="side-close" id="menu-close" type="button" aria-label="Zavřít obsah" data-close>{ICON_X}</button></div>
<nav class="toc-box" aria-label="Obsah plánu"><p class="toc-t">Obsah</p>
<ol class="toc" id="toc">{menu}</ol>
</nav>
<div class="side-foot"><button class="pill pill-soft" type="button" data-print hidden>{ICON_PDF}Stáhnout jako PDF</button></div>
</aside>
<div class="backdrop" data-close aria-hidden="true"></div>
<main id="obsah">
<header class="intro">
<p class="kicker">Tvoje strategie na míru</p>
<h1>Čím budeš vydělávat s AI</h1>
</header>

<section class="hero" id="plan" aria-labelledby="plan-h">
<div class="hero-top">
<div class="hero-t">
<p class="lbl">Tvůj plán ve zkratce</p>
<h2 id="plan-h">{_hero_plan(hero["plan"])}</h2>{sub}
</div>
{pic}</div>
{_hero_offers(offers)}{_hero_step(hero["step"])}
</section>

<ul class="tiles" aria-label="Hlavní čísla">{tiles}</ul>

<div class="toggles"><button class="tg" type="button" data-all="open" hidden>Rozbalit vše</button><button class="tg tg-off" type="button" data-all="close" hidden>Sbalit vše</button></div>

{cards}
</main>
</div>
""")


def page(model, pics):
    """The whole document of 1 plan."""
    css, js = assets()
    csp = KONTRAKT["csp"].format(script=KONTRAKT["script_sha256"], style=KONTRAKT["style_sha256"])
    h = KONTRAKT["head"]
    meta = h["meta"]
    return ('<!doctype html>\n<html lang="%s">\n<head>\n<meta charset="utf-8">\n'
            '<meta http-equiv="Content-Security-Policy" content="%s">\n'
            '<meta name="viewport" content="%s">\n<meta name="color-scheme" content="%s">\n'
            '<meta name="robots" content="%s">\n<meta name="referrer" content="%s">\n'
            "<title>%s</title>\n<style>%s</style>\n</head>\n<body>\n%s<script>%s</script>\n</body>\n</html>\n"
            % (h["lang"], csp, meta["viewport"], meta["color-scheme"], meta["robots"], meta["referrer"], esc(h["title"]),
               css, body(model, pics), js))
