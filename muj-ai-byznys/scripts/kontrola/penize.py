"""The money calculator of „Čísla mého byznysu“ (plan 2026-12-02 §7 I2–I6): reads the „Z čeho počítám“ block, counts
the months from it and checks the written month rows against the count. The door: the default rates (pocet.py)
and the AI production line (vyroba.py) are reached through it.

API: penize(p, dnes=None) -> dict | None (p = cteni._Plan; None = no block or a block that cannot be counted) ·
kontrola(p, dnes=None) -> [(kod, line index, oprava)] · radky(d) -> the month rows in the plan's format ·
f(x) -> a number as the plan writes it. d["stala"] = {castka, n} | None: the 1 steady monthly amount every page shows
(the goal month's, else the best shown month's, else the first paying month's).
"""
import datetime as dt
import math
import re
from fractions import Fraction

from cteni import CISLA, DATE, MONEY, NUM, _date, _first_step
from mesice import _kdy_check, _mesice, _proc, _tie, _vety
from vyroba import vyroba
# BLOK, SAZBY, JEDNOTKA, tabulka … are re-exported: callers import the calculator only from here.
from pocet import (BLOK, HORIZONT, JEDNOTKA, KDY, MESICE, MESICE_2, MESICE_SK, MESICNE, RADKU, SAZBY,  # noqa: F401
                   TVARY, V_MESICI, VYSLEDEK, _castka, _cislo, _f, _json, _pocet, _tvar, _vstupy, f, tabulka)


def _start(p, dnes):
    """(year, month) of Měsíc 1: the Stav „Upraveno“ date, else the first-step date, else `dnes`."""
    stav = [x for x in p.lines if x.startswith("**Stav:**")] + [x for x in p.lines if "Upraveno" in x]
    found = [m.group(1) for m in (re.search(r"Upraveno (%s)" % DATE.pattern, x) for x in stav) if m]
    for text in found + [_first_step(p)[1] or ""]:
        try:
            d = _date(text)
        except ValueError:  # „31. 11.“: the next source decides
            d = None
        if d:
            return d.year, d.month
    d = dnes or dt.date.today()
    return d.year, d.month


def blok(p):
    """(span, block row index, {label: (line index, value)}) or None when the Čísla part has no input block."""
    span = p.part(CISLA)
    if not span:
        return None
    i, _ = p.row(span, BLOK)
    if i is None:
        return None
    rows = {lab: (j, v) for j, lab, v in p.sub_rows(span, BLOK)}
    return span, i, rows



def _kdy(m):
    return {"n": m["n"], "mesic": m["mesic"], "rok": m["rok"]} if m else None


def _spocitej(p, dnes):
    """(dict or None, [(line index, oprava)]): the count and the input findings."""
    b = blok(p)
    if b is None:
        return None, []
    span, at, rows = b
    v, err = _vstupy(p, rows, at)
    gi, gv = p.row(span, "Cíl měsíčně")
    cil, mena = _castka(gv or "")
    if cil and v.get("mena_ceny") and v["mena_ceny"] != mena:
        err.append((rows["Cena po poplatcích"][0], "Cíl je v %s a cena v %s: obojí piš ve stejné měně." %
                    (mena, v["mena_ceny"])))
    if err:
        return None, err
    months = _pocet(v, _start(p, dnes))
    goal = next((m for m in months if cil and m["opakovane"] >= cil), None)
    first = next((m for m in months if m["prijem"] > 0), None)
    income = cost = Fraction(0)
    back = None
    for m in months:
        income, cost = income + m["prijem"], cost + m["vydaje"]
        back = back or (m if income > 0 and income >= cost else None)
    shown = months[:min(RADKU, goal["n"]) if goal else RADKU]
    best90 = max(m["opakovane"] for m in months[:3])
    top = max(m["opakovane"] for m in shown)
    steady = goal or next((m for m in shown if top and m["opakovane"] == top), None) or \
        next((m for m in months if m["opakovane"] > 0), None)
    vstupy = {k: _json(x) for k, x in v.items() if isinstance(x, Fraction)}
    vstupy.update({k: v[k] for k in ("zustane", "odchazi") if v[k] is None})
    d = {"mena": mena or v["mena_ceny"], "cil": _json(cil) if cil else None, "cil_text": None if cil else gv,
         "druh": {"plati": v["plati"], "za_co": v["za_co"], "kudy": v["kudy"]}, "vstupy": vstupy,
         "mesice": [{k: (_json(x) if isinstance(x, Fraction) else x) for k, x in m.items()
                     if k not in ("opakovane", "ocekavano")} for m in shown],
         "prvni_penize": _kdy(first), "mesic_cile": _kdy(goal),
         "cil_90": _json(best90) if cil and not goal and best90 > 0 else None, "navrat": _kdy(back),
         "stala": {"castka": _json(steady["opakovane"]), "n": steady["n"]} if steady else None,
         "hodiny_tydne": _json(v["hodiny"]), "hodiny_mesicne": _json(v["hodiny"] * 4),
         "dny30": {"lide": months[0]["lide"], "plateb": math.floor(months[0]["ocekavano"])},
         "kus": TVARY[v["za_co"]][0], "kus_tvary": TVARY[v["za_co"]], "vyroba": vyroba(p)}
    return d, []


def penize(p, dnes=None):
    """The I3 dict of 1 plan (cteni._Plan), or None for a plan without a countable „Z čeho počítám“ block."""
    return _spocitej(p, dnes)[0]


def _radek(d, m):
    v, mena, mesicne = d["vstupy"], d["mena"], d["druh"]["za_co"] in MESICNE
    co = "%d %s" % (m["aktivni"], _tvar(m["aktivni"], d["kus_tvary"]))
    setup = v.get("Nastavení") if mesicne else 0
    pay = m["aktivni"] - m["novi"] if setup else m["aktivni"]  # a setup month pays the setup, the fee from the next
    parts = (["%d × %s %s" % (pay, _f(v["cena"]), mena)] if pay else []) + (
        ["%d × %s %s" % (m["novi"], _f(setup), mena)] if setup and m["novi"] else [])
    calc = " + ".join(parts) or "0 × %s %s" % (_f(v["cena"]), mena)
    j = JEDNOTKA[d["druh"]["kudy"]]
    why = "odhad: %s%s %s, 1 platba na %s %s" % ("oslovím " if j == "lidí" else "", _f(m["lide"]), j,
                                                 _f(v["1 platba z"]), j)
    return "  - **Měsíc %d, %s %d:** %s ➜ %s ➜ %s %s (%s)" % (m["n"], MESICE[m["mesic"] - 1], m["rok"], co, calc,
                                                           _f(m["prijem"]), mena, why)


def _kdy_text(d):
    g, mena = d["mesic_cile"], d["mena"]
    if g:
        return "Cíl %s %s vyjde v měsíci %d, %s %d (odhad); blíž ho přinese víc hodin týdně nebo dražší způsob." % (
            _f(d["cil"]), mena, g["n"], MESICE[g["mesic"] - 1], g["rok"])
    ninety = "cíl na 90 dní je %s %s měsíčně" % (_f(d["cil_90"]), mena) if d["cil_90"] else \
        "do 90 dní s nimi nepřijde žádná platba"
    return ("Cíl %s %s s těmito čísly do %d měsíců nevyjde, %s; velký cíl zůstává jako směr a blíž ho přinese víc "
            "hodin týdně, dražší způsob nebo další cesta." % (_f(d["cil"]), mena, HORIZONT, ninety))


def hodiny(d):
    """The „Hodiny týdně“ value the page reads: „N, měsíčně 4N“."""
    return "%s, měsíčně %s" % (_f(d["hodiny_tydne"]), _f(d["hodiny_mesicne"]))


def radky(d):
    """The computed month rows (and the „Kdy cíl vyjde“ row when the goal is past month 12 or out of reach)."""
    out = [_radek(d, m) for m in d["mesice"]]
    if d["cil"] and (not d["mesic_cile"] or d["mesic_cile"]["n"] > RADKU):
        out.append("  - **%s:** %s" % (KDY, _kdy_text(d)))
    return out


def kontrola(p, dnes=None):
    """F-CIL findings of the money count, each with the exact expected value; [] for a plan without the block."""
    b = blok(p)
    if b is None:
        return []
    span, at, rows = b
    d, err = _spocitej(p, dnes)
    out = [("F-CIL", i, o) for i, o in err]
    for i in range(*span):
        if "Doplníš" in p.lines[i]:
            out.append(("F-CIL", i, "V části „%s“ „Doplníš:“ nepiš: počítej z bloku „%s“, odhad označ „odhad“."
                        % (CISLA, BLOK)))
    if d is None:
        return out
    j, hod = rows["Hodiny týdně"]
    m = re.search(r"měsíčně (%s)" % NUM, hod)
    if not m or _cislo(m.group(1)) != d["hodiny_mesicne"]:
        out.append(("F-CIL", j, "Piš „Hodiny týdně: %s“ (týdně × 4)." % hodiny(d)))
    written, want = _mesice(p, span), radky(d)
    anchor = p.row(span, "Klienti do cíle")[0] or at
    for m, row in zip(d["mesice"], want):
        if m["n"] not in written:
            out.append(("F-CIL", anchor, "Chybí řádek měsíce %d, napiš: „%s“." % (m["n"], row.strip()[2:])))
            continue
        i, word, year, v = written[m["n"]]
        if not word or word not in (MESICE[m["mesic"] - 1], MESICE_SK[m["mesic"] - 1]) or int(year) != m["rok"]:
            out.append(("F-CIL", i, "Měsíc %d je %s %d (měsíc 1 = měsíc uložení plánu): „Měsíc %d, %s %d“." %
                        (m["n"], MESICE[m["mesic"] - 1], m["rok"], m["n"], MESICE[m["mesic"] - 1], m["rok"])))
        amounts = [x.group(1) for x in VYSLEDEK.finditer(v)] or [x.group(0) for x in MONEY.finditer(v)]
        got = _castka(amounts[-1])[0] if amounts else None
        if got is None or abs(got - Fraction(m["prijem"])) > Fraction(1, 2):
            out.append(("F-CIL", i, "Měsíc %d má být %s %s: %s. Řádek: „%s“." % (
                m["n"], _f(m["prijem"]), d["mena"], _proc(d, m), row.strip()[2:])))
        lead = re.match(r"\s*(%s)" % NUM, v)
        if not lead or _cislo(lead.group(1)) != m["aktivni"]:
            out.append(("F-CIL", i, "Měsíc %d začni počtem: „%d %s ➜ …“." % (
                m["n"], m["aktivni"], _tvar(m["aktivni"], d["kus_tvary"]))))
        if d["druh"]["kudy"] != "můj obsah" and re.search(r"zobrazen", v, re.I):
            out.append(("F-CIL", i, "Zobrazení bez obsahu nepočítej: cesta je „%s“, tak měsíc %d má jen oslovené "
                        "lidi. Obsah přidej cestou „můj obsah“ s řádky „Kusy obsahu týdně“ a „Zobrazení na 1 kus“."
                        % (d["druh"]["kudy"], m["n"])))
    for n, (i, _, _, _) in sorted(written.items()):
        if n > len(d["mesice"]):
            out.append(("F-CIL", i, "Řádek měsíce %d smaž: %s" % (n, "cíl vyjde už v měsíci %d." % d["mesic_cile"]["n"]
                        if d["mesic_cile"] and d["mesic_cile"]["n"] <= RADKU else
                        "měsíce po 12. nepiš, napiš řádek „%s“." % KDY)))
    _kdy_check(p, span, d, want, anchor, out)
    _tie(p, d, out)
    _vety(p, span, d, out)
    return out

