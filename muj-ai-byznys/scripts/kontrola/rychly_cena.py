"""Rychlý money and hours as the model writes them (plan 2026-12-02 H1): 1 strict grammar, Czech and Slovak, Kč, €, $, £.

cena(text) -> {text, jednou, mesicne, kus, rok, mena} of a whole „Cena“ row | None: anything left over, 2 currencies or
0 is no price, never a sum. vada(text) -> the finding that names every allowed shape. hodiny(text) -> hours a week
(Fraction) | None. obdobi(after) -> the „Příklad“ period of the words right after an amount | None. ztrata(text) ->
(yearly loss, currency) of the „Kolik … problém stojí“ row | None. blizko(jednou, mesicne) -> True for a setup near the
monthly amount, which no offer may have. The prose rewrite of a price: cena_prepis.py.
karta(parts) -> casti() in card order. rytmus(...) -> casti()'s period words alone. rozmezi(text) -> a way's or a price table's price (cena() shapes; each amount
may be „A až B“, „A–B“, „A Kč až B Kč“ or „od A“; a one-off also „za zakázku“; a piece „za kus“ or a JEDNOTKY unit like
„za fotku“) | None: low ends in jednou/mesicne, high ends in *_do, `jednotka` the piece's unit, `otevrena` an open top.
tvar(c) -> the shape rules 1 price breaks (blizko, stavba), the same for offers and ways.
"""
import re
from fractions import Fraction

from cteni import MENA, NUM
from pocet import _castka, _cislo, _f

_A = r"(?:%s) ?(?:%s)(?!\w)" % (NUM, MENA)
MESICNE = r"(?:měsíčně|mesačne|za (?:1 )?měsíc|za (?:1 )?mesiac)"
MESIC = r"(?:%s|měsíčn\w*|mesačn\w*|každý (?:měsíc|mesiac)|/ ?měs|/ ?mes)" % MESICNE  # any monthly word, before or after
JEDNOU = r"(?:jednorázově|jednorazovo)"
NASTAVENI = r"(?:%s za nastavení|%s za nastavenie|nastavení|nastavenie)" % (JEDNOU, JEDNOU)  # old plans: bare „nastavení“
UDRZBA = r"(?: za (?:údržbu|správu))?"
_CENA = re.compile(r"^(?:(?P<n>%s) %s a )?(?P<m>%s) %s%s\.?$|^(?P<j>%s) %s\.?$|^(?P<k>%s)(?: za (?:1 )?kus)?\.?$"
                   % (_A, NASTAVENI, _A, MESICNE, UDRZBA, _A, JEDNOU, _A))
# 1 amount or range: „990 až 1 600 Kč“, „1 500–3 000 Kč“, „2 000 Kč až 4 500 Kč“, „od 7 499 Kč“
_USEK = re.compile(r"^(?:(?P<od>od) )?(?:(?P<lo>%s)(?: ?(?P<lm>%s))?(?: až |[ ]?[–-][ ]?))?(?P<hi>%s) ?(?P<m>%s)(?!\w) ?(?P<za>.*)$"
                   % (NUM, MENA, NUM, MENA))
JEDNOTKY = {"kus": ("kus", "kusy", "kusů"), "fotku": ("fotka", "fotky", "fotek"), "článek": ("článek", "články", "článků"),
            "článok": ("článok", "články", "článkov"), "video": ("video", "videa", "videí"),
            "newsletter": ("newsletter", "newslettery", "newsletterů"), "stranu": ("strana", "strany", "stran"),
            "hodinu": ("hodina", "hodiny", "hodin"), "půl dne": ("půlden", "půldny", "půldnů"), "den": ("den", "dny", "dní"),
            "deň": ("deň", "dni", "dní"), "školení": ("školení",) * 3, "školenie": ("školenie", "školenia", "školení")}
_DRUH = (("n", r"(?:%s|za nastavení|za nastavenie)" % NASTAVENI), ("m", MESICNE + UDRZBA),
         ("j", r"(?:%s|za (?:1 )?(?:zakázku|zákazku|projekt))" % JEDNOU), ("k", r"za (?:1 )?(?P<u>%s)" % "|".join(JEDNOTKY)))
TVARY = ("„N Kč jednorázově za nastavení a M Kč měsíčně za údržbu“, „N Kč měsíčně“, „N Kč jednorázově“ nebo „N Kč za kus“")
SLOVA = {"cs": {"nastaveni": "jednorázově za nastavení", "udrzba": "měsíčně za údržbu", "jednou": "jednorázově",
                "mesicne": "měsíčně", "kus": "za kus", "a": "a"},
         "sk": {"nastaveni": "jednorazovo za nastavenie", "udrzba": "mesačne za údržbu", "jednou": "jednorazovo",
                "mesicne": "mesačne", "kus": "za kus", "a": "a"}}
_HOD = re.compile(r"^(?:asi )?(?P<n>%s)(?:(?: až |[ ]?[–-][ ]?)(?:%s))?(?: ?(?:h|hod|hodin[auy]?|hodín)\.?)?"
                  r"(?P<d> (?:týdně|týždenne|za týden|za týždeň)| (?:denně|denne|každý den|každý deň))?\.?$" % (NUM, NUM))
CAS = r"min\w*|hod\w*|dn[íůi]\w*|dny|týd\w*|týž\w*|měs\w*|mes\w*|rok\w*|let"
OBDOBI = (("za měsíc", r"%s|/ ?měs(?:íc)?\b|/ ?mes(?:iac)?\b" % MESICNE),
          ("za 1 000 zhlédnutí", r"za 1 000 (?:zhlédnutí|zhliadnutí)"),
          ("za kus", r"za (?:1 )?(?:kus|ks|prodej|predaj|stažení|stiahnutie)\b|/ ?ks\b"),
          ("za zakázku", r"za (?:každých )?(?!1 )(?:%s) (?!(?:%s)\b|(?:%s)(?!\w))(?:[^\W\d_]+ )?[^\W\d_]+" % (NUM, CAS, MENA)),
          ("za zakázku", r"za (?:1 )?(?:zakázku|zákazku|projekt)\b|1×|%s" % JEDNOU))
_ZA = re.compile(r"\)?[ \t]*(?:za (?:\d+ )?[^\W\d_]+|/ ?\w+|ročně|ročne|denně|denne|týdně|týždenne)")
_ROK = re.compile(r"za (?:1\. |1 )?rok|ročně|ročne")
# owner 2026-12-04: „nikdy se nedává stejná jednorazová cena na začátku, jako stejná měsíční“
BLIZKO = (Fraction(3, 4), Fraction(133, 100))
STAVBA, PRACE, DOLU = 3, Fraction(1, 2), Fraction(1, 4)  # setup ≥ 3× monthly; ≤ ½ monthly; under ¼ it is dropped


def cena(text):
    m = _CENA.match(re.sub(r"[ \t  ]+", " ", text or "").strip())
    if not m:
        return None
    castky = {k: _castka(m[k]) for k in "nmjk" if m[k]}
    if len({mena for _, mena in castky.values()}) != 1 or any(x <= 0 for x, _ in castky.values()):
        return None
    mena = next(iter(castky.values()))[1]
    get = lambda *ks: next((castky[k][0] for k in ks if k in castky), Fraction(0))  # noqa: E731
    jednou, mesicne, kus = get("n", "j", "k"), get("m"), "k" in castky
    return {"text": popis(jednou, mesicne, mena, kus=kus), "jednou": jednou, "mesicne": mesicne, "kus": kus,
            "rok": jednou + 12 * mesicne, "mena": mena}


def _usek(text):
    """(kind n|m|j|k, low, high, currency, unit | None, open top) of 1 amount with its words, else None."""
    m = _USEK.match(text)
    if not m or (m["od"] and m["lo"]) or (m["lm"] and m["lm"] != m["m"]):
        return None
    hi, mena = _castka("%s %s" % (m["hi"], m["m"]))
    lo = _cislo(m["lo"]) if m["lo"] else hi
    for kind, rx in _DRUH:
        k = re.fullmatch(r"%s\.?" % rx, m["za"])
        if k:
            return (kind, lo, hi, mena, k.groupdict().get("u"), bool(m["od"])) if 0 < lo <= hi else None
    return None


def rozmezi(text):
    t = re.sub(r"[ \t  ]+", " ", text or "").strip()
    dva = re.match(r"^(.*?%s) a (.*)$" % _DRUH[0][1], t)
    parts = [_usek(x) for x in (dva.groups() if dva else (t,))]
    if not all(parts) or len({x[3] for x in parts}) != 1 or [x[0] for x in parts] not in (["n", "m"], ["m"], ["j"], ["k"]):
        return None
    by = {x[0]: x for x in parts}
    mena = parts[0][3]
    jedna = next((by[k] for k in "njk" if k in by), None)
    mes = by.get("m")
    lo = lambda x: x[1] if x else Fraction(0)  # noqa: E731
    hi = lambda x: x[2] if x else Fraction(0)  # noqa: E731
    rozsah = lambda x: ("od %s" % _f(x[1]) if x[5] else x[1] if x[1] == x[2] else "%s až %s" % (_f(x[1]), _f(x[2]))) \
        if x else 0  # noqa: E731
    unit = jedna[4] if jedna and jedna[0] == "k" else None
    return {"jednou": lo(jedna), "jednou_do": hi(jedna), "mesicne": lo(mes), "mesicne_do": hi(mes), "kus": "k" in by,
            "mena": mena, "rok": lo(jedna) + 12 * lo(mes), "jednotka": unit, "otevrena": any(x[5] for x in parts),
            "text": popis(rozsah(jedna), rozsah(mes), mena, "sk" if re.search(r"mesačn|jednorazovo|nastavenie|mesiac", t) else "cs",
                          "k" in by, unit)}


def tvar(c):
    """The shape rules a price breaks, the same for offers and ways: „blizko“ (setup near monthly) and „stavba“ (a setup
    above monthly is a build, so it is at least STAVBA × monthly; a setup under monthly is a small start fee), low ends."""
    j, m = Fraction(c.get("jednou") or 0), Fraction(c.get("mesicne") or 0)
    return {k for k, zle in (("blizko", blizko(j, m)), ("stavba", bool(j and m and BLIZKO[1] * m < j < STAVBA * m)))
            if zle}


def blizko(jednou, mesicne):
    """Setup / monthly inside BLIZKO; a 1-part price never is."""
    return bool(jednou and mesicne and BLIZKO[0] <= Fraction(jednou) / Fraction(mesicne) <= BLIZKO[1])


def casti(jednou, mesicne, mena, lang="cs", kus=False, jednotka=None):
    """[(amount, label)] of 1 price, the 1 place that names its parts: with both, „jednorázově za nastavení“ +
    „měsíčně za údržbu“ (owner 2026-12-04); alone, „jednorázově“ / „měsíčně“ / „za kus“. Amounts are numbers or text."""
    w, f = SLOVA[lang], lambda x: x if isinstance(x, str) else _f(x)
    if jednou and mesicne:
        return [("%s %s" % (f(jednou), mena), w["nastaveni"]), ("%s %s" % (f(mesicne), mena), w["udrzba"])]
    if mesicne:
        return [("%s %s" % (f(mesicne), mena), w["mesicne"])]
    label = "za %s" % jednotka if kus and jednotka and jednotka != "kus" else w["kus" if kus else "jednou"]
    return [("%s %s" % (f(jednou), mena), label)] if jednou else []


def karta(parts):
    """casti() in card order: the setup big first, the monthly part as the 1 small line (owner 2026-12-04 pm)."""
    return list(parts)


def popis(jednou, mesicne, mena, lang="cs", kus=False, jednotka=None):
    """The price as 1 line: „2 990 € jednorázově za nastavení a 390 € měsíčně za údržbu“."""
    return (" %s " % SLOVA[lang]["a"]).join("%s %s" % c for c in casti(jednou, mesicne, mena, lang, kus, jednotka))


def rytmus(jednou, mesicne, lang="cs", kus=False, jednotka=None):
    """How often 1 price is paid, its casti() labels without amounts: „jednorázově“, „měsíčně“, „za kus“ or
    „jednorázově za nastavení a měsíčně za údržbu“; "" without a price."""
    return (" %s " % SLOVA[lang]["a"]).join(x for _, x in casti(jednou, mesicne, "", lang, kus, jednotka))


def vada(text):
    return ("„Cena“ je „%s“: piš jen 1 cenu nad 0 v 1 měně a nic za ní, přesně v 1 z tvarů %s." % ((text or "").strip(), TVARY))


def hodiny(text):
    """„6“, „6 hodin týdně“, „2,5“, „2 hodiny denně“ (× 7); a range gives its low end."""
    m = _HOD.match((text or "").strip())
    n = _cislo(m["n"]) if m else None
    return n * (7 if re.match(" (?:denn|každý)", m["d"] or "") else 1) if n else None


def obdobi(after):
    """(period | None, True when a unit stands there): an unknown unit („za hodinu“, „za rok“) is never guessed."""
    near = re.split(r"https?://|[,;(]|\. ", after, maxsplit=1)[0]
    for key, rx in OBDOBI:
        if re.match(r"\)?[ \t]*(?:%s)" % rx, near):
            return key, True
    return None, bool(_ZA.match(near))


def ztrata(text):
    """The amount beside „za rok“, else 12 × the one beside „měsíčně“; None when the row has neither."""
    for rx, krat in ((_ROK, 1), (re.compile(MESICNE), 12)):
        for usek in re.split(r"[;=(]|,(?!\d)", text or ""):
            a = re.search(_A, usek)
            if a and "×" not in usek and rx.search(usek):
                x, mena = _castka(a.group(0))
                return x * krat, mena
    return None
