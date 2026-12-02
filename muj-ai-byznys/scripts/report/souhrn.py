"""Card summary lines without formulas (finish plan W2b #4): a folded card's key line, or an open card's title, reads as
a sentence; „7 000 + 1 500 + 3 500 = 12 000“ or „2 000 ÷ 100 = 20“ stay inside the opened card. bez_vzorce(s) keeps
the words and the final result (CR-9) and drops the working that leads to it; a link (html.URL) is never touched (SEC-3).
"""
import re

from .html import URL

_N = r"\d[\d  ]*(?:,\d+)?"
_UNIT = r"(?:\s?(?:Kč|€|\$|£|EUR|USD|h|%))?"
_TERM = r"%s%s" % (_N, _UNIT)
_OP = r"\s*[×÷+−*/]\s*"
# A chain of terms joined by operators, then „=“ and the result: the chain goes, the result stays.
CHAIN_EQ = re.compile(r"(?:%s%s)+%s\s*=\s*" % (_TERM, _OP, _TERM))
# A chain with no result (the result follows after ➜).
CHAIN = re.compile(r"(?:%s%s)+%s" % (_TERM, _OP, _TERM))
_MASK = "\ue000"  # stands for 1 link while the formulas go: no digit, operator or space
FORMULA = re.compile(r"[÷×=➜]|\d%s\s*[+−]\s*\d" % _UNIT)


def bez_vzorce(s):
    """`s` with its formulas cut down to their results; a line without a formula comes back as it is."""
    links = [m.group(0) for m in URL.finditer(s or "")]
    t = URL.sub(lambda m: _MASK, s or "")  # a URL's „/“, „+“ and digits are no formula
    if _MASK in (s or "") or not FORMULA.search(t):
        return s
    parts = [CHAIN_EQ.sub("", p).strip() for p in t.split("➜")]
    parts = [p for p in (CHAIN.sub("", p).strip(" ,") for p in parts) if p]
    keep = [p for p in parts[:-1] if not re.fullmatch(_TERM, p)] + parts[-1:]  # CR-9: the last part is the result
    out = re.sub(r"\s{2,}", " ", ", ".join(keep)).strip()
    if not out:
        return s
    links.reverse()
    return re.sub(_MASK, lambda m: links.pop(), out)
