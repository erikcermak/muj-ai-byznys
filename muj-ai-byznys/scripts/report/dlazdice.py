"""The money pieces of the page (kontrola/penize.py, plan 2026-12-02 §7 I3, finish plan W2b): the calculator seam, the
4 tiles Kolik · Kdy · Hodiny · Náklady and the 1 money sentence, all from 1 calculator dict. prehled._Page binds them;
pokryti.trace lets through exactly the numbers `spocitane` lists, so a computed amount never needs to be in plan.md.

Kolik is the calculator's steady monthly amount `stala` (fix round 2026-12-02 CR-2/CR-15): never a month with a
one-off setup fee in it, never 1 sale of a 1× way, never „0“ while the chart shows money later.
"""
import math
import re
from fractions import Fraction

from .obsah import NO_PRICE
from .verze import kontrola

kontrola()
from cteni import MENA, MONEY, NUM  # noqa: E402
from penize import HORIZONT, MESICNE, V_MESICI, f  # noqa: E402,F401  V_MESICI: over.py reads it here
import penize as _p  # noqa: E402

# Month names as the plan's month rows write them, and after „od“; January first.
MESICE = tuple(zip(_p.MESICE, _p.MESICE_2))
TILES = ("Kolik", "Kdy", "Hodiny", "Náklady")
# „ve“ before the spoken ordinals starting with 2 consonants: druhém, třetím, čtvrtém, dvanáctém … čtrnáctém, dvacátém …
VE = {2, 3, 4, 12, 13, 14} | set(range(20, 50))
PAD4 = {"klient": "klienta", "klienti": "klienty", "člen": "člena", "členové": "členy", "zakázka": "zakázku"}
# ARCH-8: an older plan's written „K cíli“ tile keeps only its count; this line tells how to get the computed tiles.
STARA_RADA = "Napiš ve skillu „oprav: přepočítej Čísla mého byznysu“ a Claude ti spočítá, kolik a kdy vyděláš."


def _penize(text):
    """The money calculator's dict of 1 plan (kontrola/penize.py, plan §7 I3); None for a plan without its input block."""
    kontrola()
    import penize  # noqa: E402
    from cteni import _Plan  # noqa: E402
    return penize.penize(_Plan(text.splitlines()))


def _blok(text):
    """{label: value} of the plan's „Z čeho počítám“ block, countable or not; None without the block."""
    kontrola()
    import penize  # noqa: E402
    from cteni import _Plan  # noqa: E402
    b = penize.blok(_Plan(text.splitlines()))
    return None if b is None else {lab: v for lab, (_, v) in b[2].items()}


def v_mesici(n, big=False):
    """„ve 4. měsíci“, „v 5. měsíci“: the preposition follows the spoken ordinal; big = sentence start."""
    s = "%s %d. měsíci" % ("ve" if n in VE else "v", n)
    return s[0].upper() + s[1:] if big else s


def mesicne(d):
    """(amount, month n) of the steady monthly income: the calculator's `stala`; (0, HORIZONT) when no money comes."""
    s = d["stala"]
    return (s["castka"], s["n"]) if s else (0, HORIZONT)


def do_cile(d):
    """„14 klientů“, „3 klienty“, „39 prodejů měsíčně“ (4th case: „na cíl …“): the payments the goal needs at the offer's
    price; "" without both."""
    cena = d["vstupy"].get("cena")
    if not d["cil"] or not cena:
        return ""
    n = math.ceil(Fraction(str(d["cil"])) / Fraction(str(cena)))
    tvar = d["kus_tvary"][0 if n == 1 else 1 if n < 5 else 2]
    return "%s %s%s" % (f(n), PAD4.get(tvar, tvar),
                        "" if d["druh"]["za_co"] in MESICNE else " měsíčně")


def veta_cile(d):
    """The short page's 1 goal sentence: met, or honestly not yet with the count it needs; "" without a goal."""
    if not d["cil"]:
        return ""
    cil, kolik = "%s %s měsíčně" % (f(d["cil"]), d["mena"]), do_cile(d)
    if d["mesic_cile"]:
        return "Tím splníš svůj cíl %s." % cil
    return "Cíl %s zatím nevyjde%s." % (cil, ", potřebuješ na něj " + kolik if kolik else "")


def stara(value):
    """An older plan's „K cíli“ tile without its amounts: „12 000 Kč · 3 klienti“ -> „3 klienti“."""
    parts = [re.sub(r"\s*×\s*(?:%s) ?(?:%s)(?!\w)" % (NUM, MENA), "", x).strip() for x in value.split("·")]
    return " · ".join(x for x in parts if x and not MONEY.match(x))


def money(text, d):
    """{tiles, veta, warnings}: the 4 tiles, the money sentence of the Čísla card and every written number of the plan
    that contradicts the count (1 warning each, never hidden)."""
    kolik, n = mesicne(d)
    mena, first, cil = d["mena"], d["prvni_penize"], d["cil"]
    goal = "cíl %s %s" % (_cislo(cil), mena) if cil else ""
    prumer = "" if d["druh"]["za_co"] in MESICNE else " v průměru"  # a 1× way: the 3-month average
    if kolik:
        sub = "měsíčně%s, " % prumer + goal + ("" if d["mesic_cile"] else " zatím nevyjde") if goal else \
            "měsíčně" + prumer
        kdy = ("Kdy", v_mesici(n), "první peníze " + v_mesici(first["n"]) if first and first["n"] < n else "")
        veta = "%s budeš mít%s asi %s %s měsíčně." % (v_mesici(n, True), prumer, _cislo(kolik), mena)
    else:
        sub, kdy, veta = goal, ("Kdy", "zatím ne", "do %d. měsíce nepřijde žádná platba" % n), None
    rows = _blok(text) or {}
    v = d["vstupy"]
    claude = "Claude" in rows.get("Výdaje měsíčně", "")
    extra = (["včetně Claude Pro"] if claude else []) + (
        ["a %s %s na start" % (_cislo(v["Výdaje na start"]), mena)] if v.get("Výdaje na start") else [])
    tiles = [("Kolik", "%s %s" % (_cislo(kolik), mena) if kolik else "Zatím nic", sub), kdy,
             ("Hodiny", "%s h týdně" % _cislo(d["hodiny_tydne"]), "%s h měsíčně" % _cislo(d["hodiny_mesicne"])),
             ("Náklady", "%s %s měsíčně" % (_cislo(v.get("Výdaje měsíčně") or 0), mena), " ".join(extra))]
    warn = [] if claude else ["náklady: řádek „Výdaje měsíčně“ nepočítá s Claude Pro, a ten platíš každý měsíc"]
    return {"tiles": tiles, "veta": veta, "warnings": warn + _rozpory(text, d)}


def spocitane(text):
    """The text of every number the page prints from the calculator (tiles, money sentence, the chart: graf.py);
    "" without the block."""
    from . import graf
    d = _penize(text)
    if d is None:
        return ""
    m, g = money(text, d), graf.graf(d)
    return " ".join([x for t in m["tiles"] for x in t] + [m["veta"] or "", veta_cile(d), do_cile(d)] + ([g.html, g.veta] if g else []))


def _rozpory(text, d):
    """Written numbers that contradict the count: the calculator's own findings (month rows, „Cíl vyjde v …“, the
    30-day „Cíl“, „Kdy nejsem v minusu“), 1 warning each."""
    from cteni import _Plan  # noqa: E402
    return list(dict.fromkeys("čísla: %s" % o for _, _, o in _p.kontrola(_Plan(text.splitlines()))))


def _cislo(x):
    """10000 -> „10 000“, 9.99 -> „9,99“: the plan's way of writing numbers (penize.f, the 1 formatter)."""
    return f(x)


def _paid(cell):
    """A price cell as shown in the hero, "" when it holds no price (NO_PRICE or a zero amount)."""
    c = (cell or "").strip()
    return "" if c in NO_PRICE or c.startswith("0 ") else c
