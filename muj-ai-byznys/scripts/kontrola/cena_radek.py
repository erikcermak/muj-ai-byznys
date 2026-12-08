"""The CENA_KUPCE row of 1 way card: its price in the buyer's market, or the oprava that refuses it.

_radek(v, k, kudy) -> (price | None, [oprava]): a table service, an opened page saved as evidence, or an „odhad“ under
strop_odhadu (⅓ of the buyer's loss), its seller in „prodejce“ (a PRODEJCE word | None). A foreign price only for a
„tržiště“ way outside the table markets, converted.
doklad(text, url, trh, dukazy) -> the evidence row behind a page price, or None (its „videno“ dates the saved row).
s_datem(v, k, kudy, dukazy) -> `v` with „, viděno M/RRRR“ of that row when it is an accepted page price (R12 needs a
year), else `v`; a dated row stays as it is.
"""
import re
from fractions import Fraction

from cteni import MENA, MONEY, NUM
from pocet import PLATI, ZA_CO, _castka, _f
from castky import klice
import ceny_trhu
import rychly_cena
from cena_cteni import CENY

CENA_KUPCE = "Kolik ti zaplatí 1 klient"  # the way's own price, never the anchor row CENY[0]
V = {"Česko": "v Česku", "Slovensko": "na Slovensku", "USA": "v USA", "Velká Británie": "ve Velké Británii",
     "Německo": "v Německu", "Rakousko": "v Rakousku"}
PRODEJCE = ("jednotlivec", "firma", "agentura", "tržiště")
VZOR_K = ("„- **%s:** <služba z `ceny-v-cesku.md` nebo `ceny-na-slovensku.md`> · <trh kupce>“, „<cena> · <trh kupce> · "
          "<%s> <odkaz stránky otevřené přes `stranka.py --najdi --trh`>“, nebo „<cena> · <trh kupce> · odhad, protože kupec "
          "přichází o <částka> měsíčně“; trh je %s, cena v 1 z tvarů %s, i „A až B Kč měsíčně“"
          % (CENA_KUPCE, " | ".join(PRODEJCE), " | ".join(ceny_trhu.TRHY), rychly_cena.TVARY))
_PREVOD = re.compile(r"\((?:asi|zhruba) ([^()]*)\)")
_VIDENO = re.compile(r",? viděno [\d./ -]+$")  # the date the save step appends to a page row
_TABULKA = re.compile(r"^tabulka „(?P<s>[^“]+)“ (?P<u>https?://\S+?(?: https?://\S+?)*),? viděno (?P<d>[\d. ]+)$")


def _prodava(r):
    """The seller of table row `r`: its service name's „…, <prodejce>“ tail, else None."""
    tail = r["sluzba"].rpartition(", ")[2]
    return tail if tail in PRODEJCE else None


def _cizi(text, mena):
    """True when `text` names an amount in another currency than `mena`: a converted or foreign-derived price."""
    text = re.sub(r"(?<!\w)(%s) ?(%s)" % (MENA, NUM), r"\2 \1", text or "")  # „$300“ reads as „300 $“
    return any(_castka(m.group(0))[1] != mena for m in MONEY.finditer(text))



def _prevest(text, c, mena):
    """(price, [oprava]): each part of a foreign price carries its own „(asi N <mena>)“ after its amount, 1 rate per
    amount; the price stays as the buyer pays it, only its low end in the goal currency (k_cili) counts the goal."""
    prevody = [_castka(m.group(1)) for m in _PREVOD.finditer(text)]
    casti = [k for k in ("jednou", "mesicne") if c[k]]
    if len(prevody) != len(casti) or any(x is None or not x or x <= 0 or m_ != mena for x, m_ in prevody):
        return None, ["Za každou částku z ciziny dej v závorce 1 přepočet nad 0 do %s, třeba „300 $ (asi 7 000 Kč) "
                      "měsíčně“." % mena]
    k, (x, _) = casti[-1], prevody[-1]  # the goal counts the monthly part when there is one
    return dict(c, k_cili=x * c[k] / c[k + "_do"]), []



def strop_odhadu(c, ztrata_rok):
    """THE cap of an „odhad“ (ceny-v-cesku.md): ⅓ of the buyer's loss, the price's high end compared — the 1st year for
    a monthly or one-off price, 1 piece against 1 month of loss. True when the price is over it."""
    if c["kus"]:
        return Fraction(c.get("jednou_do") or c["jednou"]) * 3 * 12 > ztrata_rok
    rok = Fraction(c.get("jednou_do") or c["jednou"]) + 12 * Fraction(c.get("mesicne_do") or c["mesicne"])
    return rok * 3 > ztrata_rok



def doklad(text, url, trh, dukazy):
    """The evidence row of `url` saved for market `trh` that holds every amount of `text`, or None; the tables count."""
    keys = klice(_PREVOD.sub("", text))
    from adresy import klic
    for r in list(dukazy) + ceny_trhu.dukazy():
        if r.get("trh") == ceny_trhu.TRHY[trh][0] and klic(url) in {klic(u) for u in (r.get("url"), r.get("od")) if u} \
                and keys <= klice(" ".join(r.get("hodnoty") or [])):
            return r
    return None



def _radek(v, k, kudy):
    """(price dict | None, [oprava]) of the CENA_KUPCE row; k = kontext()."""
    trh, mena = k["trh"], (k["cil"] or {}).get("mena") or ceny_trhu.TRHY[k["trh"]][1]
    kusy = [x.strip() for x in v.split(" · ")]
    kde = V.get(trh, trh)
    if len(kusy) == 2 and kusy[1] == trh and ceny_trhu.najdi(kusy[0], trh):  # the short table form, code fills it in
        r = ceny_trhu.najdi(kusy[0], trh)
        return dict(r["cena"], tabulka=r, prodejce=_prodava(r)), []
    if len(kusy) < 3:
        return None, ["Řádek „%s“ piš přesně %s." % (CENA_KUPCE, VZOR_K)]
    text, zeme, zdroj = kusy[0], kusy[1], " · ".join(kusy[2:])
    if zeme not in ceny_trhu.TRHY:
        return None, ["Trh „%s“ neznám: piš přesně 1 z %s, pro tvého kupce „%s“." % (zeme, " | ".join(ceny_trhu.TRHY), trh)]
    ven = zeme != trh and kudy == "tržiště" and zeme not in ceny_trhu.TABULKY
    if zeme != trh and not kudy and zeme not in ceny_trhu.TABULKY:  # cards 2–10 carry no route unless written
        return None, ["Cena z trhu „%s“ platí jen u způsobu přes tržiště: na tuhle kartu přidej řádek „- **Druh výdělku:** "
                      "<kdo> · <za co> · tržiště“, kdo z %s, za co z %s." % (zeme, " | ".join(PLATI), " | ".join(ZA_CO))]
    if zeme != trh and not ven:
        return None, ["Kupec je %s, cena je z trhu „%s“: ta, ani přepočtená, není jeho cena. Dej cenu z `%s` nebo ze "
                      "stránky z jeho země, jinak „odhad, protože …“. Cizí cenu nech jen v „%s“ se zemí, třeba „V USA: 300 $ "
                      "měsíčně“." % (kde, zeme, ceny_trhu.TABULKY.get(trh, "ceny-v-cesku.md"), CENY[0])]
    c = rychly_cena.rozmezi(_PREVOD.sub("", text).replace("  ", " ").strip())
    if not c:
        return None, ["Cenu „%s“ piš v 1 z tvarů %s, rozmezí jako „990 až 1 600 Kč měsíčně“." % (text, rychly_cena.TVARY)]
    vady = []
    if not ven and (_PREVOD.search(text) or c["mena"] != mena or _cizi(zdroj, mena)):
        return None, ["Kupec je %s: piš cenu v %s z jeho trhu, bez přepočtu a bez cizí částky v řádku." % (kde, mena)]
    if ven:
        if c["mena"] != ceny_trhu.TRHY[zeme][1]:
            return None, ["Kupec je %s: cenu piš v jeho měně (%s)." % (V[zeme], ceny_trhu.TRHY[zeme][1])]
        c, vady = _prevest(text, c, mena) if c["mena"] != mena else (c, [])
        if not c:
            return None, vady
    t = _TABULKA.match(zdroj)
    if t:
        r = ceny_trhu.najdi(t["s"], trh)
        if not r or r["text"] != rychly_cena.rozmezi(text)["text"] or not set(t["u"].split()) <= set(r["odkazy"]):
            return None, ["Službu „%s“ s touto cenou a odkazem tabulka `%s` nemá: napiš jen „<služba> · %s“, cenu doplní "
                          "skript." % (t["s"], ceny_trhu.TABULKY.get(trh, ""), trh)]
        return dict(c, tabulka=r, prodejce=_prodava(r)), []
    if zdroj.casefold().startswith("odhad"):
        ztrata = rychly_cena.ztrata(" ".join(_PREVOD.sub("", zdroj).split()))
        if not ztrata or ztrata[1] != c["mena"]:
            return None, ["U odhadu napiš, o kolik kupec přichází, v %s: „odhad, protože kupec přichází o 6 000 %s "
                          "měsíčně“." % (c["mena"], c["mena"])]
        if strop_odhadu(c, ztrata[0]):
            return None, ["Odhad „%s“ je víc než ⅓ toho, o co kupec přichází (%s %s za rok): sniž ho, cena za kus nejvýš ⅓ "
                          "měsíční ztráty." % (c["text"], _f(ztrata[0]), ztrata[1])]
        return dict(c, odhad=True, prodejce=None), vady
    m = re.match(r"^(\S+) (https?://\S+)", _VIDENO.sub("", zdroj))
    if not m or m.group(1) not in PRODEJCE:
        return None, ["Za trh piš, kdo prodává (1 z %s), hned za tím odkaz otevřené stránky, nebo „odhad, protože …“."
                      % " | ".join(PRODEJCE)]
    if k["dukazy"] is not None and not doklad(text, m.group(2), zeme, k["dukazy"]):
        return None, ["Částka „%s“ není ve větě uložené přes `stranka.py --najdi --trh %s` z %s: ulož ji, nebo dej službu z "
                      "tabulky." % (text, ceny_trhu.TRHY[zeme][0], m.group(2))]
    return dict(c, prodejce=m.group(1)), vady



def s_datem(v, k, kudy, dukazy):
    kusy = [x.strip() for x in v.split(" · ")]
    if len(kusy) < 3 or _VIDENO.search(v):
        return v
    c, _ = _radek(v, dict(k, dukazy=list(dukazy)), kudy)
    m = re.match(r"^(\S+) (https?://\S+)$", " · ".join(kusy[2:]))
    r = c and not c.get("tabulka") and not c.get("odhad") and m and doklad(kusy[0], m.group(2), kusy[1], dukazy)
    rok, _, mesic = str((r or {}).get("videno") or "").partition("-")
    if not re.fullmatch(r"20\d\d", rok):
        return v
    return "%s, viděno %s" % (v, "%d/%s" % (int(mesic), rok) if mesic.isdigit() else rok)
