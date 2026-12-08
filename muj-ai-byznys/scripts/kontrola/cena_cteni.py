"""What every way price reads from the plan, below both the K01-P07 reader (zpusoby.py) and the price door.

The card grammar (CENY anchor rows, the „Příklad“ sentence PRIKLAD/PRVNI with G5 and its writer prvni_veta,
„Druh výdělku“ _druh), the goal (_cil), the buyer's market (trh_kupce), the plan's 💰 offers (nabidky, the lead one
hlavni_pismeno) and kontext(p, dukazy), the dict every cena_zpusobu.cena_zpusobu call of 1 plan shares. Never imports zpusoby or the door.
"""
import math
import re
from fractions import Fraction

from cteni import CISLA, MENA, NUM, _money
from pocet import KUDY, PLATI, ZA_CO, _castka, _cislo, _f, _json, cil_startu
from radky import nadpis
import ceny_trhu
import rychly_cena

CENY = ("Za kolik to prodávají jiní", "Kolik za to platí platforma")
G5 = "Je to příklad tržeb před náklady a daněmi, ne garance."
_M = r"(?:%s) ?(?:%s)(?!\w)" % (NUM, MENA)
_KONEC = r" z (?:nabídky „(?P<nab>[^“]+)“|odhadu|ceny) (?:výš|níž)\. %s$" % re.escape(G5)  # Rychlý; offers stand níž
PRIKLAD = re.compile(r"^Na cíl (?P<cil>%s) měsíčně potřebuješ asi (?P<n>[\d ]+) (?P<j>.+?) při ceně asi (?P<cena>%s) "
                     r"(?P<za>za měsíc|za kus|za zakázku|za 1 000 zhlédnutí)%s" % (_M, _M, _KONEC))
_U = r"(?:asi |od )?(?:(?:%s) až )?%s" % (NUM, _M)  # 1 part as the slider's 1st row says it (jeden)
PRVNI = re.compile(r"^Na 1\. placenou zakázku nebo prodej stačí 1 (?P<j>.+?)(?: za |: )(?P<a>(?P<nas>%s) jednorázově za nastavení a "
                   r"(?P<mes>%s) měsíčně za údržbu|(?P<cena>%s))%s" % (_U, _U, _U, _KONEC))  # old plans: „za asi X“
TRH_KUPCE = "Trh kupce"  # code-written row of „Jak budu vydělávat“: the buyer's market, and the mark of a plan priced by it
DOMA = {"Kč": "Česko", "€": "Slovensko", "$": "USA", "£": "Velká Británie"}  # the buyer's market of a goal currency


def _klic(s):
    return re.sub(r"[„“\"]", "", s).strip().rstrip(".").strip().casefold()



def _druh(v):
    parts = [x.strip().rstrip(".") for x in (v or "").split("·")]
    if len(parts) == 3 and parts[0] in PLATI and parts[1] in ZA_CO and parts[2] in KUDY:
        return dict(zip(("plati", "za_co", "kudy"), parts))
    return None



def _usek(t):
    """(low, high, currency) of 1 written part: „asi 5 000 Kč“, „od 5 000 Kč“, „990 až 1 600 Kč“."""
    m = re.match(r"^(?:asi |od )?(?:(%s) až )?(.+)$" % NUM, t)
    hi, mena = _castka(m.group(2))
    return (_cislo(m.group(1)) if m.group(1) else hi), hi, mena


def _priklad(v):
    """{n, jednotka, cena (monthly, else the 1 amount: the door's `od`), cena_do, mena, nabidka, za, jednou(_do),
    mesicne(_do) (setup + monthly only, else None), prvni_mesic (what 1 client pays in month 1)} | None."""
    m = PRIKLAD.match(v or "") or PRVNI.match(v or "")
    if not m:
        return None
    g = m.groupdict()
    nas, mes = (_usek(g[k]) if g.get(k) else None for k in ("nas", "mes"))
    lo, hi, mena = mes or _usek(g["cena"])
    n = _cislo(g["n"]) if g.get("n") else 1
    j_ = lambda x: _json(x) if x is not None else None  # noqa: E731
    return {"n": _json(n), "jednotka": g["j"], "cena": _json(lo), "cena_do": _json(hi), "mena": mena, "nabidka": g["nab"],
            "za": g.get("za"), "jednou": j_(nas and nas[0]), "jednou_do": j_(nas and nas[1]), "mesicne": j_(mes and lo),
            "mesicne_do": j_(mes and hi), "prvni_mesic": _json(lo + (nas[0] if nas else 0))}



def jeden(c):
    """What 1 client pays of a door price (cena_zpusobu), each part as the slider's 1st row says it
    (report/kratce_cisla._castky): a range „A až B“ and an offer bare, an open price „od“, a single estimate „asi“."""
    rng = lambda k: c.get(k + "_do") and c[k + "_do"] != c[k]  # noqa: E731
    pre = "" if rng("jednou") or rng("mesicne") or c.get("zdroj") == "nabidka" else "od " if c.get("otevrena") else "asi "
    s = lambda k: pre + ("%s až %s" % (_f(c[k]), _f(c[k + "_do"])) if rng(k) else _f(c[k]))  # noqa: E731
    if c["jednou"] and c["mesicne"]:
        return rychly_cena.popis(s("jednou"), s("mesicne"), c["mena"])
    return "%s %s" % (s("mesicne" if c["mesicne"] else "jednou"), c["mena"])


def prvni_veta(c):
    """The „Příklad“ sentence without a money goal from a door price, None when the door has no number for it."""
    if not c or not c.get("text") or not c.get("od") or c.get("za") == "za 1 000 zhlédnutí":
        return None
    nab = c.get("nazev_nabidky") if c.get("zdroj") == "nabidka" else None
    zdroj = "z nabídky „%s“ níž" % nab if nab else "z odhadu výš" if c.get("odhad") else "z ceny výš"
    a = jeden(c)  # „za od 150 000 Kč“ is no Czech: an open price follows a colon
    return "Na 1. placenou zakázku nebo prodej stačí 1 %s%s%s %s. %s" % (
        {"za měsíc": "klient", "za kus": "prodej"}.get(c["za"], "zakázka"), ": " if a.startswith("od ") else " za ", a, zdroj, G5)


def castka_vety(v):
    """The amount words of a PRVNI sentence, spaces made plain, else None."""
    m = PRVNI.match(v or "")
    return re.sub(r"\s", " ", m.group("a")) if m else None



def nabidky(p):
    """[{letter, name, cena (rychly_cena.cena), ztrata (yearly, currency) | None}] of the plan's 💰 blocks, in order."""
    return [o for o in _bloky(p) if o["cena"]]


def _bloky(p):
    """Every 💰 block, a price it does not say readably too (cena None)."""
    out, cur = [], None
    for x in p.lines:
        h = nadpis(x)
        if h and h[0] <= 3:
            m = re.match(r"^💰[ \t]+([A-Z])\b[^„]*(?:„([^“]+)“)?", h[1]) if h[0] == 3 else None
            cur = {"letter": m.group(1), "name": m.group(2), "cena": None, "ztrata": None, "listek": {}} if m else None
            out += [cur] if cur else []
        elif cur is not None:
            t = re.match(r"^(?:- )?(?:💰 )?\*\*(?:💰 )?Tvoje cena:\*\*[ \t]*(.+?)\.?(?:[ \t]+Kupující dostane .*)?$", x)
            if t and not cur["cena"]:  # the whole value, else its 1st sentence after the column name („Doporučený, …“)
                cur["cena"] = rychly_cena.cena(t.group(1)) or rychly_cena.cena(
                    re.sub(r"^[^\d,]+, ", "", t.group(1).split(". ")[0]).rstrip("."))
            s = re.match(r"^\| \*\*(Nastavení jednorázově|Měsíčně)\*\* \| ([^|~]*\d[^|~]*?) \|$", x)
            if s:  # the 1-column sheet the page reads too, for a „Tvoje cena“ line in free words
                cur["listek"][s.group(1)[0]] = s.group(2)
            if re.match(r"- \*\*(?:Kolik|Koľko) .*probl", x) and not cur["ztrata"]:
                cur["ztrata"] = rychly_cena.ztrata(x)
    for o in out:
        n, m = map(o.pop("listek").get, "NM")
        o["cena"] = o["cena"] or rychly_cena.cena(" a ".join(
            ["%s %s" % (n, "nastavení" if m else "jednorázově")] * bool(n) + ["%s měsíčně" % m] * bool(m)))
    return out



def hlavni_pismeno(lines, nazvy):
    """The letter of the offer the plan leads with, the 1 reader of the door, the page model and Rychlý's last step:
    the 1st „…“ of the „Hlavní obor, nabídka a cesta“ row that is a name in `nazvy` ({key: its names}, by _klic), else None."""
    row = next((x for x in lines if re.search(r"\*\*\W*Hlavní obor, nabídka a cesta:\*\*", x)), "")  # an icon may lead
    return next((L for q in re.findall(r"„([^“]+)“", row) for L, names in nazvy.items()
                 if _klic(q) in {_klic(x) for x in names if x}), None)


def _rec(p, bloky):
    """The lead offer: the priced 💰 block the row names (a same name: the later), else the last priced one of its
    letter; the 1st priced only when the row names no 💰 block."""
    offers = [o for o in bloky if o["cena"]]
    i = hlavni_pismeno(p.lines, {i: [bloky[i]["name"]] for i in reversed(range(len(bloky)))})
    if i is None:
        return offers[0] if offers else None
    return bloky[i] if bloky[i]["cena"] else next((o for o in reversed(offers) if o["letter"] == bloky[i]["letter"]), None)



def trh_kupce(p, cil):
    """The buyer's market, derived once: the code-written TRH_KUPCE row, else the goal currency, else the plan's language."""
    row = next((m.group(1).strip().rstrip(".") for m in (re.match(r"^- \*\*%s:\*\*[ \t]*(.+)$" % TRH_KUPCE, x)
                                                        for x in p.lines) if m), None)
    if row in ceny_trhu.TRHY:
        return row
    if cil and cil["mena"] in DOMA:
        return DOMA[cil["mena"]]
    return "Slovensko" if any(re.search(r"\b(?:Koľko|mesačne|zarábať|Odkiaľ)\b", x) for x in p.lines[:80]) else "Česko"



def kontext(p, dukazy=None):
    """What every way price of 1 plan shares: {cil, trh, nabidky, rec, dukazy, nova}. `dukazy` = evidence rows (None:
    the page, which has none: a typed price is then trusted as saved); `nova` = the plan carries TRH_KUPCE."""
    bloky, cil = _bloky(p), _cil(p)
    offers = [o for o in bloky if o["cena"]]
    return {"cil": cil, "trh": trh_kupce(p, cil), "nabidky": offers, "rec": _rec(p, bloky), "dukazy": dukazy,
            "nova": any(re.match(r"^- \*\*%s:\*\*" % TRH_KUPCE, x) for x in p.lines)}



def _cil(p):
    gi, gv = p.row(p.part(CISLA), "Cíl měsíčně")
    if not _money(gv or "")[0]:
        gv = cil_startu(p.lines)
    castka, mena = _castka(gv)
    return {"castka": _json(castka), "mena": mena} if castka else None



def _rozsah(goal, price, za, jednotka):
    """(lo, hi): N = goal ÷ price up, hi = lo 2 digits."""
    x = Fraction(goal) / Fraction(price) * (1000 if za == "za 1 000 zhlédnutí" and not jednotka.startswith("tisíc")
                                            else 1)
    lo = math.ceil(x)
    q = 10 ** max(0, len(str(lo)) - 2)
    return lo, math.ceil(Fraction(lo, q)) * q

