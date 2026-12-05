"""Mode-dependent rows of one chunk region (plan 2026-12-02 §4, §4c, rychly.json): P-KOMUNITA in both modes (the only
community link is skool.com/aitvurci); in Rychlý the price card's value parts and the 5 start steps. `kryto` = an amount
D2 lets pass in Rychlý: under a plain „odhad, protože …“ (no 2 offers) or in the „Příklad“ sentence, which names the
offer it copies from above. K01-P07 scores live in zpusoby.py.

zpusoby(p) -> [(kod, line index, oprava)] for the K01-P07 ways (p = cteni._Plan): F-ZPUSOB-BODY (the 6 scores, the
group they give), F-ZPUSOB-DOPORUCENI (the main way from „Začni hned“ while that group has one) and F-ZPUSOB-COJE; the
pitch and the benefits are in rychly_osloveni.py (a missing row is V1 through rychly.json „pridej“).
mista(p) -> F-MISTA findings of block B „Kde najdu zákazníky“ in chunk rychly-nabidky (mista.py reads it).
nalezy(lines, data, lessons) -> [(kod, 1-based line, ukazka, oprava)] on region lines (data = nacti.nacti(rezim));
r12_hity(lines, data, lessons) -> [(line, amount)] D2 checks before the Rychlý relief.
"""
import re

from adresy import cizi_komunita
import mista as _mista
import rychly_osloveni
import rychly_pestre
from castky import r12
from nacti import UPLNY
from pravidla import trh
from radky import ODHAD_PROC, nadpis
from cena_radek import CENA_KUPCE, VZOR_K
from zpusoby import SKUPINY, _cteni
import skupiny
from skupiny import pole_z_bodu  # noqa: F401  re-exported: the quadrant rule lives in skupiny.py

D2_OPRAVA = {False: "U částky dej odkaz a rok, nebo napiš „odhad“ a hned pod něj 2 podobné nabídky s odkazy na 2 různé "
                    "stránky.",
             True: "U částky dej odkaz a rok, nebo napiš „odhad, protože …“ s důvodem."}

CENIK = re.compile(r"^###[ \t]+💰")
CO_JE = re.compile(r"^\|\s*(?:\*\*)?Co v něm je(?:\*\*)?\s*\|")
HODNOTA = re.compile(r"\bhodnota\b", re.I)
KROKY = re.compile(r"^[-•*][ \t]+\*\*Kroky:\*\*")
KROK = re.compile(r"^\s+\d+\.[ \t]+\S")
PRIKLAD = re.compile(r"^[-•*][ \t]+\*\*Příklad:\*\* .* z (?:nabídky „[^“]+“|odhadu|ceny) (?:výš|níž)\.")
PARTS = (3, 4)
NAVIC = re.compile(r"^####[ \t]+(?:[^\w\s]+[ \t]+)?([A-Z])[2-9]\b")  # a 2nd offer (G3), never way „7. A4 letáky“
VZOR_B = "- **Body:** " + ", ".join("%s N%s" % (b[0], "" if k in skupiny.BEZ_DUVODU else " (důvod)")
                                 for k, b in zip(skupiny.KLICE, skupiny.SLOVA))
N_KROKU = 5
CO_JE_SLOV = (8, 15)
MISTA_POCET = (3, 6)
OBOR_HLAVA = re.compile(r"^###[ \t]+(?:\S+[ \t]+)?Obor[ \t]+([A-Z]),")
BEZ_PRIKLADU = "U čísla %%d dej do „%s“ cenu kupce, %s: příklad z ní spočítá kód." % (CENA_KUPCE, VZOR_K)
VZOR_M = "- **<Název místa>** (<typ>): <proč tam kupci jsou> · <co tam udělat>"


def _odsazeni(line):
    return len(line) - len(line.lstrip())


def kryto(lines, i):
    """True for the „Příklad“ sentence, or when line i or a less indented line it sits under (up to the row at the
    left edge) says „odhad, protože“."""
    if PRIKLAD.match(lines[i]):
        return True
    level = None
    for j in range(i, -1, -1):
        line = lines[j]
        if not line.strip() or nadpis(line):
            if j < i:
                return False
            continue
        if level is None or _odsazeni(line) < level:
            if ODHAD_PROC.search(line):
                return True
            level = _odsazeni(line)
            if level == 0:
                return False
    return False


def _ceniky(lines):
    out = []
    for i, line in enumerate(lines):
        if not CENIK.match(line):
            continue
        end = next((j for j in range(i + 1, len(lines)) if nadpis(lines[j]) and nadpis(lines[j])[0] <= 3), len(lines))
        row = next((j for j in range(i + 1, end) if CO_JE.match(lines[j])), None)
        n = len(HODNOTA.findall(lines[row])) if row is not None else 0
        if row is None or not PARTS[0] <= n <= PARTS[1]:
            out.append(("F-RYCHLY-CENIK", (row if row is not None else i) + 1, line.strip(),
                        "Pod „- **Části:**“ dej %d až %d řádků „  - „<část>“ N Kč (odhad: N hodin × N Kč za hodinu "
                        "kupce)“, teď jich je %d."
                        % (PARTS[0], PARTS[1], n)))
    return out


def _kroky(lines):
    out = []
    for i, line in enumerate(lines):
        if KROKY.match(line):
            n = 0
            for nxt in lines[i + 1:]:
                if not KROK.match(nxt):
                    break
                n += 1
            if n != N_KROKU:
                out.append(("F-RYCHLY-KROKY", i + 1, line.strip(), "Pod řádek „**Kroky:**“ dej přesně %d očíslovaných "
                            "kroků („  1. …“), teď jich je %d." % (N_KROKU, n)))
    return out


def r12_hity(lines, data, lessons):
    """R12 for the R12 lessons of this chunk. A lesson with market labels in `r12.rows` is checked only in its
    market-price text (its own price, price table and cost carry no web price); any other R12 lesson on every line."""
    les = [l for l in lessons if l in data["r12"]["lessons"]]
    rows = data["r12"].get("rows") or {}
    if not les:
        return []
    bad = r12(lines)
    if not all(l in rows for l in les):
        return bad
    market = trh(lines, sorted({lab for l in les for lab in rows[l]}, key=len, reverse=True))

    def inside(n, raw):
        at = lines[n - 1].find(raw)
        return any(a <= at < b for a, b in market.get(n - 1, ()))
    return [(n, raw) for n, raw in bad if inside(n, raw)]


def nalezy(lines, data, lessons):
    rychly = data.get("rezim", UPLNY) != UPLNY
    out = [("D2", n, raw, D2_OPRAVA[rychly]) for n, raw in r12_hity(lines, data, lessons)
           if not (rychly and kryto(lines, n - 1))]
    out += [("P-KOMUNITA", n, raw, oprava) for n, line in enumerate(lines, 1) for raw, oprava in cizi_komunita(line)]
    return out + (_ceniky(lines) + _kroky(lines) + _navic(lines) if rychly else [])


def _navic(lines):
    return [("F-RYCHLY-NABIDKA", n, line.strip(), "Obor %s má jen 1 nabídku: tuhle kartu celou smaž." % m.group(1))
            for n, line in enumerate(lines, 1) for m in [NAVIC.match(line)] if m]


def _body(n, hi, rows, want, out):
    i, v = rows.get("Body", (hi, None))
    b = skupiny.body(v)
    if not b:
        out.append(("F-ZPUSOB-BODY", i, "Piš u čísla %d přesně „%s“: N je 1 až 5, v závorkách 1 důvod z mých odpovědí."
                    % (n, VZOR_B)))
        return
    (uceni, _), (vydelek, _) = b["uceni"], b["vydelek"]
    k = skupiny.skupina(b)
    if want and SKUPINY[k] != want:
        out.append(("F-ZPUSOB-BODY", i, "Podle bodů (učení %d, výdělek %d) patří číslo %d do „%s“, v přehledu je v "
                    "„%s“: oprav body, nebo dej číslo do „%s“ v přehledu i v řádku „Skupina“." % (
                        uceni, vydelek, n, SKUPINY[k], want, SKUPINY[k])))


def _doporuceni(d, karty, out):
    main = d["hlavni"] if d["hlavni"] is not None else (d["doporucene"] or [None])[0]
    hned = d["pole"]["zacni"]
    if main is None or not hned or main in hned:
        return
    at = next((hi for n, _, hi, _, _ in karty if n == main), 0)
    out.append(("F-ZPUSOB-DOPORUCENI", at, "Doporučené číslo %d není ve skupině „%s“: doporuč číslo z ní (%s) v „Moje "
                "doporučení“ i v řádku „Způsob“." % (main, SKUPINY["zacni"], ", ".join(map(str, hned)))))


def _karta(n, hi, rows, out, cena=None):
    """The price example, the problem and „Co to je“ (8 to 15 words) of 1 way; no example where the door already says
    why (a missing or refused CENA_KUPCE row: zpusoby.kontrola)."""
    if "Příklad" not in rows and CENA_KUPCE in rows and not (cena or {}).get("vady"):
        out.append(("F-ZPUSOB-PRIKLAD", rows[CENA_KUPCE][0], BEZ_PRIKLADU % n))
    out += rychly_pestre.problem(n, hi, rows)
    if "Co to je" in rows:
        i, v = rows["Co to je"]
        if not CO_JE_SLOV[0] <= len(v.split()) <= CO_JE_SLOV[1]:
            out.append(("F-ZPUSOB-COJE", i, "„Co to je“ u čísla %d piš v %d až %d slovech, teď jich je %d." % (
                n, CO_JE_SLOV[0], CO_JE_SLOV[1], len(v.split()))))


def zpusoby(p):
    found = _cteni(p)
    if not found or found[0]["stara"]:
        return []
    d, karty = found
    out = []
    _doporuceni(d, karty, out)
    for r, (n, _, hi, rows, _) in zip(d["radky"], karty):
        _body(n, hi, rows, next((SKUPINY[k] for k, ns in d["pole"].items() if n in ns), None), out)
        _karta(n, hi, rows, out, r["cena"])
    return out + rychly_osloveni.kontrola(p, karty) + skupiny.kontrola(p)


def mista(p):
    """Block B: 3–6 places in the row shape for every obor of chunk rychly-nabidky, each type from mista.TYPY."""
    span = p.chunk(_mista.RYCHLY)
    if not span:
        return []
    letters = [m.group(1) for m in (OBOR_HLAVA.match(p.lines[i]) for i in range(*span)) if m]
    d = _mista.mista(p)
    if not d or not d["rychly"]:
        return [("F-MISTA", span[1] - 1, "Za „Moje ceny“ přidej část „### %s“ a pod ni ke každému oboru „#### Obor A, "
                 "<obor>“ s 3 až 6 řádky „%s“." % (_mista.HLAVA, VZOR_M))]
    out, have = [], {o["letter"] for o in d["obory"]}
    out += [("F-MISTA", d["line"], "Do „%s“ přidej „#### Obor %s, <obor>“ s 3 až 6 místy." % (_mista.HLAVA, x))
            for x in letters if x not in have]
    for o in d["obory"]:
        out += [("F-MISTA", i, "Místo piš přesně „%s“." % VZOR_M) for i in o["spatne"]]
        out += [("F-MISTA", m["line"], "Typ „%s“ neznám: dej jeden z %s." % (m["typ"], " | ".join(_mista.TYPY)))
                for m in o["mista"] if m["typ"] not in _mista.TYPY]
        if not MISTA_POCET[0] <= len(o["mista"]) <= MISTA_POCET[1]:
            out.append(("F-MISTA", o["line"], "U oboru %s dej 3 až 6 míst, teď jich je %d." % (o["letter"], len(o["mista"]))))
    return out
