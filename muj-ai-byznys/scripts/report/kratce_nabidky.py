"""Offers of the short page, „Kolik ti klient zaplatí za možnost N“: html(k, pics, t) -> section#nabidky or "".

1 card per obor; only the recommended one has the gold frame. A missing field drops its line. The lead names the way the
offers sell in 1 sentence with 1 link (and the free → paid ladder when its customers come from its own content); a 2nd
says the other ways have their own prices when one of their cards shows its number (kratce_pozn.ma_cislo). The card's picture is its product only (kratce.sloty); ads never sit here. The price says setup apart from upkeep
(cenik.casti) in the way card's order. The guarantee's name and the limit stand under the price; the full guarantee rules stay in the fold,
without the name. Nothing on a card is said twice (owner 2026-12-04).
"""
import re

import obrazky_druh
from .html import esc, inl
from .kratce_ikony import CHEV, skool
from .kratce_pozn import ma_cislo
from .kratce_slova_dole import slova
from .verze import kontrola

kontrola()
import rychly_cena  # noqa: E402  the 1 card order of a price's parts

BONUS = re.compile(r"^\*\*Bonus (?:zdarma|zadarmo) (.+?):\*\*\s*")
SKLAD = (("🤯", "problem"), ("🛡️", "garance"), ("🎁", "bonus"), ("💳", "platba"), ("💡", "proc"))
JMENO = re.compile(r"„([^“]+)“")
NAZEV_GARANCE = re.compile(r"^(?:Garance|Garancia)\s+„[^“]+“[\s,:]*")  # the face already names it
SLOVO = re.compile(r"[^\W\d_]{4,}")


def hlava(sid, h, p="", lead_html=None):
    """Opening of a section: its heading and lead (`lead_html`: the lead as markup, already escaped)."""
    lead = '<p class="lead">%s</p>' % (lead_html or esc(p)) if lead_html or p else ""
    return '<section id="%s" aria-labelledby="%s-h"><div class="wrap"><h2 id="%s-h">%s</h2>%s' % (sid, sid, sid, esc(h), lead)


def _obrazek(o, pics, w):
    """The product picture; a photo's AI label follows the caption, a code drawing has none."""
    pic = (o.get("pics") or [None])[0]
    if not pic:
        return ""
    img = pics.img(dict(pic, caption=w["ukazka"]))
    if 'class="note">' in img:
        return '<div class="o3i">%s</div>' % img.replace('class="note">', 'class="note">%s ' % esc(w["ukazka"]), 1)
    return '<div class="o3i">%s<span class="note">%s</span></div>' % (img, esc(w["ukazka"]))


def uvod(k, t, w, one):
    """The lead: which way the offers sell, 1 link to its card, and that the other ways have own prices when one shows
    its number; None without a chosen way."""
    z = k.get("zpusoby") or {}
    r = next((x for x in z.get("radky") or [] if x["n"] == z.get("hlavni")), None)
    if not r:
        return None
    d = r.get("druh") if isinstance(r.get("druh"), dict) else {}
    lad = ""
    if d.get("kudy") == "můj obsah" and r.get("kind") and d.get("plati") != "platforma":  # a platform payer is named by the plan only
        za = w["za_ty1" if one else "za_ty"]
        plati = {"agentura": "firmy"}.get(d.get("plati"), d.get("plati"))  # an agency is a firm that pays
        lad = w["zdarma"] % (obrazky_druh.label(r["kind"], t["jazyk"]), za.get(plati or "lidé", za["lidé"]))
    link = '<a href="#moznost-%d">%s „%s“</a>' % (r["n"], esc(w["moznost"] % r["n"]), inl(r["nazev"]))
    dalsi = " " + esc(w["ostatni"]) if any(ma_cislo(x) for x in z["radky"] if x is not r) else ""
    return (w["prodava1" if one else "prodava"] % link) + (": " + esc(lad) if lad else "") + "." + dalsi


def _podminky(o, w):
    """Guarantee name + limit under the price, as the ways' facts list."""
    m = JMENO.search(o.get("garance") or "")
    out = '<div><dt>🛡️ %s</dt><dd>„%s“</dd></div>' % (esc(w["garance"]), inl(m[1])) if m else ""
    out += '<div><dt>⏳ %s</dt><dd>%s</dd></div>' % (esc(w["omezeni"]), inl(o["omezeni"])) if o.get("omezeni") else ""
    return '<dl class="facts o3f">%s</dl>' % out if out else ""


def _polozka(x):
    odhad = '<span class="o3o">%s</span>' % inl(x["odhad"]) if x.get("odhad") else ""
    cena = "<b>%s</b>" % inl(x["hodnota"]) if x.get("hodnota") else ""
    return "<li><span>%s„%s“%s</span>%s</li>" % ("🎁 " if x.get("bonus") else "", inl(x["nazev"]), odhad, cena)


def _zaloha(o):
    """„Záloha“ unless all its words already stand in „Jak ti zaplatí“."""
    z, plati = o.get("zaloha"), {x.casefold() for x in SLOVO.findall(o.get("plati") or "")}
    return z if z and not {x.casefold() for x in SLOVO.findall(z)} <= plati else None


def _sklad(o, w):
    """The rows behind the toggle: [(emoji, heading, text)] that the plan has."""
    gar = NAZEV_GARANCE.sub("", o.get("garance") or "")
    val = dict(o, platba=" ".join(x for x in (o.get("plati"), _zaloha(o)) if x),
               bonus=BONUS.sub(r"\1: ", o.get("bonus") or ""), garance=gar[:1].upper() + gar[1:])
    return "".join('<div><p class="o3n">%s %s</p><p>%s</p></div>' % (e, esc(w[key]), inl(val[key]))
                   for e, key in SKLAD if val.get(key))


def _cena(o, w):
    """The price in rychly_cena.karta order, as the way card: 1 part big with its label, the setup as 1 small labelled
    line; never a „+“ between 2 amounts."""
    rows = rychly_cena.karta(o.get("ceny") or [])
    if not rows:
        return ""
    (a, label), *rest = rows
    return '<p class="plus"><span>💰 %s</span><span class="pay">%s <span class="pu">%s</span></span>%s</p>' % (
        esc(w["zaplati"]), inl(a), esc(label), "".join('<span class="sm">%s %s</span>' % (inl(x), esc(y)) for x, y in rest))


def _ziska(o, w):
    """„Klient získá o víc než N víc, než za 1. rok zaplatí“; a 1× price has no year."""
    return w["ziska" if o.get("rok") else "ziska1"] % o["usetri_txt"]


def _karta(o, k, pics, t, w):
    rada = o["letter"].lower()
    radky = "".join(_polozka(x) for x in o.get("polozky") or [])
    ceny = any(x.get("hodnota") for x in o.get("polozky") or [])
    sklad = _sklad(o, w)
    obor = re.sub(r"^%s\d+\.\s+" % re.escape(o["letter"]), "", o.get("obor") or "")  # „C1. Zájemci“ after the letter C
    return "".join((
        '<article class="o3%s" id="nabidka-%s">' % (" me" if o.get("rec") else "", esc(rada)),
        _obrazek(o, pics, w),
        '<p class="o3b"><b>%s</b> %s</p>' % (esc(o["letter"]), inl(obor)),
        "<h3>„%s“%s</h3>" % (inl(o["name"]), ' <span class="o3v">%s</span>' % esc(t["volba"]) if o.get("rec") else ""),
        '<p class="o3s">%s</p>' % inl(o["slib"].strip("„“")) if o.get("slib") else "",
        '<p class="o3h"><span>%s</span>%s</p><ul class="pol">%s</ul>' % (
            esc(w["dostane"]), "<span>%s</span>" % esc(w["hodnota"]) if ceny else "", radky) if radky else "",
        '<p class="o3t"><span>%s</span><s>%s</s></p>' % (esc(w["celkem"]), inl(o["hodnota_txt"])) if o.get("hodnota_txt") else "",
        _cena(o, w), _podminky(o, w),
        '<p class="o3u">%s</p>' % inl(_ziska(o, w)) if o.get("usetri_txt") else "",
        '<div class="fold" id="nabidka-%s-vic"><div><div class="o3g">%s</div></div></div><button class="tgl o3x" type="button" '
        'aria-expanded="false" aria-controls="nabidka-%s-vic"><span class="t0">%s</span><span class="t1">%s</span>%s</button>'
        % (esc(rada), sklad, esc(rada), esc(w["vic"]), esc(w["sbalit"]), CHEV) if sklad else "",
        "</article>"))


def html(k, pics, t):
    obory = k.get("obory")
    if not obory:
        return ""
    w, one = slova(k), len(obory) == 1
    lead = uvod(k, t, w, one)
    h = w["nab_hn"] % k["zpusoby"]["hlavni"] if lead else w["nab_h"]  # the offers sell the main way: the heading names it
    return ('%s<div class="o3w o3-%d">%s</div><div class="ln"><p>%s</p>%s</div></div></section>'
            % (hlava("nabidky", h, w["nab_p1" if one else "nab_p"], lead), min(len(obory), 3),
               "".join(_karta(o, k, pics, t, w) for o in obory), esc(w["nab_dal1" if one else "nab_dal"]),
               skool(t["cta_nabidka"])))
