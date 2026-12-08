"""cena_zpusobu(): THE price of 1 way for every reader (page, map, slider, výdělek check, the K01-P07 checks).

Its contract is the function's docstring; the row it reads is cena_radek.py, the plan reads cena_cteni.py.
"""
import re
from fractions import Fraction

from cteni import MENA, MONEY, NUM
from pocet import _castka, _f, _json, _tvar
import ceny_trhu
import rychly_cena
from cena_cteni import _druh, _klic, _priklad, _rozsah
from cena_radek import CENA_KUPCE, V, _PREVOD, _cizi, _radek

STROP_KUSU = 100  # more single sales a month than a beginner makes: the buyer takes a batch, price it per order
KUS = {"za měsíc": ("klienta", "klienty", "klientů"), "za kus": ("prodej", "prodeje", "prodejů"),
       "za zakázku": ("zakázku", "zakázky", "zakázek"), "za 1 000 zhlédnutí": ("zhlédnutí",) * 3}


AGENTURA = ("Agentura ti platí míň, než bere od svého klienta: cena %s je cena koncového klienta. Dej řádek tabulky "
            "nebo stránku od jednotlivce nebo firmy, jinak odhad z toho, o co agentura přichází.")
KDO_PLATI = ("Cena „%s“ je od agentury. Přidej na kartu řádek „- **Druh výdělku:** <kdo platí> · <za co> · <kudy>“. "
             "Kdo platí: agentura, když ti platí agentura, nebo firmy, když prodáváš firmám bez agentury.")


def _za(c):
    return "za měsíc" if c["mesicne"] else "za kus" if c["kus"] else "za zakázku"



def _pocet(c, za, cil):
    """(n, jednotka) of the goal at the price's low end, or (None, None) across currencies."""
    od = c.get("k_cili") or c["mesicne"] or c["jednou"]  # k_cili: a foreign price's low end in the goal currency
    if not cil or (c["mena"] != cil["mena"] and not c.get("k_cili")) or not od:
        return None, None
    n, _ = _rozsah(cil["castka"], od, za, "")
    forms = rychly_cena.JEDNOTKY.get(c.get("jednotka") or "") if za == "za kus" and c.get("jednotka") != "kus" else None
    return n, _tvar(n, forms or KUS[za])



def _vysledek(zdroj, c, cil, trh=None, odhad=False, **k):
    za = k.pop("za", None) or _za(c)
    n, j = _pocet(c, za, cil)
    j_ = lambda x: _json(x) if x else 0  # noqa: E731  the page model is written to report.json
    return {"zdroj": zdroj, "odhad": odhad, "trh": trh, "za": za, "jednou": j_(c["jednou"]), "jednou_do": j_(c.get("jednou_do")),
            "mesicne": j_(c["mesicne"]), "mesicne_do": j_(c.get("mesicne_do")), "kus": c["kus"],
            "kus_jednotka": c.get("jednotka"), "otevrena": bool(c.get("otevrena")), "mena": c["mena"], "text": c["text"],
            "od": j_(c["mesicne"] or c["jednou"]), "k_cili": j_(c.get("k_cili")), "n": n, "jednotka": j, "srovnani": None, "varovani": [], **k}



ZEME = (("USA", r"USA|US\b|americk|Colorado|Texas|Kaliforni"), ("Velká Británie", r"Británi|UK\b|Anglii|London"),
        ("Německo", r"Německ|Deutsch"), ("Rakousko", r"Rakous"))
MENA_ZEME = {"$": "USA", "£": "Velká Británie", "Kč": "Česko"}


def _srovnani(ceny, mena):
    """„V USA: 300 $ měsíčně“: the anchor's own amount in another currency than `mena` (never one in its „odhad,
    protože …“ reason) with its country, else „V zahraničí“; the foreign comparison of a way without a buyer-market
    price. None when there is none or its period is unknown."""
    text = re.split(r"\b(?:odhad|protože|pretože)\b", _PREVOD.sub("", ceny or ""), maxsplit=1)[0]
    text = re.sub(r"(?<!\w)(%s) ?(%s)" % (MENA, NUM), r"\2 \1", text)
    m = next((x for x in MONEY.finditer(text) if _castka(x.group(0))[1] != mena), None)
    if not m:
        return None
    x, cizi = _castka(m.group(0))
    zeme = next((z for z, rx in ZEME if re.search(rx, ceny)), MENA_ZEME.get(cizi))
    za, _ = rychly_cena.obdobi(text[m.end():])
    slovo = za in ("za měsíc", "za kus", "za zakázku") and rychly_cena.rytmus(za != "za měsíc", za == "za měsíc", kus=za == "za kus")
    if not slovo:
        return None
    return "%s: %s %s %s" % (V[zeme][:1].upper() + V[zeme][1:] if zeme else "V zahraničí", _f(x), cizi, slovo)


def _mimo(nabidka, pasmo):
    """True when an offer's 1st year is over 3× the band's top or under ⅓ of its bottom (same currency only)."""
    do = Fraction(pasmo.get("jednou_do") or pasmo["jednou"]) + 12 * Fraction(pasmo.get("mesicne_do") or pasmo["mesicne"])
    return nabidka["mena"] == pasmo["mena"] and not pasmo["kus"] and not nabidka["kus"] and (
        nabidka["rok"] > 3 * do or 3 * nabidka["rok"] < pasmo["rok"])


def cena_zpusobu(rows, ceny, k, nazev=None, hlavni=False):
    """THE price of 1 way: {zdroj: nabidka | tabulka | trh | odhad | kotva | None, text, jednou(_do), mesicne(_do), kus,
    kus_jednotka, otevrena, mena, za, od (the low end the slider and goal use), n, jednotka, odhad, trh, nabidka,
    tabulka (service, links, date) | None, srovnani (foreign anchor, display only), vady: [oprava], varovani}.
    Order: the offer that sells the way (the plan's lead offer `rec` for the main way, an offer of the same name for
    another) › the CENA_KUPCE row in the buyer's market (table, opened page with evidence, or a capped „odhad“) ›
    an older plan's linked anchor in the goal currency › None: no number. A row sold by an agency is an end-client
    price: an agency payer never takes it, a card without „Druh výdělku“ is asked who pays. k = kontext(p)."""
    cil, trh = k["cil"], k["trh"]
    druh = _druh((rows.get("Druh výdělku") or (0, None))[1])
    o = k["rec"] if hlavni else next((x for x in k["nabidky"] if nazev and x["name"] and _klic(x["name"]) == _klic(nazev)), None)
    v = rows.get(CENA_KUPCE, (0, None))[1]
    c, vady = _radek(v, k, druh and druh["kudy"]) if v else (None, [])
    bez = "Druh výdělku" not in rows
    if c and c["prodejce"] == "agentura" and (bez or druh and druh["plati"] == "agentura"):
        vady.append(KDO_PLATI % c["text"] if bez else
                    AGENTURA % ("z tabulky" if c.get("tabulka") else "od agentury"))
        c = None
    if o:
        out = _vysledek("nabidka", dict(o["cena"], jednou_do=o["cena"]["jednou"], mesicne_do=o["cena"]["mesicne"]), cil,
                        trh=trh)
        mimo = c and trh in ceny_trhu.TABULKY and _mimo(o["cena"], c)
        return dict(out, nabidka=o["letter"], nazev_nabidky=o["name"], vady=[], varovani=[
            "Nabídka „%s“ za %s je daleko od ceny %s pro tuto práci (%s): ověř ji v `%s`." % (
                o["name"] or o["letter"], o["cena"]["text"], V[trh], c["text"], ceny_trhu.TABULKY[trh])] if mimo else [])
    if c and not c.get("tabulka") and rychly_cena.tvar(c):
        vady.append("Cena „%s“ nemá tvar podle práce: nastavení aspoň 3× měsíční částka a nikdy skoro stejné jako "
                    "měsíčně, jinak jen měsíčně nebo jen jednorázově." % c["text"])
        c = None
    if c:
        zdroj = "tabulka" if c.get("tabulka") else "odhad" if c.get("odhad") else "trh"
        t = c.get("tabulka")
        out = _vysledek(zdroj, c, cil, trh=trh, odhad=bool(c.get("odhad")),
                        tabulka={"sluzba": t["sluzba"], "odkazy": t["odkazy"], "videno": ceny_trhu.videno(t)} if t else None)
        if c["kus"] and out["n"] and out["n"] > STROP_KUSU:
            vady.append("Při ceně %s za kus potřebuješ %s prodejů měsíčně, tolik začátečník neprodá: kupec bere víc kusů "
                        "naráz, piš cenu za 1 zakázku (kusy × cena za kus)." % ("%s %s" % (_f(c["jednou"]), c["mena"]),
                                                                       _f(out["n"])))
            out.update(n=None, jednotka=None)
        return dict(out, vady=vady)
    p = _priklad(rows.get("Příklad", (0, None))[1]) if not v and not k["nova"] else None
    mena = cil["mena"] if cil else None
    if p and p["mena"] == mena and not _cizi(ceny, mena) and re.search(r"https?://", ceny or ""):
        x = Fraction(str(p["cena"]))
        za = p["za"] or "za zakázku"
        jednou, mesicne = (0, x) if za == "za měsíc" else (x, 0)
        c = {"jednou": jednou, "mesicne": mesicne, "kus": za == "za kus", "mena": mena,
             "text": "%s %s %s" % (_f(x), mena, za)}
        out = _vysledek("kotva", c, cil, trh=trh, odhad=bool(re.search(r"\bodhad", ceny or "")), za=za)
        ok = not (za == "za kus" and out["n"] and out["n"] > STROP_KUSU)
        return dict(out, vady=vady) if ok else dict(out, n=None, jednotka=None, vady=vady)
    return {"zdroj": None, "odhad": True, "trh": trh, "text": None, "n": None, "jednotka": None, "nabidka": None, "za": None,
            "od": None, "mena": None, "jednou": 0, "mesicne": 0, "kus": False, "otevrena": False,
            "tabulka": None, "srovnani": _srovnani(ceny, mena or ceny_trhu.TRHY[trh][1]), "vady": vady, "varovani": []}
