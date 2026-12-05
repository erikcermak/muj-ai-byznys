"""The pitch and the benefits of the 10 Rychlý ways: kontrola(p, karty) -> [(kod, line index, oprava)], karty = the
cards of zpusoby._cteni.

F-ZPUSOB-OSLOVENI: „Oslovení“ speaks to the buyer („vám“) in 2 to 4 short sentences. F-ZPUSOB-PRINESE: „Co z toho má
zákazník“ has 2 lines „◦ <phrase> · <sentence>“ (karta_a.ZISK), a measurable number in the pair (_meritelne), no range, nothing over the caps
(hours and leads only with their period in words), no earned money unless a linked line about earning holds the number (a price of others does not).
F-RYCHLY-RUZNE: the same whole phrase on 3 or more cards. A missing row is V1 through rychly.json „pridej“.
"""
import re

from cteni import MENA, NUM, SENTENCE_END, _num
from karta_a import PRINOS_RADEK, ZISK
from pocet import TVARY
from rychly_cena import JEDNOTKY

VET, SLOV = (2, 4), 45
VAM = re.compile(r"\b(?:v[áy]m|vás|vámi|vami|vy|váš|vaš\w*|\w+(?:áte|íte|ete|ujte|ejte))\b", re.I)
ZNAMENA = re.compile(r"\bto znamen", re.I)
OSLOVENI = ("„Oslovení“ u čísla %d řekni kupci ve 3 krátkých větách s „vám“: otázka na jeho problém, co mu s AI připravíš, "
            "co tím získá.")
PRINOS = "U čísla %d dej 2 řádky „◦ <co přesně získá> · <1 věta>“, aspoň 1 s číslem bez rozsahu. Teď: %s."
STEJNE = "Stejný přínos je u čísel %s: u každé karty ho spočítej zvlášť z práce toho kupce."
ROZSAH = re.compile(r"\d\s*(?:až|–|-)\s*\d")
ROZSAH_CELY = re.compile(r"\d[\d ,]*\s*(?:až|–|-)\s*\d+")
RADOST = re.compile(r"\b(?:víc|více|viac) radosti", re.I)
# Caps from the AI audit (prompt-generator.ts:372-383), „raději podcenit“: the highest number a benefit may show.
HODIN, POPTAVEK, PROCENT = 8, 15, 25
TYDNU_MESICNE = 4.3  # the recipe's own factor
_N = r"(?P<n>%s)[ \t]*" % NUM
HODINY = re.compile(_N + r"(?:h\b|hod|(?P<min>min(?:ut|út|\b)))", re.I)
NONSTOP = re.compile(r"^(?!.*(?:ušet|ušetr)).*\b24 (?:hodin|hodín|h) (?:denně|denne)", re.I)  # opening hours, no saving
POPTAVKY = re.compile(_N + r"(?:nov\w+ )?(?:poptáv|dopyt)|" + _N.replace("<n>", "<m>") + r"nov\w+ (?:zákaz|klient|kupuj)", re.I)
PROCENTA = re.compile(_N + "%")
_ZA = r"(?:za|každ[ýé]) (?:1 )?"
TYDNU = ((re.compile(r"denně|denne|%sde[nň]\b" % _ZA, re.I), 7), (re.compile(r"týdně|týždenne|%s(?:týden|týždeň)" % _ZA, re.I), 1),
         (re.compile(r"měsíčně|mesačne|%s(?:měsíc|mesiac)" % _ZA, re.I), 1 / TYDNU_MESICNE), (re.compile(r"ročně|ročne|%srok" % _ZA, re.I), 1 / 52))
VYDELA = re.compile(r"vyděl|zarob|zárob|přinese|prinesie|tržb|tržeb|\bobrat[uy]?\b|\bzisk|příjm|príjm", re.I)
CASTKA = re.compile(r"(?<!\d)(?<!\d )(?:%s) ?(?:%s)(?!\w)" % (NUM, MENA))
NAKOLIKRAT = 3
_FORMY = {f for t in (*JEDNOTKY.values(), *TVARY.values()) for f in t}  # the count units prices and goals already use
KUSY = re.compile(_N + r"(?:\w+[ \t]+)?(?:%s)" % "|".join(sorted({f[:4] + r"\w*" if len(f) > 4 else f + r"\b"
                                                                      for f in _FORMY}, key=len, reverse=True)), re.I)
NASOBEK = re.compile(r"\d[ \t]*×|×[ \t]*\d")


def _vety(v):
    return [x for y in SENTENCE_END.split(v.strip(" „“\"")) for x in re.split(r"(?<=\w{3}[.!?])\s+(?=\d)", y) if x.strip()]


def osloveni_ok(v):
    return (VET[0] <= len(_vety(v)) <= VET[1] and len(v.split()) <= SLOV and bool(VAM.search(v))
            and not ZNAMENA.search(v))


def _tydne(text, m):
    """How many times a week the number of match m comes: its nearest period after it, else before it; 0 without one."""
    za = [(x.start(), k) for rx, k in TYDNU for x in rx.finditer(text)]
    return min(za, key=lambda x: (x[0] < m.start(), abs(x[0] - m.start())), default=(0, 0))[1]


def _hodiny(text):
    """The most hours a week the phrase promises, 0 when it names no period."""
    return 0 if NONSTOP.match(text) else max(
        [_num(m["n"]) / (60 if m["min"] else 1) * _tydne(text, m) for m in HODINY.finditer(text)], default=0)


def _bez_zdroje(text, zdroje):
    """The first amount a phrase about earning names that no sourced line of the plan holds, or None."""
    return next((x for x in CASTKA.findall(text) if x not in zdroje), None) if VYDELA.search(text) else None


def _meritelne(t):
    """True when a number in t has a unit (hours, money, %, leads, a count unit, ×), a period, or counts 2+ finished
    things („20 šablon“); a lone „1 nová služba“ or „1 hotová ukázka“ measures nothing."""
    return any(rx.search(t) for rx in (HODINY, POPTAVKY, PROCENTA, CASTKA, KUSY, NASOBEK)) or any(
        _tydne(t, m) or _num(m.group()) >= 2 for m in re.finditer(NUM, t))


def _vada(line, zdroje):
    """What is wrong with 1 benefit line, in Czech words, or None."""
    m = ZISK.match(line)
    if not m:
        return "v řádku chybí „·“ a věta za ním"
    t = m["titul"]
    nums = [_num(x) for x in re.findall(NUM, t)]
    cely = t + " " + m["veta"]  # the page drops a line with either of these 2, in the sentence too
    if ROZSAH.search(cely):
        return "„%s“ je rozsah, vyber 1 číslo, raději menší" % ROZSAH_CELY.search(cely)[0]
    if RADOST.search(cely):
        return "„víc radosti“ se nedá spočítat"
    if any(x <= 0 for x in nums):
        return "číslo musí být větší než 0"
    if _hodiny(t) > HODIN:
        return "hodin je moc, dej nejvýš %d hodin týdně" % HODIN
    if any(_num(x["n"] or x["m"]) * _tydne(t, x) * TYDNU_MESICNE > POPTAVEK + 1e-6 for x in POPTAVKY.finditer(t)):
        return "poptávek je moc, dej nejvýš %d poptávek za měsíc" % POPTAVEK
    if any(_num(x["n"]) > PROCENT for x in PROCENTA.finditer(t)):
        return "procent je moc, dej nejvýš %d %%" % PROCENT
    castka = _bez_zdroje(t, zdroje) or _bez_zdroje(m["veta"], zdroje)
    return castka and "vydělaných „%s“ nemá v plánu zdroj, slib radši ušetřený čas nebo počet hotových věcí" % castka


def _prinos(n, i, lines, zdroje):
    if len(lines) != 2:
        return [("F-ZPUSOB-PRINESE", i, PRINOS % (n, "řádků je %d" % len(lines)))]
    vady = [(j, _vada(line, zdroje)) for j, line in lines]
    out = [("F-ZPUSOB-PRINESE", j, PRINOS % (n, v)) for j, v in vady if v]
    if not out and not any(_meritelne(line) for _, line in lines):
        out = [("F-ZPUSOB-PRINESE", i, PRINOS % (n, "žádný řádek nemá číslo, které jde změřit: hodiny, Kč, %, poptávky nebo aspoň 2 hotové věci"))]
    return out


def _stejne(karty):
    kde = {}
    for n, _, _, rows, _ in karty:
        if PRINOS_RADEK in rows:
            for j, line in rows.get(("◦",), (0, []))[1]:
                m = ZISK.match(line)
                if m:
                    kde.setdefault(" ".join(m["titul"].casefold().split()), {})[n] = j
    out = []
    for x in kde.values():
        if len(x) >= NAKOLIKRAT:
            *prvni, posledni = map(str, sorted(x))
            out.append(("F-RYCHLY-RUZNE", x[int(posledni)], STEJNE % "%s a %s" % (", ".join(prvni), posledni)))
    return out


def kontrola(p, karty):
    out = []
    zdroje = {c for x in p.lines if "http" in x and VYDELA.search(re.sub(r"https?://\S+", "", x)) for c in CASTKA.findall(x)}
    for n, _, _, rows, _ in karty:
        if "Oslovení" in rows and not osloveni_ok(rows["Oslovení"][1]):
            out.append(("F-ZPUSOB-OSLOVENI", rows["Oslovení"][0], OSLOVENI % n))
        if PRINOS_RADEK in rows:
            i = rows[PRINOS_RADEK][0]
            out += _prinos(n, i, rows.get(("◦",), (i, []))[1], zdroje)
    return out + _stejne(karty)
