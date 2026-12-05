"""Rychlý: the writing fixes code does before the check (plan 2026-12-02 G2) and the line map every expansion carries.

A step's text is a list of `R(line, src)`: `src` is the 0-based line of the model's own krok.md the line came from, so
a finding on a line code wrote still names the line the model can edit, and krok.md itself is never rewritten (G8).
oprav(line, rules) changes only the spelling a rule itself asks for (P-CISLA, P-TUCNE, P-ZAPIS, P-POMLCKA and „asi“ in a
benefit line); quotes, names, phone numbers, links, sums and facts stay, and what it cannot fix stays a CHYBA (H3).
"""
import re
from collections import namedtuple

from adresy import URL_RE
from cteni import NUM
from karta_a import PRINOS
from tvary import zapis

R = namedtuple("R", "line src")
_SLOVA = {"jed": "1", "dv": "2", "tř": "3", "čtyř": "4", "pět": "5", "šest": "6", "sedm": "7", "osm": "8", "devět": "9",
          "deset": "10"}
_KRAT = re.compile(r"(?:krát|^jednou)$")
_LEAD = re.compile(r"^([ \t]*(?:>[ \t]*)?(?:\d{1,2}\.[ \t]+)?(?:[•◦▪-][ \t]+)*)(.*)$")
_STITEK = re.compile(r"^([^:*]+?):(?=[ \t]|$)")
_ASI = re.compile(r"^([ \t]*(?:[-*•][ \t]+)?◦[ \t]+)(?:asi|zhruba|přibližně)[ \t]+")
_ROZPETI = re.compile(r"(?<![\d–—-])(?<!\d )(%s)(?:[ \t]*[–—][ \t]*|[ \t]+-[ \t]+)(%s)(?![ \t]*[–—-][ \t]*\d|[^.;]*=)" % (NUM, NUM))
_POMLCKA = re.compile(r"(?:(?<!\d)[ \t]+[–—-][ \t]+(?=\S)|(?<=\d)[ \t]+[–—-][ \t]+(?=[^\s\d]))")
# What no fix may touch: links, quotes, phone numbers and a capitalised name that starts with a number word.
_NECHAT = re.compile(r"%s|„[^“]*“|(?<!\d)(?:\+?\d{3}[ –-]?)?\d{3}[ –-]\d{3}[ –-]\d{3}(?!\d)|%s" % (
    URL_RE.pattern, r"(?:(?<=[^\W\d_] )|(?<=[^\W\d_], ))(?:Jed|Dv|Tř|Čtyř|Pět|Šest|Sedm|Osm|Devět|Deset)\w*(?: \w+)?"
    r"|(?:Jed|Dv|Tř|Čtyř|Pět|Šest|Sedm|Osm|Devět|Deset)\w* [A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]\w+"))

def radky(text):
    """The R lines of the model's text."""
    return [R(line, i) for i, line in enumerate(text.splitlines())]


def spoj(rs):
    return "\n".join(r.line for r in rs)


def _cislice(m):
    w = m.group(0).casefold()
    n = next((d for k, d in _SLOVA.items() if w.startswith(k)), None)
    if n is None:
        return m.group(0)
    if w == "jednou" and re.match(r"[ \t]+ze?\b", m.string[m.end():]):  # „jednou z možností“ is no count of times
        return n
    return n + "×" if _KRAT.search(w) else n


def _mimo(text, fn):
    """`fn` on the text with every _NECHAT span behind 1 placeholder character, put back unchanged."""
    nech = []
    out = fn(_NECHAT.sub(lambda m: nech.append(m.group(0)) or chr(0xE000 + len(nech) - 1), text))
    return re.sub("[\ue000-\uf8ff]", lambda m: nech[ord(m.group(0)) - 0xE000], out)


def _tucne(line, rule):
    if not rule.search(line):
        return line
    lead, rest = _LEAD.match(line).groups()
    m = _STITEK.match(rest)
    if not m or re.search(r"[„“(]", m.group(1)):  # a colon inside a note or after a name is no label
        return line
    return "%s**%s:**%s" % (lead, m.group(1), rest[m.end():])


def _pomlcky(text):
    cislo = lambda x: float(x.replace(" ", "").replace(",", "."))  # noqa: E731
    text = _ROZPETI.sub(lambda m: "%s až %s" % m.groups() if cislo(m[1]) < cislo(m[2]) else m.group(0), text)
    return _POMLCKA.sub(", ", text)


def _zapis(text):
    """Each number of tvary.zapis in its Czech form, replaced where it stands, left to right."""
    out, at = "", 0
    for raw, right in zapis(text):
        m = re.compile(r"(?<![\w.,/-])%s" % re.escape(raw)).search(text, at)
        if m:
            out, at = out + text[at:m.start()] + right, m.end()
    return out + text[at:]


def oprav(line, rules):
    """1 line with the fixes above; `rules` = {code: compiled pattern} of nacti()["rules"]."""
    if line.startswith(("#", "|")) or line.lstrip().startswith("```"):
        tab = True
    else:
        tab = False
        short = _ASI.sub(r"\1", line)
        line = short if short != line and PRINOS.match(short) else line
        if "P-TUCNE" in rules:
            line = _tucne(line, rules["P-TUCNE"])
    lead = re.match(r"^[ \t]*(?:>[ \t]*)?(?:[-•◦▪*][ \t]+)*", line).end()
    head, body = line[:lead], line[lead:]
    if not (tab and re.fullmatch(r"[|\s:-]+", line)):
        body = _mimo(body, _pomlcky)
    if "P-CISLA" in rules:
        body = _mimo(body, lambda t: rules["P-CISLA"].sub(_cislice, t))
    body = _mimo(body, _zapis)
    return head + body


def oprav_vse(rs, data):
    rules = {r["code"]: r["re"] for r in data["rules"]}
    return [R(oprav(r.line, rules), r.src) for r in rs]
