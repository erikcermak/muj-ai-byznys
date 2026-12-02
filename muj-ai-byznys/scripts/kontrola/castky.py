"""The R12 price rule, ported from kurzy-core/screen/screencheck.mjs (`webSourced`, `odhadOffers`); amounts come
from tvary.castky, the one parser. The shared r12-cases.json must give the same verdict here and in screencheck --selftest.
"""
import re

from adresy import URL_RE, klic, ma_odkaz, vsechny_odkazy
from tvary import bez_prepoctu, castky

YEAR_RE = re.compile(r"(?<!\d)20\d\d(?!\d)")
ODHAD_UNDER = 4


def klice(t):
    return {c.klic for c in castky(t)}


def z_webu(line):
    """R12 line: a link plus a year (or „bez data“); the year is read with amounts and links removed."""
    if not ma_odkaz(line):
        return False
    rest = line
    for c in castky(line):
        rest = rest.replace(c.raw, " ", 1)
    rest = URL_RE.sub(" ", rest)
    return bool(YEAR_RE.search(rest) or re.search("bez data", rest, re.I))


def _odsazeni(line):
    return len(line) - len(line.lstrip())


def odhad_kryty(lines, i):
    """An „odhad“ line is backed when the lines right under it (to a blank line, a heading or a less indented
    line, at most 4) link at least 2 different pages."""
    line = lines[i]
    if not re.search("odhad", line, re.I):
        return False
    under = []
    for nxt in lines[i + 1:]:
        if not nxt.strip() or re.match(r"\s*#", nxt) or _odsazeni(nxt) < _odsazeni(line):
            break
        under.append(nxt)
    pages = {klic(u) for l in under[:ODHAD_UNDER] for u in vsechny_odkazy(l)}
    return len(pages) >= 2


def r12(lines):
    """[(line_no, raw)] of every amount that is not R12-grounded."""
    bad = []
    for i, line in enumerate(lines):
        found = castky(bez_prepoctu(line))
        if found and not (z_webu(line) or odhad_kryty(lines, i)):
            bad.extend((i + 1, c.raw) for c in found)
    return bad
