"""The one rule for „this amount or sentence is on the page“: najdi.py writes evidence rows by it, dukazy.py checks
plan lines (D3, D4) by it. Nothing here ever returns text that is not the page's.

cisty(text): page text as saved, no Cc/Cf. norm(s) · na_strance(q, text): normalised text, found digit-bounded
(„99000 kč“ is not in „199000 kč“).
ceny(text) -> [Cena(castka, obdobi)]: tvary.castky plus the period written right after it (mesic/rok/jednou/None).
sedi(chci, je) / ceny_sedi(chci_text, je_text): same value with its decimals („$12.00“ = „12 $“, „$24.00“ ≠ „$24.99“)
and currency, periods never in conflict: a bare amount matches any period, „měsíčně“ never „ročně“ or „one-time“.
veta(veta, text) -> the page sentence (1–3 sentences, ≤ MAX_CITACE) that carries `veta` when the exact search
failed, or None: every number of `veta` on it, a period `veta` names written there too, and most of its words
(WITH_NUMBERS / WORDS_ONLY).
podobne(veta, pages) -> [(url, sentence)] nearest misses, amounts first.
"""
import re, unicodedata
from collections import namedtuple

from tvary import castky

QUOTES = dict.fromkeys(map(ord, "„“”‚‘’\"'«»"), None)
MAX_CITACE = 400
VETA_RE = re.compile(r"(?<=[.!?…])\s+|\n")
# Run 1 (K3, 2026-12-01): a wrong pair without numbers reached 0.75 of the model's words (3 shared), so words alone
# need 0.8 and 4 shared; with every number on the page sentence 0.6 does, „web stojí 99 000 Kč bez DPH“ (0.5) stays out.
WITH_NUMBERS, WORDS_ONLY, MIN_SHARED = 0.6, 0.8, 4
STOP = set("the and for with that this from are was were has have had its our your you their will can into than "
           "pro při jak jsou nebo také jen jako který která které což tak der die das und für mit von den dem ist "
           "ein eine einen auf".split())
MESIC = r"months?|mo|monthly|monat\w*|mtl|měsíc\w*|měsíčně|měs"
ROK = r"years?|yr|yearly|annual\w*|jahr\w*|jährlich|rok\w*|ročně"
JEDNOU = r"one[- ]time|once|einmalig\w*|jednoráz\w*"
_SP = r"[ \u00a0\u202f]*"
OBDOBI = re.compile(r"%s\+?%s(?:(?:/|per|a|za|pro|im|je)%s)?(?:(?P<mesic>%s)|(?P<rok>%s)|(?P<jednou>%s))(?!\w)"
                    % (_SP, _SP, _SP, MESIC, ROK, JEDNOU), re.I)
SLOVO_OBDOBI = re.compile(r"(?:%s|%s|%s)$" % (MESIC, ROK, JEDNOU), re.I)
Cena = namedtuple("Cena", "castka obdobi")


def cisty(text):
    """Text without Cc/Cf (\n, \t kept) and with plain quotes, so a page cannot forge a printed line."""
    text = "".join(c for c in text if c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cf"))
    return re.sub("[„“”]", '"', text)


def norm(s):
    s = s.translate(QUOTES).replace(" ", " ").replace(" ", " ").lower()
    s = re.sub(r"(?<=\d)[ .](?=\d{3}(?!\d))", "", s)
    return re.sub(r"(?<=\d) (?=%)", "", " ".join(s.split()))  # „25 %“ (styl.md) = „25%“ (source)


def na_strance(q, text):
    """`q` inside `text` (both normalised) and not glued to a digit: „99000 kč“ is not in „199000 kč“."""
    i = text.find(q) if q else -1
    while i >= 0:
        j = i + len(q)
        if not (q[0].isdigit() and i and text[i - 1].isdigit()) and not (q[-1].isdigit() and text[j:j + 1].isdigit()):
            return True
        i = text.find(q, i + 1)
    return False


def ceny(text):
    out, at = [], 0
    for c in castky(text):
        at = text.find(c.raw, at) + len(c.raw)
        m = OBDOBI.match(text, at)
        out.append(Cena(c, m.lastgroup if m else None))
    return out


def sedi(chci, je):
    a, b = chci.castka, je.castka
    return (a.presne, a.mena) == (b.presne, b.mena) and (chci.obdobi == je.obdobi or None in (chci.obdobi, je.obdobi))


def ceny_sedi(chci, je):
    """Every amount of the text `chci` is in the text `je` by `sedi`."""
    have = ceny(je)
    return all(any(sedi(c, h) for h in have) for c in ceny(chci))


def _bez_castek(veta):
    for c in ceny(veta):
        veta = veta.replace(c.castka.raw, " ", 1)
    return norm(veta)


def _cisla(veta):
    return re.findall(r"\d+(?:[.,]\d+)*%?", _bez_castek(veta))


def _slova(text):
    return {w for w in re.findall(r"[^\W\d_]+", norm(text))
            if len(w) >= 3 and w not in STOP and not SLOVO_OBDOBI.match(w)}


def _cislo_v(n, text):
    return re.search(r"(?<!\d)(?<!\d[.,])%s(?![.,]?\d)" % re.escape(n), text) is not None


def _skore(chci, nums, words, unit):
    """(amounts and numbers found, amounts with the same stated period, shared words) of 1 page unit."""
    have, page = ceny(unit), norm(unit)
    hits = sum(1 for c in chci if any(sedi(c, h) for h in have)) + sum(1 for n in nums if _cislo_v(n, page))
    same = sum(1 for c in chci if c.obdobi and any(sedi(c, h) and h.obdobi for h in have))
    return hits, same, len(words & _slova(unit))


def _vety(text):
    return [" ".join(s.split()) for s in VETA_RE.split(text) if s.strip()]


def veta(veta, text):
    """The best page unit carrying `veta` by the rule above, or None; shorter wins a tie."""
    chci, nums, words = ceny(veta), _cisla(veta), _slova(_bez_castek(veta))
    if not (chci or nums or words):
        return None
    need, stated = WITH_NUMBERS if chci or nums else WORDS_ONLY, sum(1 for c in chci if c.obdobi)
    sents, best = _vety(text), None
    for w in (1, 2, 3):
        for i in range(len(sents) - w + 1):
            unit = " ".join(sents[i:i + w])
            if len(unit) > MAX_CITACE:
                continue
            hits, same, shared = _skore(chci, nums, words, unit)
            if hits < len(chci) + len(nums) or same < stated:  # a row is stored: „/month“ must stand on the page
                continue
            if words and (shared < need * len(words) or (not (chci or nums) and shared < MIN_SHARED)):
                continue
            key = (same, shared, -len(unit))
            if best is None or key > best[0]:
                best = (key, unit)
    return best[1] if best else None


def podobne(veta, pages, limit=2):
    """Up to `limit` (url, sentence) of `pages` [(url, text)]: same amounts (cents aside) first, then shared words and
    numbers. A sentence needs 1 such amount or 2 shared words: a stray shared number alone is noise."""
    chci, nums, words = ceny(veta), _cisla(veta), _slova(_bez_castek(veta))
    keys = {c.castka.klic for c in chci}
    scored = []
    for url, text in pages:
        for s in _vety(text):
            if len(s) > MAX_CITACE:
                continue
            hits, shared = len(keys & {c.klic for c in castky(s)}), len(words & _slova(s))
            if hits or shared >= 2:
                more = sum(1 for n in nums if _cislo_v(n, norm(s)))
                scored.append((-hits, -shared - more, len(scored), url, s))
    return [(u, s) for *_, u, s in sorted(scored)[:limit]]
