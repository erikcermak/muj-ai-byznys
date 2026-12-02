"""The page model -> prehled.html: the design-A body (hero, tiles, cards) inside the shared shell (ramec.py: top bar,
menu, band, pinned style and script, CSP).

page(model, pics) -> the whole document; `pics` is ramec's Pics (AI label, ukazky.md:65). An edited style or script
fails the pinned hash here, not in the browser.
"""
import re

from .html import blocks, esc, inl, typeset
from . import vydelek
from .obsah import Krok
from .odkazy import CALL, JOIN, JOIN_REL  # noqa: F401  re-exported: tests read the doors through stranka
from .ramec import (AI_LABEL, ARROW, CALL_LABEL, CHEV, ICON_FLAG, KONTRAKT, RATE, SKOOL, Pics, b64sha,  # noqa: F401
                    band, bundle, document, side, top)

# The full report's style bundle, pinned by kontrakt.json style_sha256 (hash_rule).
CSS = ("report.css", "report-media.css", "zoom.css", "hero.css", "pole.css", "graf.css", "vydelek.css")


def assets():
    """(style body, script body) exactly as they sit in their tags, each matching its pinned hash."""
    return bundle(CSS, KONTRAKT["style_sha256"])


def _hero_plan(md):
    return re.sub(r"(„[^“<>]*“)", r"<span>\1</span>", inl(md), count=1)


def _hero_sub(n):
    if n == 1:
        return "Plán ti našel 1 obor, tedy skupinu lidí nebo firem, kterým můžeš prodávat. Máš pro něj 1 nabídku."
    return ("Plán ti našel %d %s, tedy %s lidí nebo firem, kterým můžeš prodávat. Pro každý máš 1 nabídku. Nejlepší je "
            "začít tou první." % ((n, "obory", "skupiny") if n < 5 else (n, "oborů", "skupin")))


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
        return band(sid, re.sub(r"</?b>", "", inl(s["title_md"])), s["cta"])
    body = blocks(s["body"], pics)
    if s.get("kind") in ("offers", "open"):  # a card that is never folded
        cls, title = ("card offers", s["title"]) if s["kind"] == "offers" else ("card card-open", s["key"])
        return ('<section class="%s" id="%s" aria-labelledby="%s-h"><div class="offers-h"><span class="num num-on" aria-hidden="true">%d</span>'
                '<div><div class="sum-l">%s</div><h2 id="%s-h">%s</h2></div></div>\n%s\n</section>'
                % (cls, sid, sid, n, esc(s["label"]), sid, inl(title), body))
    return ('<details class="card" id="%s" data-card><summary><span class="num" aria-hidden="true">%d</span>'
            '<h2 class="sum-h"><span class="sum-l">%s</span> <span class="sum-k">%s</span></h2>%s</summary>\n'
            '<div class="body">\n%s\n</div></details>' % (sid, n, esc(s["label"]), inl(s["key"]), CHEV, body))


def body(model, pics):
    secs = model["sections"]
    cards = "\n\n".join(section(i, s, pics) for i, s in enumerate(secs, 1))
    tiles = "".join('<li class="tile"><span class="tile-k">%s</span><span class="tile-v">%s</span><span class="tile-s">%s</span></li>'
                    % (esc(k), inl(v), inl(s)) for k, v, s in model["tiles"])
    hero = model["hero"]
    offers = hero.get("offers", [])
    sub = '\n<p class="hero-sub">%s</p>' % _hero_sub(len(offers)) if offers else ""
    pic = '<div class="hero-pic">%s</div>\n' % pics.img(hero["pic"]) if hero.get("pic") else ""
    return typeset(f"""{top("plan")}
<div class="wrap">
{side([(s["id"], s["label"]) for s in secs])}
<main id="obsah">
<header class="intro">
<p class="kicker">Tvoje strategie na míru</p>
<h1>Čím budeš vydělávat s AI</h1>
</header>

<section class="hero" id="plan" aria-labelledby="plan-h">
<div class="hero-top">
<div class="hero-t">
<p class="lbl">Jak můžeš začít</p>
<h2 id="plan-h">{_hero_plan(hero["plan"])}</h2>{sub}
</div>
{pic}</div>
<ul class="tiles" aria-label="Hlavní čísla">{tiles}</ul>
{vydelek.markup(model.get("penize") or [])}
{_hero_offers(offers)}{_hero_step(hero["step"])}
</section>

<div class="toggles"><button class="tg" type="button" data-all="open" hidden>Rozbalit vše</button><button class="tg tg-off" type="button" data-all="close" hidden>Sbalit vše</button></div>

{cards}
</main>
</div>
""")


def page(model, pics):
    """The whole document of 1 plan."""
    css, js = assets()
    return document(KONTRAKT["head"]["title"], css, js, KONTRAKT["style_sha256"], body(model, pics))
