"""The payer slot of a card row („Kolik firmu problém stojí“): 1 to 4 words, who pays, and the near-miss label a V1
points at."""
import re

from radky import bez_vs

_SLOVO = r"[^\W\d_]+(?:-[^\W\d_]+)*"
# „majitele stavební firmy“, „e-shopu“; no capture group, vazby.py wraps it in its own.
PLATCE = r"%s(?: %s){0,3}" % (_SLOVO, _SLOVO)
_SKORO = {"Kolik firmu problém stojí": re.compile(
    r"^\s*(?:>\s*)?(?:[•◦▪*-]\s+|\d+\.\s+)?(?:\*\*)?\s*(Kolik \S.*? problém stojí)\s*(?:\*\*)?\s*:")}
_OK = re.compile(r"Kolik %s problém stojí" % PLATCE)
# The K01-P15 row „Co to firmu stojí“ (karty.VOLNE): a slot without a „firm…“ word = people pay (lekce-K01-P15.md).
_PAYER = re.compile(r"(?:Co to (%s) stojí|Kolik (%s) problém stojí)$" % (PLATCE, PLATCE))
_FIRMA = re.compile(r"(?<![^\W_])firm", re.IGNORECASE)
_PREPIS = ("Přepiš štítek „%s“: mezi „Kolik“ a „problém stojí“ napiš 1 až 4 slovy, kdo platí, třeba "
           "„Kolik firmu problém stojí“ nebo „Kolik rodiče problém stojí“.")


def skoro(plan, i, prefix):
    """(line index, „přepiš štítek“ message) for a written label of row `prefix` with a wrong slot in the card at line
    i, else None (the row is truly missing)."""
    rx = _SKORO.get(prefix)
    hits = ((n, rx.match(bez_vs(plan.lines[n]))) for n in range(i + 1, plan.konec(i))) if rx else ()
    return next(((n, _PREPIS % m.group(1)) for n, m in hits if m and not _OK.fullmatch(m.group(1))), None)


def slot(label):
    """The payer words of a „Co to X stojí“ / „Kolik X problém stojí“ row label, else None."""
    m = _PAYER.match(label)
    return m and (m.group(1) or m.group(2))


def lide(word):
    """True when people pay: „majitele stavební firmy“ is still a firm."""
    return not _FIRMA.search(word)
