"""Honest Rychlý money (plan 2026-12-02 H1, H5, H6): kontrola(p) -> [(kod, line index, oprava)].

Offers (a 💰 block in the shape code writes): price in the grammar, parts above the 1st year and within the buyer's
yearly loss, price ≤ 1/3 of that loss, multiple ≤ 10×, no 2 obory with 1 price and 1 set of part values (a copy).
Ways: „výdělek“ 3+ is backed by price × MESICNE_KLIENTU ≥ PODIL of the goal, and a price is compared only with the same
kind of payment; a way's price is the door's (cena_zpusobu.py).
"""
import re
from fractions import Fraction

from pocet import _castka, _f
from radky import nadpis
import rychly_cena
from rychly_cenik import CAST, KRAT, TVOJE, V_TABULCE
import skupiny
from stop import KOD_BEZ_CENY
from ceny_trhu import TABULKY
from cena_cteni import CENY
from cena_radek import CENA_KUPCE
from zpusoby import _cteni

MESICNE_KLIENTU = 5  # rychly.md: a beginner holds at most 5 clients a month
STROP = 5  # 1 payment above 5× the monthly goal is a big firm's price, not a beginner's
PODIL = Fraction(1, 4)  # the share of the goal from which earnings count as „vyšší“
CENIK = re.compile(r"^💰[ \t]+([A-Z])\b")
KRATKE = re.compile(r"^- \*\*(Cena|Části):\*\*[ \t]*(.*)$")
MESIC = re.compile(r"měsíčn|mesačn|každý měsíc|každý mesiac|začátku měsíce|začiatku mesiaca", re.I)
SMES = re.compile(r"nastaven|zaveden", re.I)  # a one-off part before the monthly one
JEDNOU = re.compile(r"1×|jednoráz", re.I)
BLIZKO = ("Nastavení %s %s je skoro stejné jako měsíčně %s %s, tak se cena nikdy nedělá. Vyber 1 ze 4 tvarů podle práce "
          "z `ceny-v-zahranici.md`, „Nastavení a měsíc“.")
STAVBA = ("Nastavení %s %s je víc než měsíčně %s %s, ale méně než 3×: stavba se správou má nastavení aspoň 3× měsíční "
          "částku, malý poplatek za start nejvýš polovinu měsíční částky. Vyber 1 ze 4 tvarů podle práce.")
KOPIE = ("Nabídky %s jsou pro jiné kupce, ale mají stejnou cenu (%s) i stejné hodnoty částí (%s %s): to je 1 nabídka "
         "zkopírovaná. Spočítej „Cena“ a „Části“ každé nabídky znovu z jejího vlastního řádku „Kolik … problém stojí“ (hodiny "
         "a cena hodiny toho kupce) a z jejího řádku „Za kolik to prodávají jiní“.")
DRUH = "Cenu porovnávej jen s něčím, co má stejný druh platby: %s. Najdi nabídku se stejnou platbou, nebo napiš vlastní odhad se stejnou platbou."


def _bloky(p):
    """[(heading line, end)] of the 💰 blocks of chunk rychly-nabidky."""
    span = p.chunk("rychly-nabidky")
    heads = [i for i in range(*span) if nadpis(p.lines[i]) and nadpis(p.lines[i])[0] <= 3] if span else []
    return [(a, b) for a, b in zip(heads, heads[1:] + [span[1]]) if CENIK.match(nadpis(p.lines[a])[1])] if heads else []


def _nectene(p, a, b):
    """The „Cena“ and „Části“ rows code left as the model wrote them, because the grammar refused them."""
    rows = {m.group(1): (i, m.group(2)) for i in range(a, b) for m in [KRATKE.match(p.lines[i])] if m}
    if not rows:
        return []
    i, text = rows.get("Cena", (a, ""))
    out = [] if rychly_cena.cena(text) else [(KOD_BEZ_CENY, i, rychly_cena.vada(text))]
    j = rows.get("Části", (a,))[0]
    bad = [k for k in range(j + 1, b) if re.match(r"[ \t]+\S", p.lines[k]) and not CAST.match(p.lines[k])]
    vzor = "Část piš přesně „  - „<část>“ N Kč (odhad: N hodin × N Kč za hodinu kupce)“, částku nad 0 ve stejné měně jako „Cena“."
    return out + [(KOD_BEZ_CENY, k, vzor) for k in bad] or [(KOD_BEZ_CENY, j, vzor)]


def meze(rok, total, loss, jednou=0, mesicne=0):
    """The limits an offer breaks: price of the 1st year, value of its parts, the buyer's yearly loss | None, and the
    shape rules of every price (rychly_cena.tvar: setup near monthly, a build's setup under 3× monthly)."""
    return {k for k, zle in (("soucet", total <= rok), ("krat", total > rok and total > KRAT[1] * rok),
                             ("tretina", loss and rok * 3 > loss), ("ztrata", loss and total > loss),
                             ) if zle} | rychly_cena.tvar({"jednou": jednou, "mesicne": mesicne})


def meze_karty(cena, cil, vydelek):
    """The limits a way's price breaks against the monthly goal, both in 1 currency."""
    return {k for k, zle in (("vydelek", vydelek >= 3 and cena * MESICNE_KLIENTU < Fraction(cil) * PODIL),
                             ("strop", cena > STROP * Fraction(cil))) if zle}


def _nabidka(p, a, b):
    """(findings, copy key | None) of 1 💰 block; the key = price + its parts' values, the same for a copied offer."""
    lines = {i: p.lines[i] for i in range(a, b)}
    co = next((i for i, x in lines.items() if x.startswith("| **Co v něm je**")), None)
    parts = V_TABULCE.findall(lines[co]) if co is not None else []
    i, m = next(((i, m) for i, m in ((i, TVOJE.match(x)) for i, x in lines.items()) if m), (a, None))
    if not parts or not m:
        return [], None
    c = rychly_cena.cena(m.group(1))
    if not c:
        return ([] if "Doporučený" in m.group(1) else [(KOD_BEZ_CENY, i, rychly_cena.vada(m.group(1)))]), None
    hodnoty = [_castka(x[2]) for x in parts]
    klic = (c["jednou"], c["mesicne"], c["mena"], tuple(sorted(hodnoty)))
    out, total = [], sum(h[0] for h in hodnoty)
    add = lambda at, oprava: out.append(("F-RYCHLY-CENIK", at, oprava))  # noqa: E731
    rok = "%s %s" % (_f(c["rok"]), c["mena"])
    z, loss = next(((k, rychly_cena.ztrata(x)) for k, x in lines.items() if re.match(r"- \*\*(?:Kolik|Koľko) .*probl", x)),
                   (a, None))
    zle = meze(c["rok"], total, loss[0] if loss and loss[1] == c["mena"] else None, c["jednou"], c["mesicne"])
    if "blizko" in zle:
        add(i, BLIZKO % (_f(c["jednou"]), c["mena"], _f(c["mesicne"]), c["mena"]))
    if "stavba" in zle:
        add(i, STAVBA % (_f(c["jednou"]), c["mena"], _f(c["mesicne"]), c["mena"]))
    if "soucet" in zle:
        add(co, "Součet částí (%s) musí být vyšší než cena za 1. rok (%s): sniž cenu, nebo přidej část, která kupci opravdu "
            "něco ušetří." % (_f(total), rok))
    if "krat" in zle:
        add(co, "Hodnota je %d× cena, ukázat smíš nejvýš %d×: hodnota části je to, co ušetří kupec, ne tvoje hodiny. Sniž "
            "hodnoty, nebo zvedni cenu." % (total // c["rok"], KRAT[1]))
    if "tretina" in zle:
        add(i, "Cena za 1. rok (%s) je víc než 1/3 ztráty kupce za rok (%s): sniž cenu, nebo vyber větší problém."
            % (rok, _f(loss[0])))
    if "ztrata" in zle:
        add(co, "Části mají hodnotu %s, to je víc, než kolik kupce problém stojí za rok (%s): sniž jejich hodnoty."
            % (_f(total), _f(loss[0])))
    k = next((k for k, x in lines.items() if x.startswith("- **%s" % CENY[0])), None)
    if k is not None:
        je = {rychly_cena.obdobi(x[m.end():])[0] for x in [lines[k]] for m in re.finditer(rychly_cena._A, x)} - {None}
        if c["mesicne"] and c["jednou"]:
            je -= {"za zakázku"}
        if je and (("za měsíc" in je) if not c["mesicne"] else ("za měsíc" not in je)) and len(je) == 1:
            add(k, DRUH % ("tvoje cena je „%s“, cena vedle je „%s“" % (c["text"], je.pop())))
    return out, (klic, co, c["text"], hodnoty)


def _kopie(kusy):
    """F-RYCHLY-KOPIE on the 2nd block of each group of letters sharing 1 copy key: each obor has its own buyer."""
    po_klici = {}
    for L, (klic, co, text, hodnoty) in kusy:
        po_klici.setdefault(klic, []).append((L, co, text, hodnoty))
    out = []
    for g in (g for g in po_klici.values() if len(g) > 1):
        pismena = ", ".join(x[0] for x in g[:-1]) + " a " + g[-1][0]
        castky = ", ".join(_f(h[0]) for h in g[0][3])
        out.append(("F-RYCHLY-KOPIE", g[1][1], KOPIE % (pismena, g[0][2], castky, g[0][3][0][1])))
    return out


def _plati(lines, hi):
    """„Jak ti zaplatí“ of the card under heading line `hi`, top row or ◦ sub-row."""
    for x in lines[hi + 1:]:
        m = re.match(r"[ \t]*-[ \t]+(?:◦[ \t]*)?\*\*(?:Jak ti zaplatí|Ako ti zaplatí|Ako ti zaplatia):\*\*[ \t]*(.*)$", x)
        if m or x.startswith("#"):
            return m.group(1) if m else ""
    return ""


def _zpusoby(p):
    found = _cteni(p)
    if not found or found[0]["stara"]:
        return []
    d, karty, out = found[0], found[1], []
    for r, (n, _, hi, rows, _) in zip(d["radky"], karty):
        b = skupiny.body(rows["Body"][1]) if "Body" in rows else None
        c = r["cena"] or {}  # the way's price from the one door (cena_zpusobu.py)
        if not c.get("text"):
            continue
        (cena, mena, za), cil, v = (Fraction(str(c["od"])), c["mena"], c["za"]), d["cil"], b["vydelek"][0] if b else 0
        zle = meze_karty(cena, cil["castka"], 0 if za.endswith("zhlédnutí") else v) if cil and mena == cil["mena"] else ()
        at = next((r_[0] for lab, r_ in rows.items() if isinstance(lab, str) and lab.startswith((CENA_KUPCE,) + CENY)), hi)
        if "vydelek" in zle:
            out.append(("F-ZPUSOB-BODY", rows["Body"][0], "U čísla %d dej výdělek 1 nebo 2, nebo vyber dražší způsob: "
                        "výdělek 3 a víc potřebuje aspoň čtvrtinu cíle, ale %s %s × %d = %s %s měsíčně." % (
                            n, _f(cena), mena, MESICNE_KLIENTU, _f(cena * MESICNE_KLIENTU), mena)))
        if "strop" in zle:
            out.append(("F-ZPUSOB-PRIKLAD", at, "Číslo %d: %s %s je cena velké firmy, začátečníkovi ji kupec nezaplatí. "
                        "Do „%s“ dej cenu z `%s` nebo „odhad, protože …“." % (n, _f(cena), mena, CENA_KUPCE,
                                                                        TABULKY.get(d.get("trh"), TABULKY["Česko"]))))
        plati = _plati(p.lines, hi)
        if (MESIC.search(plati) and za != "za měsíc" and not (SMES.search(plati) and za == "za zakázku")) or (
                JEDNOU.search(plati) and not MESIC.search(plati) and za == "za měsíc"):
            out.append(("F-ZPUSOB-PRIKLAD", at, "Číslo %d: " % n + DRUH % ("kupec platí „%s“, cena vedle je „%s“" % (
                plati.rstrip("."), za))))
    return out


def _hodiny(p):
    i, v = p.row(p.part("Můj start"), "Kolik hodin týdně budeš svému byznysu věnovat")
    ok = i is None or rychly_cena.hodiny(v)
    return [] if ok else [("F-RYCHLY-HODINY", i, "Hodiny piš jen jako „6“, „6 hodin týdně“, „2,5“ nebo „2 hodiny denně“, nic "
                           "za tím. Když je člověk neřekl, napiš číslo, se kterým počítáš.")]


def kontrola(p):
    out, kusy = _hodiny(p) + _zpusoby(p), []
    for a, b in _bloky(p):
        bad = _nectene(p, a, b)
        found, klic = (bad, None) if bad else _nabidka(p, a, b)
        out += found
        kusy += [(CENIK.match(nadpis(p.lines[a])[1]).group(1), klic)] if klic else []
    return out + _kopie(kusy)
