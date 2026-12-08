"""1 list for the step and the page (plan 2026-12-02 H4): which findings may stay in a step that was accepted anyway.

blokuje(kod) -> True when the Rychlý page refuses a plan with this finding; chybi(lines, cast_id) -> True when the page
would lose a whole section (report/uplnost.py: 10 ways, 3 obory with places). Such a step is asked for longer (STOP
rounds, not maxKontrol), then code takes the safe value (nouze; a price: zaokrouhli.krok). KROK_R = the writing rules
only the step checks. mez(max_kontrol, kody, lines, cast_id) -> the rounds a step gets with these own findings."""
import re

import mista
import skupiny
from cteni import _Plan
from zpusoby import _cteni

KROK_R = ("F-MISTA", "F-RYCHLY", "F-ZPUSOB")
KOD_BEZ_CENY = "F-RYCHLY-CENA"  # without a readable price there is no table, no numbers and no page block
KOD_KAPACITA = "F-RYCHLY-KAPACITA"  # an offer 1 person cannot deliver in time
STOP = 4  # checks that may fail on such a finding
OBOR = re.compile(r"^#{3,4}[ \t]+(?:\S+[ \t]+)?(?:Obor[ \t]+)?([A-Z])(?=\d|[ \t,]|$)")
CENA = re.compile(r"^- \*\*Cena:\*\*[ \t]*(.*)$")


def blokuje(kod):
    return kod in (KOD_BEZ_CENY, KOD_KAPACITA, "V-POCET") or (kod.startswith("F-") and not kod.startswith(KROK_R))


def chybi(lines, cast_id):
    p = _Plan(lines)
    if cast_id == "K01-P07":
        found = _cteni(p)
        return not found or sum(bool("Body" in c[3] and skupiny.body(c[3]["Body"][1])) for c in found[1]) < 10
    d = mista.mista(p) if cast_id == "rychly-nabidky" else {"obory": [{"mista": [1]}] * 3}
    return not d or sum(bool(o["mista"]) for o in d["obory"]) < 3


def nouze(text):
    """The step text without a „1 platba z“ of 0: the calculator's own default rate counts instead."""
    return re.sub(r"^[-*][ \t]+\*\*1 platba z:\*\*[ \t]*0(?![\d,]).*\n?", "", text, flags=re.M)


def mez(max_kontrol, kody, lines, cast_id):
    """STOP instead of max_kontrol while an own finding blocks the page or a whole section would be lost."""
    raised = max_kontrol < STOP and kody and (any(map(blokuje, kody)) or chybi(lines, cast_id))
    return STOP if raised else max_kontrol
