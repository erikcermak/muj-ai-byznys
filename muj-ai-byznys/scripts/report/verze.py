"""Which version of „Moje nabídky“ the page shows: one home for the renderer (nabidky.py) and the checker (pokryti.py).

verze(plan) -> every „Moje nabídky“ part outside prehled in chain order (kontrola's generated lekce-kontrola.json),
never file order; per offer letter the latest version wins (K01-P24 re-saves 1 letter after K01-P20).
"""
import re
import sys
from pathlib import Path

from .markdown import Part
from .zaklad import Chyba

OFFERS = "Moje nabídky"
PREHLED = "prehled"
# K01-P20 `Obor A, obor: „název“` (SK `Odvetvie A`) and K01-P24 `A, obor: název` (lekce-K01-P24.md:74).
OFFER_HEAD = re.compile(r"^(?:(?:Obor|Odvetvie) ([A-Z])\b,?|([A-Z]),)\s*(.*?)\s*$")


def kontrola():
    """Puts kontrola/ on sys.path: its modules (cast, nacti, adresy, plan_kontrola) import each other by bare name."""
    k = str(Path(__file__).resolve().parent.parent / "kontrola")
    if k not in sys.path:
        sys.path.insert(0, k)


def _chain():
    """Chunk ids in chain order: kontrola's generated lekce-kontrola.json is the one source."""
    kontrola()
    import cast  # noqa: E402
    from nacti import ChybiData  # noqa: E402
    try:
        return cast.retez()
    except ChybiData as e:
        raise Chyba("Pořadí částí nejde načíst: %s" % e)


def letter(title):
    """The offer letter of a „Moje nabídky“ sub-heading, else None."""
    m = OFFER_HEAD.match(title)
    return (m.group(1) or m.group(2)) if m else None


def verze(plan):
    """Every „Moje nabídky“ part outside prehled, in chain order; a plan without chunk markers in file order."""
    if not plan.order:
        return plan.parts("", OFFERS)
    found = [p for c in _chain() if c != PREHLED for p in plan.parts(c, OFFERS)]
    return list(dict.fromkeys(found))  # a Rychlý chunk answers for 3 chain ids (markdown.ALIAS): 1 version, not 3


def pismena(parts):
    """{letter: its sub-parts, oldest first} over „Moje nabídky“ versions in chain order: the last one is shown."""
    out = {}
    for p in parts:
        for sp in p.parts():
            if letter(sp.title):
                out.setdefault(letter(sp.title), []).append(sp)
    return out


def garance():
    """kontrola's accepted 🧯 forms (vazby.NAMED, 1 home): Garance / SK Garancia „…“, or „Netýká se, platí <kdo>“."""
    kontrola()
    from vazby import NAMED  # noqa: E402
    return NAMED


def netyka(sentence):
    """True for „Netýká se, platí <kdo>“: someone else pays, no guarantee of ours, so the grid shows that sentence alone."""
    return sentence.lstrip("„").startswith(("Netýká se", "Netýka sa"))


def revised(plan):
    """„Moje nabídky“ as the page shows it: own blocks of its first version, per offer letter the sub-part of its latest
    version (verze.py); None when the plan has no such part."""
    found = verze(plan)
    if not found:
        return None
    subs = pismena(found)
    merged = Part(found[0].level, found[0].raw, found[0].line, "+".join(dict.fromkeys(p.chunk for p in found)))
    merged.blocks = [b for b in found[0].blocks if not isinstance(b, Part) or letter(b.title) is None] + [subs[x][-1] for x in sorted(subs)]
    return merged
