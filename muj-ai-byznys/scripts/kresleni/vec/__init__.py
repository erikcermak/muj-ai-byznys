"""The drawn picture of 1 deliverable: `nakresli(vec) -> svg_text`, 1080×1080, no network, no key.

vec = {kind (obrazky_druh id), title (the product's own „…“ title or None), name (business name or None), barvy (a
drawing palette, kresleni.barvy.paleta), ikona (Lucide id of the topic, drawn small), n (which of its kind, 0 first),
jazyk cs|sk; optional logo (data:image/png URI), alt, vzor (a VZORY preset: it picks the scene, VZOR), texty (the way's
record texts [{role, text}], already passed by obrazky_moznosti_texty)}; the drawer is KRESBY[scene kind].
Invariants (here, once): the only words are the title, the business name, obrazky_druh.ui(kind, jazyk) and the record's
texts; a title that fails obrazky_texty.check (`titul`), is over 60 chars or does not fit is left out, never cut, then a
name that does not fit, then the record (the way is drawn as if it had none); a record means no grey bars (vec.sloty);
the logo only where spec(kind)["logo"] names a slot; the hero sign stands in the phone-safe band y 180–900; platform
marks keep their colours (kresleni.znaky).
"""
import re

from obrazky_druh import label, spec, ui
from obrazky_texty import check

from kresleni.platno import CSS, Platno
from kresleni.vec import hovor, papir, site, sloty, stranky, tabulka

KRESBY = {k: getattr(m, k) for m, ks in ((site, "video reklama posts mapy schuzky"), (stranky, "web kurz komunita email"),
                                          (papir, "ebook planovac tisk obraz"), (tabulka, "tabulka report balicek"),
                                          (hovor, "chat hlas agent"))
          for k in ks.split()}
MISTA = {k: v for m in (site, stranky, papir, tabulka, hovor) for k, v in getattr(m, "MISTA", {}).items()}
VZOR = {"fb-prispevek": "reklama", "ig-profil": "posts", "google-profil": "mapy", "chat-web": "chat", "chat-web-klient": "chat",
        "telefon-hovor": "hlas", "agent-tok": "agent", "posta-schranka": "email", "kalendar-tyden": "schuzky",
        "video-prehravac": "video", "web-notebook": "web", "tabulka-aplikace": "tabulka", "email-mobil": "email"}
DATA = re.compile(r"data:image/(?:png|jpeg|webp);base64,[A-Za-z0-9+/=]+")


def titul(s, jazyk="cs"):
    """The title as drawn, or None: one line, no trailing dot, passes obrazky_texty.check, ≤60 chars."""
    s = " ".join((s or "").split()).rstrip(".")
    err = []
    check("x", s, jazyk, "cs", err)
    return s if s and not err and len(s) <= 60 else None


def _jmeno(s):
    s = " ".join((s or "").split())
    return s[:40] if s else None


def _data(s):
    return s if isinstance(s, str) and DATA.fullmatch(s) else None


def _kresli(v, title):
    c = Platno("1:1", v["barvy"])
    KRESBY[v["kind"]](c, dict(v, title=title))
    return c


def _texty(t):
    return [x for x in t if isinstance(x, dict) and isinstance(x.get("text"), str) and x["text"].strip()] if isinstance(t, list) else None


def nakresli(vec):
    """The svg text of 1 deliverable; raises KeyError for an unknown kind."""
    jazyk = "sk" if vec.get("jazyk") == "sk" else "cs"
    kind = VZOR.get(vec.get("vzor")) or vec["kind"]
    texty = _texty(vec.get("texty")) if vec.get("texty") is not None or vec.get("vzor") else None
    v = {"kind": kind, "jazyk": jazyk, "barvy": vec["barvy"], "n": int(vec.get("n") or 0), "ui": ui(kind, jazyk),
         "ikona": vec.get("ikona") or spec(kind)["glyph"], "name": _jmeno(vec.get("name")),
         "logo": _data(vec.get("logo")) if spec(kind)["logo"] else None}  # a kind without a logo slot never shows one
    t0 = titul(vec.get("title"), jazyk)
    zaznamy = ([{"zaznam": True, "sloty": sloty.rozdel(MISTA.get(kind, ()), texty)}] if texty is not None else []) + [{}]
    for z in zaznamy:
        for t, n in ((t0, v["name"]), (t0, None), (None, v["name"]), (None, None)):
            c = _kresli(dict(v, name=n, **z), t)
            if not c.problems():
                break
        else:
            continue
        break
    else:
        raise ValueError("; ".join(c.problems()))
    doc = c.svg(vec.get("alt") or t0 or label(kind, jazyk))
    return doc if c.texts() else doc.replace("<style>%s</style>" % CSS, "")
