"""Rychlý capacity (hormozi-nabidka.md, part 6; plan 2026-12-07 „Capacity door“), the 1 door of writer and checker.

kapacita(p, letter) -> Kapacita(k, dny, hodiny, tydnu, lhuta, tydne) | None: k = clients of the obor that fit into 2/3 of
the weekly hours × the weeks to the deadline of its 💬 offer (1/3 is for finding clients), H hours each; dny = the first
LADDER deadline 1 client fits into, None above 90 days. None when nothing is checked: no weekly hours, way 1 sells a
product, no readable H or deadline. H = the setup number of the 💰 row „Hodiny na 1 klienta“ (hodiny.hodiny_kusu, the
calculator's own reader), else its monthly or only number; an old plan without the row names H in „Omezení“.
kontrola(p) -> [(kod, line index, oprava)]: what is left, always on rychly-nabidky lines. hodiny(p, letter) -> the 💰
row's value, which rychly-start copies into „Hodiny na 1 kus“. The writer is rychly_kapacita_zapis.prepis.
"""
import math
import re
from collections import namedtuple
from fractions import Fraction

from hodiny import cislo as _cislo, hodiny_kusu
from pocet import PRACE, _tvar, f
from radky import nadpis
import rychly_cena
from stop import KOD_KAPACITA as KOD, OBOR

Kapacita = namedtuple("Kapacita", "k dny hodiny tydnu lhuta tydne")
RADEK = "Hodiny na 1 klienta"
PODIL = Fraction(2, 3)
LADDER = (3, 5, 7, 10, 14, 21, 30, 45, 60, 90)
TYDNU = {"d": Fraction(1, 7), "t": Fraction(1), "m": Fraction(43, 10)}  # rychly.md: 4,3 weeks a month
LIMIT = re.compile(r"^((?:>[ \t]*)?(?:-[ \t]+)?(?:⏳[ \t]*)?\*\*(?:Omezení|Obmedzenie):\*\*[ \t]*)(.*)$")
HODINY = re.compile(r"^(?:>[ \t]*)?(?:-[ \t]+)?\*\*%s:\*\*[ \t]*(.*)$" % RADEK)
NABIDKA = re.compile(r"\*\*(?:Nabídka|Ponuka)(?: a garance| a garancia)?:\*\*[ \t]*(.*)$")
LHUTA = re.compile(r"\b(?P<p>do|za|během|počas)[ \t]+(?P<n>\d+)[ \t]+(?:pracovn\w*[ \t]+)?"
                   r"(?P<j>(?:dn|týd|týž|měsíc|mesiac)\w*|(?:den|deň)(?!\w))", re.I)
FIRMY = re.compile(r"(?:\b(?:první|prvních|prvním|prvé|prví|prvých|prvým|jen|pouze|nejvýš|nejvýše|nanejvýš|maximálně|"
                   r"maximálne|len|najviac|beru|beriem|vezmu)|\bmax\.)[ \t]+(\d+)\b"
                   r"(?![ \t]*(?:hod|dn|dní|týd|týž|měs|mes|%))", re.I)
HODIN = re.compile(r"(\d+(?:,\d+)?)[ \t]?(?:hodin[auy]?|hodín|hod\.)(?![ \t]*(?:týdn|týžd|denn|měsíč|mesač))")
BEZ_NASTAVENI = re.compile(r"\D*nastaven", re.I)  # a setup word before any number: the setup hours are unknown
STARTU = "Kolik hodin týdně budeš svému byznysu věnovat"
HODIN_TVAR = {"cs": ("hodinu", "hodiny", "hodin"), "sk": ("hodinu", "hodiny", "hodín")}
OPRAVA = ("Obor %s: %s × %s = %s práce, ale %s máš na ni jen 2/3 z %s hodin týdně, asi %s (třetina je na hledání "
          "klientů). %s Hodiny nesnižuj, jen aby to vyšlo.")
MENE = "V kroku rychly-nabidky dej v „Omezení“ počet nejvýš %d, nebo zmenši výsledek nabídky."
DELSI = "V kroku rychly-nabidky prodluž lhůtu v nabídce aspoň na %d %s, nebo zmenši výsledek nabídky."
MENSI = ("Obor %s: 1 klient zabere %s, ale ani za 90 dní se to do 2/3 z %s hodin týdně nevejde (třetina je na hledání "
         "klientů). V kroku rychly-nabidky zmenši výsledek nabídky, aby 1 klient zabral nejvýš %s. Hodiny nesnižuj, jen aby "
         "to vyšlo.")
CHYBI_H = ("Obor %s: v bloku 💰 chybí řádek „- **%s:** nastavení <N>, měsíčně <M>, odhad, protože <důvod>“ (u zakázky "
           "„<N>, odhad, protože <důvod>“). N jsou hodiny práce do výsledku z nabídky i s garancí." % ("%s", RADEK))
NECTU_H = ("Obor %s: v řádku „%s“ nenajdu počet hodin. Napiš ho takhle: „nastavení <N>, měsíčně <M>, odhad, protože "
           "<důvod>“, u zakázky „<N>, odhad, protože <důvod>“. N a M jsou čísla hodin." % ("%s", RADEK))
CHYBI_L = "Obor %s: v nabídce 💬 chybí lhůta s číslem, třeba „do 14 dnů“. Podle ní počítám, kolik klientů stihneš."
CHYBI_P = "Obor %s: v „Omezení“ chybí počet klientů, třeba „Beru jen 2 …“. Podle něj počítám, jestli to stihneš."


def _h(x, lang="cs"):
    """After „zabere“: „1 hodinu“, „4 hodiny“, „13 hodin“ (SK „13 hodín“), „2,5 hodiny“."""
    return "%s %s" % (f(x), _tvar(x, HODIN_TVAR[lang]) if x == int(x) else "hodiny")


def _fraze(m):
    """The deadline as it stands mid-sentence: „Během 2 týdnů“ -> „během 2 týdnů“."""
    return m.group(0)[0].lower() + m.group(0)[1:]


def _tydne(p):
    _, v = p.row(p.part("Můj start"), STARTU)
    return rychly_cena.hodiny(v) if v else None


def _prace(p):
    """False only when way 1's „Druh výdělku“ reads as a kind with no work per client (a product)."""
    _, v = p.row(p.part("Jak budu vydělávat"), "Druh výdělku")
    parts = [x.strip().rstrip(".") for x in (v or "").split("·")]
    return len(parts) != 3 or parts[1] in PRACE


def _obory(p):
    """{letter: {lhuta, hodiny, hlava, karta, omezeni, z_radku}} of chunk rychly-nabidky: line indexes, karta = the first
    🏆 card's [start, end)."""
    span, out, letter, karta = p.chunk("rychly-nabidky"), {}, None, None
    for i in range(*span) if span else ():
        line, m = p.lines[i], OBOR.match(p.lines[i])
        if nadpis(line):
            letter, karta = m.group(1) if m else letter, None
        if m:
            o = out.setdefault(letter, {"lhuta": None, "hodiny": None, "hlava": None, "karta": None, "omezeni": [],
                                         "z_radku": False})
            if "🏆" in line and o["karta"] is None:
                karta = o["karta"] = [i, i + 1]
            o["hlava"] = i if "💰" in line and o["hlava"] is None else o["hlava"]
        elif karta:
            karta[1] = i + 1
        if letter is None:
            continue
        o = out[letter]
        n, lim, hod = NABIDKA.search(line), LIMIT.match(line), HODINY.match(line)
        o["lhuta"] = i if n and o["lhuta"] is None else o["lhuta"]
        o["omezeni"] += [i] if lim else []
        if hod and not o["z_radku"]:
            o["hodiny"], o["z_radku"] = i, True
        elif lim and o["hodiny"] is None and HODIN.search(lim.group(2)):
            o["hodiny"] = i
    return out


def _lhuta(p, o):
    """(weeks, match) of the first deadline in the 💬 offer, or None."""
    m = LHUTA.search(NABIDKA.search(p.lines[o["lhuta"]]).group(1)) if o["lhuta"] is not None else None
    return (int(m["n"]) * TYDNU[m["j"][0].lower()], m) if m else None


def _hodin(p, o):
    """H of the obor, None when its row names no number this check can use."""
    if o["hodiny"] is None:
        return None
    if not o["z_radku"]:
        return _cislo(HODIN.search(LIMIT.match(p.lines[o["hodiny"]]).group(2)).group(1))
    v = HODINY.match(p.lines[o["hodiny"]]).group(1)
    h = hodiny_kusu(v)
    return None if not h else h[0] if h[0] is not None else None if BEZ_NASTAVENI.match(v) else h[1]


def _firmy(p, o):
    m = FIRMY.search(LIMIT.match(p.lines[o["omezeni"][0]]).group(2)) if o["omezeni"] else None
    return int(m.group(1)) if m else None


def kapacita(p, letter):
    tydne, o = _tydne(p), _obory(p).get(letter)
    if not tydne or not o or not _prace(p):
        return None
    hodiny, lhuta = _hodin(p, o), _lhuta(p, o)
    if not hodiny or not lhuta:
        return None
    za_tyden = PODIL * tydne
    dny = next((d for d in LADDER if d >= math.ceil(hodiny / za_tyden * 7)), None)
    return Kapacita(int(za_tyden * lhuta[0] // hodiny), dny, hodiny, lhuta[0], lhuta[1], tydne)


def hodiny(p, letter):
    o = _obory(p).get(letter)
    return HODINY.match(p.lines[o["hodiny"]]).group(1).strip() if o and o["z_radku"] else None


def kontrola(p):
    if not _tydne(p) or not _prace(p):
        return []
    out = []
    for L, o in sorted(_obory(p).items()):
        x, n = kapacita(p, L), _firmy(p, o)
        if o["hodiny"] is None and o["hlava"] is not None:
            out.append((KOD, o["hlava"], CHYBI_H % L))
        elif o["hodiny"] is not None and _hodin(p, o) is None:
            out.append((KOD, o["hodiny"], NECTU_H % L))
        elif o["hodiny"] is not None and o["karta"] and _lhuta(p, o) is None:
            out.append((KOD, o["karta"][0] if o["lhuta"] is None else o["lhuta"], CHYBI_L % L))
        elif o["omezeni"] and n is None:
            out.append((KOD, o["omezeni"][0], CHYBI_P % L))
        if x and x.k == 0 and x.dny is None:
            out.append((KOD, o["hodiny"], MENSI % (L, _h(x.hodiny), f(x.tydne), _h(int(PODIL * x.tydne * 90 / 7)))))
        elif x and o["omezeni"] and n and n > x.k:
            out.append((KOD, o["hodiny"], OPRAVA % (
                L, n, _h(x.hodiny), _h(x.hodiny * n), _fraze(x.lhuta), f(x.tydne), _h(int(PODIL * x.tydne * x.tydnu)),
                MENE % x.k if x.k else DELSI % (x.dny, _tvar(x.dny, ("den", "dny", "dnů"))))))
    return out
