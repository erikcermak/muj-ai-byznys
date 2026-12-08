"""The ways' groups by code (plan 2026-12-02 F3, F6): in Rychlý the model writes only the `Body` row of each K01-P07
card; the code reads it and writes the card's `Skupina` row and the Přehled group lines.

body(v) -> {klic: (score, reason)} | None for 1 `Body` value (Czech or Slovak words, a reason may hold 1 level of
brackets, „rychlost“ and „AI“ may have none, then ""); pole_z_bodu(uceni, vydelek) -> zacni|maly|velky|odlozit; prepis(text) -> the chunk text with Skupina and
Přehled written from Body (cards whose Body does not parse keep their rows); serad(rs) -> (rs, {old n: new n}):
Rychlý cards 2..N in group order by code, precisluj(line, mapa) moves „číslo N“ with them;
kontrola(p) -> [(kod, line index, oprava)]:
F-ZPUSOB-PORADI (numbers run Začni hned → Malý → Velký → Odložit), V1 for the rows the main way needs,
F-ZPUSOB-OSOBNI (warning: reasons that never touch „Můj start“), F-ZPUSOB-BODY for 2 cards with the same reasons (H14) or a
`Skupina` reason that tells the scoring rule: the page prints it after „Tady začneš nejlíp:“ or „Tvoje volba:“.
"""
import re

from radky import nadpis
from rychly_zapis import R, radky, spoj
from zpusoby import SKUPINY, _cteni

KLICE = ("poptavka", "vyhoda", "rychlost", "uceni", "vydelek", "ai")
SLOVA = (("poptávka", "dopyt"), ("výhoda",), ("rychlost", "rýchlosť"), ("učení", "učenie"), ("výdělek", "zárobok"),
         ("AI",))
_DUVOD = r"[^()]*(?:\([^()]*\)[^()]*)*"
BEZ_DUVODU = ("rychlost", "ai")  # the reason is in „První peníze“ and „Co udělá AI“; older plans have it here too
BODY_RE = re.compile(r"^%s\.?$" % ", ".join(
    r"(?:%s) (?P<%s>[1-5])(?: \((?P<%s_d>%s)\))%s" % ("|".join(s), k, k, _DUVOD, "?" if k in BEZ_DUVODU else "")
    for k, s in zip(KLICE, SLOVA)))
PORADI = ("zacni", "maly", "velky", "odlozit")  # report/pole.py POLE order: the cards are numbered in it
PREHLED = {"zacni": "Začni hned (pro tebe snadné, vyšší cena)", "velky": "Velký projekt (pro tebe náročné, vyšší cena)",
           "maly": "Malý přivýdělek (pro tebe snadné, nižší cena)", "odlozit": "Odložit (pro tebe náročné, nižší cena)"}
KARTA = re.compile(r"^####[ \t]+(\d+)\.")
ROW = re.compile(r"^[-*][ \t]+\*\*(Body|Skupina):\*\*[ \t]*(.*)$")
SKUP = re.compile(r"^(%s), protože (.+?)\.?$" % "|".join(SKUPINY.values()))
SKUP_RADEK = re.compile(r"^[ \t]*(?:[-*•◦][ \t]+)?(?:\*\*)?(?:%s)\b[^:]*:" % "|".join(SKUPINY.values()))  # any bullet or bold
HLAVNI_RADKY = ("Čím to uděláš nejsnáz", "Druh výdělku")  # only the main way's reach the page and the money count
MAX_SLOV, MIN_SLOVA = 14, 4
BODOVANI = re.compile(r"\b(?:čtvrtin|štvrtin|třetin|tretin|polovin|cel[ýé]|(?:ne)?(?:pokry|spln))\w*[^,.]*\bc(?:íl|ieľ|ieľa)", re.I)
BODY_VADA = ("U čísla %d je v důvodu pravidlo bodování („%s“): přepiš v „Body“ důvody u „učení“ a „výhoda“ na to, co je pro "
             "mě snadné a co už mám, třeba koho znám.")
OSOBNI = "Důvody v „Body“ u čísla %d %s: piš je z mých odpovědí v „Můj start“ (co umím, koho znám, kolik mám času)."


def body(v):
    m = BODY_RE.match((v or "").strip())
    if not m or any(not (x.strip() if x is not None else k in BEZ_DUVODU) for k in KLICE for x in [m[k + "_d"]]):
        return None
    return {k: (int(m[k]), (m[k + "_d"] or "").strip()) for k in KLICE}


def pole_z_bodu(uceni, vydelek):
    """The group the learning and earnings scores give (plan 2026-12-02 §4c rule 5)."""
    if uceni >= 4:
        return "zacni" if vydelek >= 3 else "maly"
    return "velky" if vydelek >= 3 else "odlozit"


def skupina(b):
    return pole_z_bodu(b["uceni"][0], b["vydelek"][0])


def _konec(lines, i):
    j = i + 1
    while j < len(lines) and not (nadpis(lines[j]) and nadpis(lines[j])[0] <= 4):
        j += 1
    return j


def _duvod(b):
    """How easy it is to learn and what he already has (put off: only what is hard), never a sentence cut in the middle."""
    u, v = b["uceni"][1], b["vyhoda"][1]
    if skupina(b) == "odlozit":
        v = u
    fit = next((x for x in (u if u == v else "%s a %s" % (u, v), u, v) if len(x.split()) <= MAX_SLOV), None)
    return fit or " ".join(re.split(r",[ \t]", u)[0].split()[:MAX_SLOV])


def prepis(text):
    """`text` (the K01-P07 chunk) with each card's `Skupina` and the Přehled written from `Body`."""
    return spoj(prepis_radky(radky(text)))


def prepis_radky(rs):
    """prepis() on R lines (rychly_zapis.py)."""
    out, pole, vsechny, i = [], {k: [] for k in PORADI}, True, 0
    while i < len(rs):
        m = KARTA.match(rs[i].line)
        if not m:
            out.append(rs[i])
            i += 1
            continue
        j = _konec([r.line for r in rs], i)
        card = rs[i:j]
        rows = {r[1]: (k, r[2]) for k, r in ((k, ROW.match(x.line)) for k, x in enumerate(card)) if r}
        b = body(rows["Body"][1]) if "Body" in rows else None
        if b is None:
            vsechny = False
        else:
            k = skupina(b)
            pole[k].append(int(m.group(1)))
            old = SKUP.match(rows["Skupina"][1]) if "Skupina" in rows else None
            proc = old.group(2) if old and old.group(1) == SKUPINY[k] and len(old.group(2).split()) <= MAX_SLOV \
                and not BODOVANI.search(old.group(2)) else _duvod(b)
            at, src = rows["Body"][0], card[rows["Body"][0]].src
            row = R("- **Skupina:** %s, protože %s." % (SKUPINY[k], proc), src)
            if "Skupina" in rows:
                card[rows["Skupina"][0]] = row
            else:
                card.insert(at, row)
        out += card
        i = j
    return _prehled(out, pole) if vsechny and any(pole.values()) else out


CISLO_REF = re.compile(r"(?<!\w)((?:[Čč]ísl|[Kk]art)[^\W\d]*[ \t]+)(\d{1,2})(?!\d)(?![ \t]*(?:až|-|–))")


def serad(rs):
    """(rs with cards 2..N sorted by group (PORADI), inside a group in the model's order, and renumbered;
    {old number: new number}). Card 1 stays: only its clash is left to kontrola(). Unchanged, {} when any card's Body
    does not parse or the cards are not 1..N in one run."""
    starts = [i for i, r in enumerate(rs) if KARTA.match(r.line)]
    lines = [r.line for r in rs]
    spans = [(a, _konec(lines, a)) for a in starts]
    if len(spans) < 3 or [int(KARTA.match(rs[a].line).group(1)) for a, _ in spans] != list(range(1, len(spans) + 1)) \
            or any(b != a2 for (_, b), (a2, _) in zip(spans, spans[1:])):
        return rs, {}
    karty = []
    for n, (a, b) in enumerate(spans, 1):
        rows = [m.group(2) for r in rs[a:b] if (m := ROW.match(r.line)) and m.group(1) == "Body"]
        bd = body(rows[0]) if rows else None
        if bd is None:
            return rs, {}
        karty.append((n, PORADI.index(skupina(bd)), rs[a:b]))
    nove = karty[:1] + sorted(karty[1:], key=lambda c: c[1])  # a sum sort would move linked cards out of 1–3
    if [c[0] for c in nove] == list(range(1, len(nove) + 1)):
        return rs, {}
    out, mapa = [], {}
    for new, (old, _, card) in enumerate(nove, 1):
        mapa[old] = new
        while len(card) > 1 and not card[-1].line.strip():
            card = card[:-1]
        head = R(re.sub(r"^(####[ \t]+)\d+", r"\g<1>%d" % new, card[0].line), card[0].src)
        out += [head] + card[1:] + [R("", card[-1].src)]
    tail = rs[spans[-1][1]:]
    return rs[:starts[0]] + out + tail, mapa


def precisluj(line, mapa):
    """`line` with every „číslo/karta N“ pointing to card N moved to its new number."""
    return CISLO_REF.sub(lambda m: m.group(1) + str(mapa.get(int(m.group(2)), int(m.group(2)))), line)


def _prehled(rs, pole):
    """`### Přehled` with its 4 group lines written again from the computed numbers; a missing part goes before way 1."""
    new = ["- **%s:** %s" % (PREHLED[k], ", ".join(map(str, pole[k])) or "žádné") for k in PREHLED]
    a = next((i for i, r in enumerate(rs) if nadpis(r.line) and nadpis(r.line)[0] == 3
              and nadpis(r.line)[1].endswith("Přehled")), None)
    if a is None:
        at = next(i for i, r in enumerate(rs) if KARTA.match(r.line))
        src = rs[at].src
        return rs[:at] + [R(x, src) for x in ["### Přehled", ""] + new + [""]] + rs[at:]
    b = next((i for i in range(a + 1, len(rs)) if nadpis(rs[i].line)), len(rs))
    rest = [r for r in rs[a + 1:b] if not SKUP_RADEK.match(r.line)]
    while rest and not rest[0].line.strip():
        rest = rest[1:]
    return rs[:a + 1] + [R(x, rs[a].src) for x in [""] + new + [""]] + rest + rs[b:]


def _kmen(w):
    return w.casefold()[:5]


def _slova(text):
    return {_kmen(w) for w in re.findall(r"\w+", text or "") if len(w) >= MIN_SLOVA and not w.isdigit()}


def kontrola(p):
    """PORADI, the rows of the main way, and the personal-reason warning (OSOBNI) of 1 Rychlý plan."""
    found = _cteni(p)
    if not found or found[0]["stara"]:
        return []
    d, karty = found
    out, poradi, seen = [], [], {}
    span = p.chunk("muj-start")
    start = _slova("\n".join(p.lines[span[0]:span[1]])) if span else set()
    for n, _, hi, rows, _ in sorted(karty, key=lambda c: c[0]):
        b = body(rows["Body"][1]) if "Body" in rows else None
        if b:
            poradi.append((n, hi, skupina(b)))
        if n == (d["hlavni"] or 1):
            out += [("V1", hi, "U čísla %d přidej řádek „- **%s:** …“: hlavní způsob ho má." % (n, lab))
                    for lab in HLAVNI_RADKY if lab not in rows]
        proc = SKUP.match(rows["Skupina"][1]) if "Skupina" in rows else None
        if proc and BODOVANI.search(proc.group(2)):
            out.append(("F-ZPUSOB-BODY", rows["Skupina"][0], BODY_VADA % (n, proc.group(2))))
        if not b:
            continue
        duvody = tuple(x[1].casefold() for x in b.values())
        if start and not _slova(" ".join(duvody)) & start:
            out.append(("F-ZPUSOB-OSOBNI", rows["Body"][0], OSOBNI % (n, "nemají nic z mých odpovědí")))
        elif duvody in seen:
            out.append(("F-ZPUSOB-BODY", rows["Body"][0], OSOBNI % (n, "jsou stejné jako u čísla %d" % seen[duvody])))
        seen.setdefault(duvody, n)
    tail = [PORADI.index(k) for _, _, k in poradi[1:]]
    serazeno = len(poradi) == len(karty) >= 3 and tail == sorted(tail)  # serad() ran: only card 1 can clash
    for (n0, _, k0), (n, hi, k) in zip(poradi, poradi[1:]):
        if PORADI.index(k) >= PORADI.index(k0):
            continue
        if n0 == 1 and serazeno:
            out.append(("F-ZPUSOB-PORADI", hi, "Číslo 1 („%s“) je ve slabší skupině než číslo 2 („%s“): na místo 1 "
                        "dej kartu ze skupiny „%s“, pořadí ostatních i „Moje doporučení“ srovná kód."
                        % (SKUPINY[k0], SKUPINY[k], SKUPINY[k])))
        else:
            out.append(("F-ZPUSOB-PORADI", hi, "Čísla 1 až 10 jdou po skupinách: nejdřív „%s“, pak „%s“, „%s“ a „%s“. "
                        "Číslo %d („%s“) je za číslem %d („%s“): přečísluj karty a stejně i „Moje doporučení“ a „Jak "
                        "budu vydělávat“; přehled napíše kód." % (*(SKUPINY[x] for x in PORADI), n, SKUPINY[k], n0,
                                                                  SKUPINY[k0])))
        break
    return out
