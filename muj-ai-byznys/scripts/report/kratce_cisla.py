"""Every number the short page computes: 1 way's price, goal count and slider, an offer's „víc než“ sums.

spocti(model, lang) is the one computation; kratce.build places it in the slots and zobrazene(md) runs it again for
the number trace (plan P-4), so a slot never vouches for itself. The card and every slider row are 1 call, _castky
(owner 2026-12-05); pokryti.soucty checks the rows (jezdce). A missing input is None.
"""
import re
from fractions import Fraction

from . import cenik, kratce_fakta, pole
from .dlazdice import do_cile, v_mesici
from .kratce_slova import pocet
from .kratce_text import SLOVA, po_slovensku
from .verze import kontrola

kontrola()
from cteni import MENA, MONEY, NUM  # noqa: E402
from pocet import _castka, f  # noqa: E402
import rychly_cena  # noqa: E402  the 1 place that names a price's parts
import cena_zpusobu  # noqa: E402  its KUS: the door's count words
from vlastni_ceny import dolu  # noqa: E402  the one rounding of own amounts

NEJMENE, NEJVIC = 10, 500  # the slider's shortest and longest top end
DELSI = 2000  # SEC-11: a longer „part“ of an offer is no part, and NAZEV backtracks over long runs of spaces
MESIC = re.compile(r"((?:%s) ?(?:%s))\s+(?:měsíčně|mesačne)" % (NUM, MENA))
KUS = re.compile(r"(?:;|,(?=\s+(?:🎁\s*)?(?:bonus\s+)?„))\s+(?![^()]*\))")  # Úplný: „A: 299 Kč (zdroj); B: …“
NAZEV = re.compile(r"^(?:🎁\s*)?(?:bonus\s+)?(?:„([^“]+)“([^,(]*?)|([^(:]+?))\s*(?=,|:|\(|\basi\b|$)", re.I)
ODHAD = re.compile(r"\b(odhad:? \d[^()]*)")  # „odhad: hodiny krát 310 Kč“ without its hours says nothing


def _kc(x, mena):
    return "%s %s" % (f(x), mena)


def vic_nez(text, lang="cs"):
    """„2 700 Kč“ -> „víc než 2 690 Kč“; another text comes back as it is, "" and None as None."""
    m = MONEY.fullmatch((text or "").strip())
    if not m:
        return text or None
    x, mena = _castka(m.group(0))
    low = Fraction(dolu(x, mena))
    return SLOVA[lang]["vic_nez"] % _kc(low, mena) if 0 < low < x else text


def _z_nabidky(c):
    """An old plan's lead offer price (cenik.cena_sloupce) in the door's shape, for a way the door gave no price."""
    x = lambda s: _castka("%s %s" % (s, c["mena"]))[0] if s else 0  # noqa: E731
    j, m = x(c["once"]), x(c["monthly"])
    return {"zdroj": "nabidka", "za": "za měsíc" if m else "za kus" if c["kus"] else "za zakázku", "jednou": j,
            "mesicne": m, "kus": c["kus"], "mena": c["mena"], "od": m or j, "n": None, "text": "nabídka"}


def _krat(lo, hi, i, asi):
    """1 part × i: „A až B“ both ends exact, else 1 amount; a single estimate (`asi`) above 1× down to 2 leading digits."""
    lo, hi = Fraction(str(lo or 0)) * i, Fraction(str(hi or lo or 0)) * i
    if hi > lo:
        return "%s až %s" % (f(lo), f(hi))
    q = 10 ** (len(str(int(lo))) - 2) if asi and i > 1 and lo >= 1000 else 1
    return lo // q * q


def _castky(c, lang, i=1):
    """[(„+ …“, door label)] of the door's price × `i` sales in card order (the card: i = 1). A range or the offer's
    price is exact, an open price says „od“, a single estimate „asi“; an estimate's label says „odhad“."""
    if c["za"] == "za 1 000 zhlédnutí":
        parts = [(_kc(Fraction(str(c["od"])), c["mena"]), None)]
    else:
        rng = any(c.get(k + "_do") and c[k + "_do"] != c[k] for k in ("jednou", "mesicne"))
        asi = not rng and not c.get("otevrena") and c.get("zdroj") != "nabidka"
        parts = rychly_cena.casti(_krat(c["jednou"], c.get("jednou_do"), i, asi), _krat(c["mesicne"], c.get("mesicne_do"), i, asi),
                                  c["mena"], lang, c["kus"], c.get("kus_jednotka"))
    a = " ".join(x for x, _ in parts)
    pre = "" if " až " in a or c.get("zdroj") == "nabidka" else "od " if c.get("otevrena") else "asi "
    return [("+ " + pre + x, (label + ", " if label else "") + SLOVA[lang]["odhad"] if c.get("odhad") else label)
            for x, label in parts]


def _kusy(c, lang):
    """The 3 forms of what a one-time or per-piece way counts („článek“, „zakázku“), None for a monthly one."""
    if c["za"] == "za měsíc":
        return None
    forms = rychly_cena.JEDNOTKY.get(c.get("kus_jednotka") or "kus") if c["kus"] else None
    return [po_slovensku(x, lang) for x in forms or cena_zpusobu.KUS["za kus" if c["kus"] else "za zakázku"]]


def radek(c, lang, i, kusy):
    """Slider row `i`: {kolik: „3 články měsíčně:“ | None, castky: [(amount, label | None)]}, labels only when monthly."""
    parts = _castky(c, lang, i)
    if not kusy:
        return {"kolik": None, "castky": parts}
    return {"kolik": SLOVA[lang]["kusy"] % (i, pocet(i, kusy)), "castky": [(a, None) for a, _ in parts]}


def text_radku(r):
    """1 slider row as the page says it, tags dropped."""
    return " ".join(([r["kolik"]] if r["kolik"] else []) + [a + (" " + label if label else "") for a, label in r["castky"]])


def _jezdec(c, n, lang, w):
    """From 1 client up to past the goal count `n` (never under NEJMENE, never over NEJVIC)."""
    kusy, top = _kusy(c, lang), min(max(2 * (n or 1) - 1, NEJMENE), NEJVIC)
    return {"min": 1, "max": top, "start": 1, "otazka": w["kolik_kusu"] % kusy[2] if kusy else w["kolik_klientu"],
            "soucty": [radek(c, lang, i, kusy) for i in range(1, top + 1)]}


def je_podil(plati):
    """True when a platform sends only a share; a share „navíc, do cíle nepočítám“ is an addition to a paid price."""
    t = (plati or "").casefold()
    return "platform" in t and ("podíl" in t or "podiel" in t) and not re.search(r"navíc|navyše|nepočítám", t)


def _kdo(za, podil, w):
    """The label over the price: who pays; the period is the amount's own door label, so it is never said here too."""
    return w["kdo_podil" if podil else "kdo_zhlednuti" if za == "za 1 000 zhlédnutí" else "kdo_1"]


def zpusob(r, offer=None, d=None, prvni=None, lang="cs"):
    """The computed slots of 1 way; `offer`, `d` and `prvni` (the calculator's dict and first month) only for the main way.
    The price is the door's (cena_zpusobu.py); `offer` only sets the goal (an old plan without a door price: its price
    too). `pay`/`nastaveni` = (amount, label | None); no price shows the labelled foreign one or that it has none."""
    w, sk, rc = SLOVA[lang], r.get("skupina"), r.get("cena") or {}
    c = rc if rc.get("text") else _z_nabidky(offer["cena"]) if (offer or {}).get("cena") else None
    podil, pay, setup, n, cil = je_podil(r.get("plati")), None, None, None, ""
    if c:
        parts = _castky(c, lang)
        pay, setup = parts[-1], parts[0] if len(parts) == 2 else None
        n, cil = c.get("n"), "%s%s %s" % (w["asi"], f(c["n"]), po_slovensku(c["jednotka"], lang)) if c.get("n") else ""
        if d:  # the main way sold by the offer: the calculator's goal
            cil = do_cile(d)
            kolik = re.match(r"[\d ]+", cil)
            n, cil = int(kolik[0].replace(" ", "")) if kolik else None, po_slovensku(cil, lang)
    elif rc and not podil:
        pay = (w["srovnani"] % po_slovensku(rc["srovnani"], lang) if rc.get("srovnani") else w["bez_ceny"], None)
    za = (c or {}).get("za")
    zhlednuti = za == "za 1 000 zhlédnutí" or re.search(r"zhl[ée]dnut|zhliadnut|zobrazen", (r.get("priklad") or {}).get("jednotka") or "")
    if pay and podil:  # a platform's share has no period of its own
        pay, setup = (w["podil"] % pay[0][2:], None), None
    kdy = po_slovensku(prvni or (r.get("kdy") or {}).get("pasmo"), lang)
    return {"plus": pay[0] if pay else None, "pay": pay, "nastaveni": setup, "podil": podil,
            "cena": ({"kdo": _kdo(za, podil, w)} if c else {"kdo": w["kdo_bez"]}) if pay else None,
            "cislo": bool(c), "odhad": bool((c or {}).get("odhad")),
            "na_cil": w["na_cil"] % cil if cil and not podil else None, "kdy_text": kdy,
            "narocnost": w["snadne" if sk in pole.SNADNE else "narocne"] if sk in pole.NAME else None,
            "potencial": w["vetsi" if sk in pole.VIC else "mensi"] if sk in pole.NAME else None,
            "jezdec": _jezdec(c, n, lang, w) if c and not podil and not zhlednuti else None}


def polozky(casti):
    """[{nazev, odhad?, hodnota?, bonus}] of an offer's parts, in every shape Rychlý and Úplný plans write them."""
    out = []
    for s in (x for c in casti or [] if len(c) <= DELSI for x in KUS.split(c)):
        m = NAZEV.match(s.strip())
        if not m:
            continue
        nazev = (m[1] + re.sub(r"\s+$", "", m[2])) if m[1] else m[3]
        money, odhad = MONEY.search(s, m.end()), ODHAD.search(s)
        mes = re.match(r" (?:měsíčně|mesačne)", s[money.end():]) if money else None
        asi = "asi " if money and s[:money.start()].endswith("asi ") else ""
        out.append({"nazev": nazev.strip(), "odhad": odhad[1].strip() if odhad else None,
                    "hodnota": asi + money[0] + (mes[0] if mes else "") if money else None,
                    "bonus": bool(re.match(r"\s*(?:🎁|bonus\b)", s, re.I))})
    return out


def nabidka(o, lang="cs"):
    pol = [dict(x, hodnota=po_slovensku(x["hodnota"], lang)) for x in polozky(o.get("casti"))]  # the plan's own unit words are Czech
    c = o.get("cena")
    return {"polozky": pol, "ceny": [("+ " + x, label) for x, label in cenik.casti(c, lang)], "rok": bool(c and c["monthly"]),
            "hodnota_txt": vic_nez(o.get("hodnota"), lang), "usetri_txt": vic_nez(o.get("usetri"), lang)}


def zpusoby_modelu(model):
    """The ways of the page model: Rychlý keeps them at the top, Úplný in its own card; None without any."""
    card = next((s for s in model["sections"] if s["id"] == "zpusoby"), {})
    z = model.get("zpusoby") or next((b["z"] for b in card.get("body") or [] if b["kind"] == "pole"), None)
    return z if z and z.get("radky") else None


def spocti(model, lang):
    """Every number is the model's."""
    z = zpusoby_modelu(model) or {}
    b = next((x for x in model.get("penize") or [] if x["kind"] == "vydelek"), None)
    d = b["d"] if b and b["d"].get("mesice") else None
    offers = model["hero"].get("offers") or []
    first = d and d.get("prvni_penize")
    rows = {}
    for r in z.get("radky") or []:
        c = r.get("cena") or {}
        main = r["n"] == z.get("hlavni")
        o = next((o for o in offers if c.get("zdroj") == "nabidka" and o["letter"] == c.get("nabidka")), None) or (
            next((o for o in offers if o["rec"]), None) if main and z.get("stara") else None)  # pre-release-2: no door price, the lead offer
        rows[r["n"]] = zpusob(r, o, d if main and o else None, v_mesici(first["n"]) if main and first else None, lang=lang)
    return {"zpusoby": rows, "nabidky": {o["letter"]: nabidka(o, lang) for o in model.get("cenik") or []}}


def _texty(x):
    if isinstance(x, dict):
        return [t for v in x.values() for t in _texty(v)]
    if isinstance(x, (list, tuple)):
        return [t for v in x for t in _texty(v)]
    return [str(x)] if isinstance(x, (str, int)) and not isinstance(x, bool) else []


def _znovu(md):
    """spocti of the plan text alone, None for a plan no page can be made of."""
    from . import prehled
    try:
        return spocti(prehled.build(md, None), kratce_fakta.jazyk(md))
    except prehled.Chyba:
        return None


def zobrazene(md):
    """The text of every number the short page may show beyond the plan's own, without the sliders: computed from `md`
    again, plus the facts."""
    x = _znovu(md)
    if not x:
        return ""
    ways = [{k: v for k, v in z.items() if k != "jezdec"} for z in x["zpusoby"].values()]
    return " · ".join(_texty({**x, "zpusoby": ways}) + kratce_fakta.texty(kratce_fakta.jazyk(md)))


def jezdce(md):
    """{way number: its slider, plus `texty`, its rows as the page says them} computed from `md` again, for
    pokryti.soucty."""
    return {n: dict(z["jezdec"], texty=[text_radku(x) for x in z["jezdec"]["soucty"]])
            for n, z in ((_znovu(md) or {}).get("zpusoby") or {}).items() if z["jezdec"]}
