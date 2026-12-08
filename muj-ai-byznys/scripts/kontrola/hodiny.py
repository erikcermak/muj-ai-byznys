"""Hours of 1 client or piece: the 1 reader of the calculator (pocet.py) and the capacity check (rychly_kapacita.py)."""
import re
from fractions import Fraction

from cteni import NUM

NUM_RE = re.compile(NUM)
NASTAVENI = re.compile(r"nastaven\w*:?[ \t]+(%s)" % NUM, re.I)
MESICNE_H = re.compile(r"měsíčně:?[ \t]+(%s)" % NUM, re.I)


def cislo(s):
    m = NUM_RE.search(s or "")
    return Fraction(m.group(0).replace(" ", "").replace(",", ".")) if m else None


def hodiny_kusu(s):
    """(setup | None, monthly) hours of a „Hodiny na 1 kus“ / „Hodiny na 1 klienta“ value: „nastavení N, měsíčně M“
    (no M: 0); without a setup number the monthly or else the first number is monthly. None: no number at all."""
    nast, mes = NASTAVENI.search(s or ""), MESICNE_H.search(s or "")
    if nast:
        return cislo(nast.group(1)), cislo(mes.group(1)) if mes else Fraction(0)
    x = cislo(mes.group(1)) if mes else cislo(s)
    return None if x is None else (None, x)
