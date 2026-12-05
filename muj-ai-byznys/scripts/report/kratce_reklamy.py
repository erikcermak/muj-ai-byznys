"""Ad examples of the short page: html(k, pics, t) -> section#reklamy with every offer's ads in 1 side-scrolled track.

Each slot reklamy[] = 1 Meta frame: fb (post), ig (post), story. An ad without its picture is left out. The frame's head is
a div: a <header> would hide the account name from the number trace. Only `reklama` pictures reach here (kratce.sloty).
"""
import base64

from . import ramec
from .html import esc, inl
from .kratce_ikony import DAL, PLATFORMY, ZPET, ikona
from .kratce_nabidky import hlava
from .kratce_slova_dole import slova

TECKY = ikona('<path d="M5 12v.01M12 12v.01M19 12v.01"/>')
PALEC = ikona('<path d="M7 11v9H4v-9zM7 11l4-7c1.5 0 2.5 1 2.5 2.5V10H19c1 0 1.8 1 1.5 2l-1.5 6.5c-.2 1-1 1.5-2 1.5H7"/>')
BUBLINA = ikona('<path d="M21 12a8.5 8.5 0 0 1-12.5 7.5L4 21l1.5-4.5A8.5 8.5 0 1 1 21 12z"/>')
SIPKA = ikona('<path d="M14 5l7 6.5-7 6.5v-4c-5 0-8 1.5-10.5 5 .5-6 4-9.5 10.5-10z"/>')
SRDCE = ikona('<path d="M12 20.5C5 15.5 3 12 3 8.8 3 6 5 4 7.5 4 9.5 4 11 5 12 6.8 13 5 14.5 4 16.5 4 19 4 21 6 21 8.8c0 3.2-2 6.7-9 11.7z"/>')
LETADLO = ikona('<path d="M21 3L10 14M21 3l-7 18-4-7-7-4z"/>')
ZALOZKA = ikona('<path d="M6 3.5h12v17l-6-5-6 5z"/>')
LOGA = {"claude": "claude", "canva": "canva", "forms": "google-forms", "fb": "facebook", "ig": "instagram", "fakt": "fakturoid",
        "hl": "hypelead", "code": "claude-code", "chatgpt": "chatgpt", "linkedin": "linkedin", "meta": "meta"}
POPIS = {"fb": "rek_fb", "ig": "rek_ig", "story": "rek_story"}


def logo(key):
    """The app logo as a decorative <img> with a data: URI, or "" for a key we have no file for."""
    f = ramec.HERE / "img" / ("logo-%s.svg" % LOGA.get(key, ""))
    if not f.is_file():
        return ""
    return '<img src="data:image/svg+xml;base64,%s" alt="" width="60" height="60">' % base64.b64encode(f.read_bytes()).decode()


def _avatar(r):
    """The advertiser's sign on a plate its ink reads on (light ink: dark plate), else the initial on the accent."""
    lg = r.get("logo") or {}
    if str(lg.get("src") or "").startswith("data:image/"):
        return '<span class="av %s" aria-hidden="true"><img src="%s" alt="" width="40" height="40"></span>' % (
            "avt" if lg.get("ink") == "light" else "avs", esc(lg["src"]))
    return '<span class="av" aria-hidden="true">%s</span>' % esc(r.get("inicial"))


def _ucet(r, w, ikona=""):
    return ('<div class="mh">%s<div><b>%s</b><span class="sp">%s%s</span></div>%s</div>'
            % (_avatar(r), esc(r.get("ucet")), esc(w["sponz"]), ikona, TECKY))


def _text(r, w, rid, kdo=""):
    """The ad's text with the rest behind „Zobrazit víc“."""
    radky = r.get("text") or []
    p = "".join("<p>%s%s</p>" % (kdo if not i else "", inl(x)) for i, x in enumerate(radky))
    vic = "".join("<p>%s</p>" % inl(x) for x in r.get("vic") or [])
    if vic:
        vic = ('<div class="fold" id="%s"><div>%s</div></div><button class="tgl mre" type="button" aria-expanded="false" '
               'aria-controls="%s"><span class="t0">%s</span><span class="t1">%s</span></button>'
               % (rid, vic, rid, esc(w["zobrazit"]), esc(w["skryt"])))
    return '<div class="atx">%s%s</div>' % (p, vic) if p or vic else ""


def _ram(r, w, obr, rid):
    cta = inl(r["cta"]) if r.get("cta") else esc(w["info"])
    if r["typ"] == "story":
        return '<div class="sto"><span class="cara"></span>%s</div>%s<p class="sbt"><span>%s</span></p>' % (_ucet(r, w), obr, cta)
    if r["typ"] == "ig":
        return ('%s%s<div class="igc"><span>%s</span>%s</div><div class="act ia" aria-hidden="true">%s%s%s<span></span>%s</div>%s'
                % (_ucet(r, w), obr, cta, DAL, SRDCE, BUBLINA, LETADLO, ZALOZKA,
                   _text(r, w, rid, "<b>%s</b> " % esc(r.get("ucet")))))
    return ('%s%s%s<div class="fbb"><div><span>facebook.com</span><b>%s</b></div><span class="acta">%s</span></div>'
            '<div class="act" aria-hidden="true"><span>%s%s</span><span>%s%s</span><span>%s%s</span></div>'
            % (_ucet(r, w, PLATFORMY["web"]), _text(r, w, rid), obr, inl(r.get("titulek") or ""), cta, PALEC, esc(w["libi"]),
               BUBLINA, esc(w["koment"]), SIPKA, esc(w["sdilet"])))


def _reklama(o, r, i, pics, w):
    """1 frame of 1 ad."""
    rid = "reklama-%s-%d" % (esc(o["letter"].lower()), i)
    typ = r["typ"] if r["typ"] in POPIS else "fb"
    return ('<figure class="ad ad-%s"><figcaption>%s%s</figcaption><div class="mta">%s</div></figure>'
            % (typ, logo("fb" if typ == "fb" else "ig"), esc(w[POPIS[typ]]),
               _ram(dict(r, typ=typ), w, '<div class="aim">%s</div>' % pics.img(r["pic"]), rid)))


def html(k, pics, t):
    w = slova(k)
    ads = [_reklama(o, r, i, pics, w) for o in k.get("obory") or [] for i, r in enumerate(o.get("reklamy") or []) if r.get("pic")]
    if not ads:
        return ""
    return ('%s<div class="track" id="reklamy-pas" role="group" aria-label="%s" tabindex="0">%s</div><div class="arr">'
            '<button type="button" class="ar-l" aria-label="%s" aria-controls="reklamy-pas">%s</button>'
            '<span class="pbar" aria-hidden="true"><span></span></span>'
            '<button type="button" class="ar-r" aria-label="%s" aria-controls="reklamy-pas">%s</button></div></div></section>'
            % (hlava("reklamy", w["rek_h"], w["rek_p"]), esc(w["rek_pas"]), "".join(ads), esc(w["zpet"]), ZPET,
               esc(w["dalsi"]), DAL))
