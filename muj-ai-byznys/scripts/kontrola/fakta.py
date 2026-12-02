"""Cross-part facts (plan 2026-11-30 W1 S2): the one door for checks that compare saved parts of 1 plan.

API: nalezy(lines, chunks, cast, nalez, poradi=()) -> [nalez(kod, uroven, radek, ukazka, oprava)], whole-file line
numbers. `chunks` = the data chain (`nacti()["chunks"]`). cast=None: every finding; else only the findings it owns.
Owner = the involved chunk latest in the file, so a pair is reported when its later part is checked. `poradi` = chunk
ids in first-save order (cast.py stav): a finding whose owner was saved before a chain predecessor it reads (an
old-order resume) is also reported under prehled, the last check. Unmarked text gives nothing, and a rule runs only
when every part it reads is in the plan. Parts are found by heading label, never by line number. Behind this door:
cteni.py reads the plan, vazby.py and pohled.py hold the rules; the part, row and tile labels there are a code table
until the manifest has source-row keys (ARCH-5); rozhrani.md §2 freezes them. Callers import only `nalezy`.
"""
from cast import PREHLED
from cteni import _Plan
from pohled import _prehled
from pravidla import ukazka
import vyroba
import zpusoby
from vazby import _cena, _cil, _garance, _krok, _nastroj, _osloveni, _skore, _zivnost


def _zpusoby(p, out):
    """K01-P07 cards (zpusoby.py) and the AI production line with its costs and savings (vyroba.py)."""
    out += [(kod, i, oprava, ()) for kod, i, oprava in zpusoby.kontrola(p)] + vyroba.kontrola(p)


LEVEL = {"F-KROK": "varování", "F-ZIVNOST": "varování", "F-OSLOVENI": "varování"}


def _pozde(chain, poradi):
    """involved, owner -> True when the owner was first saved before a chain predecessor it reads."""
    saved = {c: k for k, c in enumerate(poradi)}

    def late(involved, owner):
        return owner in saved and owner in chain and any(
            c in saved and c in chain and chain.index(c) < chain.index(owner) and saved[c] > saved[owner]
            for c in involved)
    return late


def nalezy(lines, chunks, cast, nalez, poradi=()):
    p = _Plan(lines)
    if not p.chunks:
        return []
    raw = []
    for rule in (_cil, _cena, _krok, _nastroj, _zivnost, _garance, _osloveni, _skore, _zpusoby):
        rule(p, raw)
    if PREHLED in p.pos:
        _prehled(p, chunks, raw)
    late = _pozde([c["id"] for c in chunks], poradi)
    out = []
    for kod, i, oprava, also in raw:
        involved = (p.at.get(i),) + tuple(also)
        owner = p.owner(involved)
        if cast is None or owner == cast or (cast == PREHLED and owner != PREHLED and late(involved, owner)):
            out.append(nalez(kod, LEVEL.get(kod, "chyba"), i + 1, ukazka(p.raw[i] or p.lines[i]), oprava))
    chain = [c["id"] for c in chunks if not c.get("when") and c["id"] != PREHLED]
    if cast is None and chain and chain[-1] in p.pos and PREHLED not in p.pos:
        out.append(nalez("F-PREHLED", "chyba", len(lines), ukazka(lines[-1]), "Chybí poslední část „prehled“ "
                         "(📋 Můj plán na 1 pohled): napiš ji do muj-ai-byznys-krok.md a spusť "
                         "cast.py krok \"<plán>\" prehled."))
    return out
