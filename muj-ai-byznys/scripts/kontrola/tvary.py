"""The one parser for the shapes plan text shares (plan 2026-11-30 W4, contract C3): offer card headings and amounts.

KARTA matches a card heading line („#### 🏆 A1 „Název“ · 3,5 ze 4“) or its text without the `#`s. Named groups:
medaile (🏆/🥈/🥉) · id („A1“) · pismeno („A“) · cislo („1“) · nazev · hvezdy („3,5“; None when the score is left out).
castky(text) -> [Castka(hodnota, mena, raw)] in text order: hodnota = whole units as int („15 tis.“, „15k“ ×1000),
mena = CZK/USD/EUR/GBP, raw = the exact substring of `text`, .klic = „15000CZK“. A range („1 500 až 3 000 Kč“,
„15–20 tis. Kč“) gives both ends; the low end borrows the high end's currency, and its multiplier when the low number is the smaller one.
bez_prepoctu(text) blanks (same length) each „(asi N Kč)“ / „(zhruba …)“ conversion that directly follows an amount in
another currency and holds only that amount or range; checkers read the blanked text, so the source amount stays checked.
zapis(text) -> [(raw, right)]: each number in English or German form, „12.000 Kč“, „125,000“, „6.5 million“, with its
Czech form („12 000 Kč“, „125 000“, „6,5 milionu“); links, dates, versions and Czech decimals („2,5 hodiny“, „22,312 Kč
za dolar“) pass: 1 comma group counts as thousands only when it ends in 00 or stands before a foreign currency.
Do not copy these patterns; import them from here.
"""
import re
from collections import namedtuple


class Castka(namedtuple("Castka", "hodnota mena raw")):
    __slots__ = ()

    @property
    def klic(self):
        """„99000CZK“: the match key, so „1 699 dolarů“ and „$1,699“ are the same amount."""
        return "%d%s" % (self.hodnota, self.mena)

    @property
    def presne(self):
        """„24.99“, „12“ for „$12.00“: hodnota with the decimals klic drops (a „tis.“/„k“ amount has none left)."""
        m = re.search(r"(?<=\d)[.,](\d{1,2})(?!\d)", self.raw)
        dec = m.group(1).rstrip("0") if m and _cele(self.raw[:m.start()]) == self.hodnota else ""
        return "%d.%s" % (self.hodnota, dec) if dec else str(self.hodnota)


_L = r"[^\W\d_]"
_SP = r"[ \u00a0\u202f]"
KARTA = re.compile(r"^(?:#{1,6}[ \t]+)?(?P<medaile>🏆|🥈|🥉)\ufe0f?[ \t]+(?P<id>(?P<pismeno>[A-Z])(?P<cislo>\d+))[ \t]+"
                   r"„(?P<nazev>[^“]+)“(?:[ \t]*·[ \t]*(?P<hvezdy>\d+(?:[,.]5)?)(?:[ \t]+%s+)?[ \t]+ze[ \t]+4)?" % _L)


def _num(p):
    return (r"(?<![\w.,])(?P<%sn>\d{1,3}(?:[ .,\u00a0\u202f]\d{3})+|\d+)(?P<%sd>[.,]\d{1,2})?"
            r"(?:%s?(?P<%sm>k(?!%s)|tis\.|tis(?!%s)|tisíc%s*))?" % (p, p, _SP, p, _L, _L, _L))


def _cur(p):
    return r"(?P<%sc>Kč|Kc|CZK|korun%s*|USD|dolar%s*|\$|EUR|eur%s*|€|£|GBP|liber%s*)" % (p, _L, _L, _L, _L)


_AMOUNT = re.compile(r"%s%s?(?:,[-–]%s?)?%s|%s%s?%s" % (_num("a"), _SP, _SP, _cur("a"), _cur("b"), _SP, _num("b")), re.I)
_LOW = re.compile(r"(?P<lo>%s)%s*(?:až|–|—|-|do)%s*$" % (_num("l"), _SP, _SP), re.I)


def _mena(c):
    c = c.lower()
    if re.match(r"kč|kc|czk|korun", c):
        return "CZK"
    if re.match(r"\$|usd|dolar", c):
        return "USD"
    return "EUR" if re.match(r"€|eur", c) else "GBP"


def _cele(whole):
    return int(re.sub(r"\D", "", whole))


def _hodnota(whole, dec, mul):
    if not mul:
        return _cele(whole)
    return int(round((_cele(whole) + (float("0" + dec.replace(",", ".")) if dec else 0.0)) * 1000))


def castky(text):
    """Every amount with a currency in `text`, range low ends included; see the module docblock."""
    out, last_end = [], 0
    for m in _AMOUNT.finditer(text):
        p = "a" if m.group("an") is not None else "b"
        mena, mul = _mena(m.group(p + "c")), m.group(p + "m")
        low = _LOW.search(text, last_end, m.start()) if p == "a" else None
        if low:
            borrow = mul if not low.group("lm") and _cele(low.group("ln")) < _cele(m.group("an")) else None
            out.append(Castka(_hodnota(low.group("ln"), low.group("ld"), low.group("lm") or borrow), mena,
                              low.group("lo")))
        out.append(Castka(_hodnota(m.group(p + "n"), m.group(p + "d"), mul), mena, m.group(0)))
        last_end = m.end()
    return out


_PREPOCET = re.compile(r"%s*\((?:asi|zhruba)%s+(?P<v>[^()]*)\)" % (_SP, _SP), re.I)
_ZBYTEK = re.compile(r"[\s\u00a0\u202f]|až|do|[–—-]", re.I)


def bez_prepoctu(text):
    """`text` with every conversion bracket replaced by spaces; see the module docblock."""
    out, src = text, castky(text)
    for m in _PREPOCET.finditer(text):
        inner = castky(m.group("v"))
        rest = m.group("v")
        for c in inner:
            rest = rest.replace(c.raw, "", 1)
        before = [c for c in src if text.endswith(c.raw, 0, m.start())]
        if (inner and len(inner) <= 2 and not _ZBYTEK.sub("", rest) and before
                and all(c.mena != before[0].mena for c in inner)):
            out = out[:m.start()] + " " * (m.end() - m.start()) + out[m.end():]
    return out


_UNIT = r"million[s]?|billion[s]?|milion\w*|miliard\w*|tis\.|Kč|CZK|korun\w*|USD|\$|EUR|€|£|GBP"
_ZAPIS = re.compile(r"(?<![\w.,/])(?:(?P<g>(?!0[.,])\d{1,3}(?P<s>[.,])\d{3}(?:(?P=s)\d{3})*)(?P<d>(?!(?P=s))[.,]\d{1,2})?(?![.,]?\d)|(?P<n>\d+(?:[.,]\d+)?))"
                    r"(?:(?P<sp>%s)(?P<u>%s)(?!\w))?" % (_SP, _UNIT))
_EN = {"million": ("milion", "miliony", "milionů", "milionu"), "billion": ("miliarda", "miliardy", "miliard", "miliardy")}


def _slovo(n, word):
    """The Czech word for an English million/billion after the Czech number `n`."""
    forms = _EN[word.rstrip("s")]
    if "," in n:
        return forms[3]
    return forms[0] if n == "1" else forms[1] if n in ("2", "3", "4") else forms[2]


def zapis(text):
    """Numbers written in English or German form, with the Czech form; see the module docblock."""
    from adresy import URL_RE
    text = URL_RE.sub(lambda m: " " * len(m.group(0)), text)
    out = []
    for m in _ZAPIS.finditer(text):
        unit, sp = m.group("u") or "", m.group("sp") or " "
        one = m.group("s") == "," and m.group("g").count(",") == 1 and not m.group("d")
        if one and not (m.group("g").endswith("00") or re.match(r"\$|USD|€|EUR|£|GBP|million|billion", unit, re.I)):
            continue  # „22,312 Kč za dolar“ is a Czech decimal; „125,000“ and „1,999 $“ are not
        if m.group("g"):
            n = m.group("g").replace(m.group("s"), " ") + ("," + m.group("d")[1:] if m.group("d") else "")
        elif m.group("n") and (unit.lower().startswith(("million", "billion")) or ("." in m.group("n") and unit)):
            n = m.group("n").replace(".", ",")
        else:
            continue
        if unit.lower().startswith(("million", "billion")):
            unit = _slovo(n, unit.lower())
        out.append((m.group(0), n + (sp + unit if unit else "")))
    return out
