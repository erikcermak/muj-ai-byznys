"""Rychlý capacity (hormozi-nabidka.md, part 6): kontrola(p) -> [(kod, line index, oprava)].

The first N firms of an obor's „Omezení“, H hours each, fit into 2/3 of the weekly hours × the weeks to the deadline of
its 💬 offer (1/3 is for finding clients). H comes from the „Omezení“ row when it names hours, else for obor A from
„Hodiny na 1 kus“ (setup), because the offer text for the buyer has no hours. The finding sits on the line H came from,
so the step that wrote it reports it. A missing number skips the obor: the other rows check their own shape.
"""
import re
from fractions import Fraction

from cast import PREHLED
from pocet import _cislo, _tvar, f
import rychly_cena
from stop import OBOR

PODIL = Fraction(2, 3)
TYDNU = {"d": Fraction(1, 7), "t": Fraction(1), "m": Fraction(43, 10)}  # rychly.md: 4,3 weeks a month
LIMIT = re.compile(r"^(?:>[ \t]*)?(?:-[ \t]+)?(?:⏳[ \t]*)?\*\*(?:Omezení|Obmedzenie):\*\*[ \t]*(.*)$")
NABIDKA = re.compile(r"\*\*(?:Nabídka|Ponuka)(?: a garance| a garancia)?:\*\*[ \t]*(.*)$")
LHUTA = re.compile(r"\b(?:do|za|během|počas)[ \t]+(\d+)[ \t]+(?:(d)n\w*|(t)ýdn\w*|(t)ýž\w*|(m)ěsíc\w*|(m)esiac\w*)")
FIRMY = re.compile(r"\b(?:první|prvních|prvním|prvé|prví|prvých|prvým)[ \t]+(\d+)\b")
HODIN = re.compile(r"(\d+(?:,\d+)?)[ \t]?(?:hodin[auy]?|hodín|hod\.)(?![ \t]*(?:týdn|týžd|denn|měsíč|mesač))")
STARTU = "Kolik hodin týdně budeš svému byznysu věnovat"
KUS = "Hodiny na 1 kus"
OPRAVA = ("Obor %s: %s × %s = %s práce, ale do %s %s máš na ni jen 2/3 z %s hodin týdně, asi %s "
          "(třetina je na hledání klientů). %s Hodiny nesnižuj, jen aby to vyšlo.")
MENE = "V kroku rychly-nabidky dej v „Omezení“ počet nejvýš %d, nebo zmenši výsledek nabídky."
MENSI = "V kroku rychly-nabidky zmenši výsledek nabídky, aby 1 firma zabrala nejvýš %s."


def _h(x):
    """„1 hodina“, „4 hodiny“, „13 hodin“, „2,5 hodiny“."""
    return "%s %s" % (f(x), _tvar(x, ("hodina", "hodiny", "hodin")) if x == int(x) else "hodiny")


def _lhuta(text):
    """(weeks, number, unit word) of the first „do 14 dnů“ in an offer sentence, or None."""
    m = LHUTA.search(text)
    if not m:
        return None
    jednotka = next(g for g in m.groups()[1:] if g)
    return int(m.group(1)) * TYDNU[jednotka], m.group(1), m.group(0).split()[-1]


def _obory(p, span):
    """{letter: {"lhuta", "firmy", "hodiny", "radek"}} from the offer and limit rows of chunk rychly-nabidky."""
    out, letter = {}, None
    for i in range(*span):
        line = p.lines[i]
        m = OBOR.match(line)
        letter = m.group(1) if m else letter
        o = out.setdefault(letter, {}) if letter else {}
        n, lim = NABIDKA.search(line), LIMIT.match(line)
        if n and "lhuta" not in o:
            o["lhuta"] = _lhuta(n.group(1))
        if lim and "firmy" not in o:
            fm, hm = FIRMY.search(lim.group(1)), HODIN.search(lim.group(1))
            o["firmy"] = int(fm.group(1)) if fm else None
            o["hodiny"], o["radek"] = (_cislo(hm.group(1)), i) if hm else (None, None)
    return out


def _kus(p):
    """(setup hours, line) of the first „Hodiny na 1 kus“ outside prehled, or (None, None)."""
    for i, _, lab, v in p.rows((0, len(p.lines))):
        if lab == KUS and p.at.get(i) != PREHLED:
            m = re.search(r"nastaven\w*[ \t]+(\d+(?:,\d+)?)", v) or re.match(r"(\d+(?:,\d+)?)", v)
            return (_cislo(m.group(1)), i) if m else (None, None)
    return None, None


def kontrola(p):
    span = p.chunk("rychly-nabidky")
    _, v = p.row(p.part("Můj start"), STARTU)
    tydne = rychly_cena.hodiny(v) if v else None
    if not span or not tydne:
        return []
    out = []
    for letter, o in sorted(_obory(p, span).items()):
        hodiny, radek = o.get("hodiny"), o.get("radek")
        if hodiny is None and letter == "A":
            hodiny, radek = _kus(p)
        if not (o.get("lhuta") and o.get("firmy") and hodiny):
            continue
        tydnu, pocet, slovo = o["lhuta"]
        ma = PODIL * tydne * tydnu
        if hodiny * o["firmy"] > ma:
            k = int(ma // hodiny)
            out.append(("F-RYCHLY-KAPACITA", radek, OPRAVA % (
                letter, o["firmy"], _h(hodiny), _h(hodiny * o["firmy"]), pocet, slovo, f(tydne), _h(int(ma)),
                MENE % k if k else MENSI % _h(int(ma)))))
    return out
