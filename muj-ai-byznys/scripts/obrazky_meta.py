"""Ad and post placements for galerie.html: Facebook and Instagram feed, Story, Reels and a carousel,
drawn in HTML around the generated creative with Lucide icons.

Invariant: every placement of an AI-made picture shows the AI label on its own line, so a cut caption never hides
it, and its copy button copies the text with the label; the caller passes an empty label for a drawn SVG picture.
"""
import html, unicodedata

import znacka
from obrazky_web import icon

I = {k: icon(v) for k, v in {"like": "thumbs-up", "comment": "message-circle", "share": "share-2", "heart": "heart",
                             "repost": "repeat-2", "send": "send", "save": "bookmark", "dots": "ellipsis", "close": "x",
                             "link": "link", "cam": "camera", "chev": "chevron-right"}.items()}
e = html.escape


def _handle(name):
    s = unicodedata.normalize("NFKD", name.lower())
    return "".join(c for c in s if c.isalnum() and c.isascii())


def _text(pc, t):
    return pc["primary_text"].replace(t["ai_label"], "").strip() if t["ai_label"] else pc["primary_text"].strip()


def _lab(t):
    return '<p class="ai">%s</p>' % e(t["ai_label"]) if t["ai_label"] else ""


def _copy(pc, t, name=None):
    text = "\n\n".join(x for x in (_text(pc, t), t["ai_label"], pc["headline"], pc["cta"]) if x)
    dl = '<a class="dl" href="%s" download>%s</a>' % (e(name), e(t["download"])) if name else ""
    return ('<div class="tools"><button class="copy" type="button" data-t="%s" data-l="%s" data-ok="%s">%s</button>%s</div>'
            % (e(text), e(t["copy"]), e(t["copied"]), e(t["copy"]), dl))


def display_name(b, kdo=None):
    """Who posts: the advertiser (znacka.inzerent `kdo`), else the brief's firm name, else „Tvoje firma“; never the offer."""
    lang = "sk" if b.get("language") == "sk" else "cs"
    return (kdo or {}).get("name") or b.get("business_name") or znacka.ZADNA[lang]


def _who(b, t, kind, avatar, kdo=None):
    name = display_name(b, kdo)
    nm, hd = e(name), e(_handle(name))
    av = '<span class="av">%s</span>' % (avatar or e(nm[:1].upper()))
    return nm, hd, av, (e(t["sponsored"]) if kind == "ad" else "")


def _ig(hd, av, ad, media, pc, t, label, name=None):
    return ('<article class="ph ig"><header>%s<div><b>%s</b><small>%s</small></div><span class="r">%s</span></header>%s'
            '<div class="more">%s%s</div><div class="act">%s%s%s%s<span class="r">%s</span></div><p class="pt"><b>%s</b> %s</p>'
            '%s%s<figcaption>%s</figcaption></article>'
            % (av, hd, ad, I["dots"], media, e(pc["cta"]), I["chev"], I["heart"], I["comment"], I["repost"], I["send"],
               I["save"], hd, e(_text(pc, t)), _lab(t), _copy(pc, t, name), e(label)))


def feed(s, name, b, t, avatar, kdo=None):
    """A feed creative in Facebook + Instagram feed; a 9:16 creative in Story + Reels."""
    pc, w = s["platform_copy"], t["ui"]
    nm, hd, av, ad = _who(b, t, s["kind"], avatar, kdo)
    pt, cta, lab = e(_text(pc, t)), e(pc["cta"]), _lab(t)
    img = '<a href="%s"><img class="cr" src="%s" alt="%s"></a>' % (e(name), e(name), e(s["caption"]))
    if s["ratio"] == "9:16":
        story = ('<article class="ph st"><div class="scr">%s<div class="top"><i class="pr"></i><div class="who">%s<b>%s</b>'
                 '<small>%s</small><span class="r">%s%s</span></div></div><div class="bot">%s<span class="pill">%s%s</span></div>'
                 '</div>%s<figcaption>%s</figcaption></article>'
                 % (img, av, hd, ad, I["dots"], I["close"], lab, I["link"], cta, _copy(pc, t, name), e(w["story"])))
        reel = ('<article class="ph rl"><div class="scr">%s<div class="top"><b>Reels</b>%s</div><div class="rail">%s%s%s%s%s</div>'
                '<div class="bot"><div class="who">%s<b>%s</b><span class="fo">%s</span></div><p class="cap">%s</p>%s'
                '<span class="btn">%s</span><small>%s</small></div></div><figcaption>%s</figcaption></article>'
                % (img, I["cam"], I["heart"], I["comment"], I["repost"], I["send"], I["dots"], av, hd, e(w["follow"]),
                   pt, lab, cta, ad, e(w["reels"])))
        return story + reel
    fb = ('<article class="ph fb"><header>%s<div><b>%s</b><small>%s</small></div><span class="r">%s%s</span></header>'
          '<p class="pt">%s</p>%s%s<div class="bar"><b>%s</b><span class="cta">%s</span></div><div class="act">'
          '<span>%s%s</span><span>%s%s</span><span>%s%s</span></div>%s<figcaption>%s</figcaption></article>'
          % (av, nm, ad, I["dots"], I["close"], pt, lab, img, e(pc["headline"]), cta, I["like"], e(w["like"]), I["comment"],
             e(w["comment"]), I["share"], e(w["share"]), _copy(pc, t, name), e(w["fb"])))
    return fb + _ig(hd, av, ad, img, pc, t, w["ig"], name)


def carousel(slides, b, t, avatar, kdo=None):
    """slides = [(shot, file name)], the 1st carries the post text: 1 Instagram post you swipe."""
    pc = slides[0][0]["platform_copy"]
    nm, hd, av, ad = _who(b, t, slides[0][0]["kind"], avatar, kdo)
    imgs = "".join('<img src="%s" alt="%s">' % (e(f), e(s["caption"])) for s, f in slides)
    nav = '<button class="cb p" type="button" data-d="-1" aria-label="‹">%s</button><button class="cb n" type="button" data-d="1" aria-label="›">%s</button>' % (I["chev"], I["chev"])
    media = '<div class="cw"><div class="car">%s</div>%s</div><div class="dots">%s</div>' % (imgs, nav, "<i></i>" * len(slides))
    return _ig(hd, av, ad, media, pc, t, t["ui"]["carousel"])
