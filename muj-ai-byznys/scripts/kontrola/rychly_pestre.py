"""Rychlý variety and limits (plan 2026-12-02 H7, H8, H10, H11): kontrola(p) -> [(kod, line index, oprava)].

The 10 ways have 3 kinds of buyer and 3 ways of payment, the 3 obory are 3 buyers, every obor mixes a network with a
portal, nothing clearly breaks „Co dělat nechceš“, and an offer names no calendar date. nechci(lines) -> the person's own
words, which krok_vety.py prints back after K01-P07.
"""
import re

import mista as _mista
from cteni import DATE
from pocet import MESICE, MESICE_2, MESICE_SK, V_MESICI
from radky import nadpis
from cena_cteni import PRIKLAD
from zpusoby import _cteni

OBOR = re.compile(r"^(?:\S+[ \t]+)?Obor[ \t]+([A-Z]),[ \t]*(.+?)[ \t]*$")
NECHCI = re.compile(r"\*\*Co (?:dělat nechceš|robiť nechceš)\??:?\*\*[ \t]*(.+)$")
# The 2 clear words of H8: (the person refuses it, the plan asks for it, what stands before a harmless use).
JASNE = ((re.compile(r"\bvol(?:at|ať|ám|ání|anie)|telefon", re.I),
          re.compile(r"\b(?:zavol\w+|voláš|bude\w* vola[tť]|telefonuj\w*) [^.,]{0,25}(?:ciz|neznám|cudz|firmám)|\bobvol\w+|"
                     r"\bstuden\w+ (?:hovor|telefon)", re.I), "volat cizím lidem"),
         (re.compile(r"natáč|natoč|nakrúc|na video", re.I),
          re.compile(r"\b(?:natočíš|natoč|natáčíš|nakrútiš|nakrúcaš|bude\w* (?:natáčet|natáčať|nakrúcať))\b"
                     r"(?![^.,]{0,30}(?:obrazovk|\bAI\b))", re.I), "natáčet se"))
DELA = re.compile(r"\*\*(?:Co uděláš ty|Konkrétně|Co budeš dělat)[^*]*\*\*[ \t]*(.*)$")
SITE = ("instagram", "linkedin", "facebook", "tiktok", "youtube")
PORTALY = ("portal", "adresar", "trziste")
VYNECH = {"sociální síť": re.compile(r"sociální sít\w* (?:vynechávám|sem nepatří), protože|sociáln\w+ siet\w* vynechávam, pretože", re.I),
          "portál nebo adresář": re.compile(r"portály? (?:vynechávám|sem nepatří), protože|portál\w* vynechávam, pretože", re.I)}
DATUM = re.compile(r"(?<![\d.])\d{1,2}\. ?(?:1[0-2]|[1-9])\.(?!\d)|\b(?:%s)\b" % "|".join(
    sorted({*MESICE, *MESICE_2, *MESICE_SK, *V_MESICI}, key=len, reverse=True)), re.I)
DRUHU = 3
SPOJKY = ("a", "i", "aj", "či")
PROBLEM_SLOV = (8, 28)
NEJVIC = 6  # ways with the same payment


def nechci(lines):
    return next((m.group(1).strip() for m in map(NECHCI.search, lines) if m), "")


def problem(n, hi, rows):
    """The card's „Pro koho“ and „Hlavní problém“ (owner 2026-12-02: each way says which concrete problem it solves)."""
    val = lambda x: rows.get(("pod", x)) or rows.get(x)  # noqa: E731  the script moves both under „Jak získáš zákazníky“
    out = [("F-ZPUSOB-PROBLEM", hi, "U čísla %d přidej řádek „- **%s:** …“." % (n, x))
           for x in ("Pro koho", "Hlavní problém") if not val(x)]
    i, v = val("Hlavní problém") or (hi, "")
    if v and not PROBLEM_SLOV[0] <= len(v.split()) <= PROBLEM_SLOV[1]:
        out.append(("F-ZPUSOB-PROBLEM", i, "„Hlavní problém“ u čísla %d piš v %d až %d slovech: co přesně toho kupce dnes "
                    "trápí a co ho to stojí (čas, peníze, nervy). Teď jich je %d." % (n, *PROBLEM_SLOV, len(v.split()))))
    return out


def _hlava(s):
    """The noun a buyer's name stands on: its first word that is no adjective, by its 5 first letters."""
    words = re.findall(r"[^\W\d_]+", s.casefold())
    return next((w for w in words if not re.search(r"(?:[ýáéí]|ých|ých|ým|ého|ích)$", w)), words[0] if words else "")[:5]


def _druh(s):
    """The kind of buyer a „Pro koho“ row names. Unlike _hlava it knows nouns in „-é“ (lidé, majitelé, pedagogové v …): an
    adjective has its noun, or „a“ and another adjective, right behind it."""
    tokens = re.findall(r"[^\W\d_]+|[,.;(]", s.casefold())
    for w, dal in zip(tokens, tokens[1:] + ["."]):
        if len(w) < 3:
            continue
        if re.search(r"(?:telé|[lľ][iu]d[ée])$", w) or not re.search(r"(?:[ýáéí]|ých|ým|ého|ích)$", w) or (
                len(dal) < 3 and dal not in SPOJKY):
            return w[:5]
    return tokens[0][:5] if tokens else ""


def _zpusoby(p):
    found = _cteni(p)
    if not found or found[0]["stara"] or len(found[1]) < 8:
        return []
    karty, out = found[1], []
    kdo = [x[1] for c in karty for x in [c[3].get(("pod", "Pro koho")) or c[3].get("Pro koho")] if x and x[1]]
    kupci = {_druh(x) for x in kdo}
    za = [m["za"] for c in karty for m in [PRIKLAD.match(c[3].get("Příklad", (0, ""))[1])] if m]
    if len(kdo) >= 8 and len(kupci) < DRUHU:
        out.append(("F-RYCHLY-RUZNE", karty[-1][2], "10 způsobů potřebuje aspoň 3 druhy kupců („Pro koho“), teď %s %d: vyměň "
                    "nejslabší karty za způsoby pro někoho jiného, u prodeje lidem třeba workshop, lekce, "
                    "členství nebo práce přes agenturu či platformu." % ("je" if len(kupci) == 1 else "jsou", len(kupci))))
    if za and (len(set(za)) < DRUHU or max(map(za.count, za)) > NEJVIC):
        out.append(("F-RYCHLY-RUZNE", karty[-1][2], "10 způsobů potřebuje aspoň 3 způsoby placení (za měsíc, za zakázku, za kus) a "
                    "jeden nejvýš %d×, teď: %s. Vyměň nejslabší karty, třeba za členství, lekci nebo workshop." % (
                        NEJVIC, ", ".join("%s %d×" % (x, za.count(x)) for x in dict.fromkeys(za)))))
    return out


def _obory(p, span):
    hlavy = [(i, _hlava(m.group(2))) for i in range(*span) for h in [nadpis(p.lines[i])] if h and h[0] == 3
             for m in [OBOR.match(h[1])] if m]
    return [("F-RYCHLY-OBORY", i, "3 obory jsou 3 různí kupci: obor „%s“ má stejného kupce jako jiný, vyber jiného." %
             nadpis(p.lines[i])[1]) for k, (i, x) in enumerate(hlavy) if x in [y for _, y in hlavy[:k]]]


def _mista_kontrola(p):
    d = _mista.mista(p)
    if not d or not d["rychly"]:
        return []
    out, kde = [], {}
    for o in d["obory"]:
        text = " ".join(p.lines[m["line"]] for m in o["mista"])
        for co, typy in (("sociální síť", SITE), ("portál nebo adresář", PORTALY)):
            if o["mista"] and not any(m["typ"] in typy for m in o["mista"]) and not VYNECH[co].search(text):
                out.append(("F-MISTA", o["line"], "Oboru %s chybí %s (%s): přidej místo, kde jeho kupci jsou. Když tam opravdu "
                            "nejsou, napiš do řádku jiného místa „%s, protože …“." % (
                                o["letter"], co, " | ".join(typy), "sociální sítě vynechávám" if typy is SITE else
                                "portály vynechávám")))
        out += [("F-MISTA", m["line"], "U sítě napiš i to, co přesně zadat do hledání, v uvozovkách: „…“, nebo #značku.")
                for m in o["mista"] if m["typ"] in SITE and not re.search(r"„[^“]+“|#\w", p.lines[m["line"]])]
        for m in o["mista"]:
            kde.setdefault(re.sub(r"\W+", " ", m["nazev"].casefold()).strip(), {})[o["letter"]] = m["line"]
    return out + [("F-MISTA", max(x.values()), "Stejné místo je ve všech 3 oborech: tady dej jiné, kde jsou hlavně kupci "
                   "tohohle oboru.") for x in kde.values() if len(x) >= 3]


def _nechci(p):
    chce = nechci(p.lines)
    rules = [(bad, slova) for word, bad, slova in JASNE if word.search(chce)]
    d = _mista.mista(p) if rules else None
    text = {m["line"]: m["co"] for o in (d["obory"] if d else ()) for m in o["mista"]}
    tyden = False
    for i, line in enumerate(p.lines if rules else ()):
        m = DELA.search(line)
        tyden = "**Týden 1" in line or (tyden and line.startswith((" ", "\t")))
        text.update({i: m.group(1)} if m else {i: line} if tyden else {})
    return [("F-RYCHLY-NECHCI", i, "Člověk nechce %s: tenhle úkol nahraď jiným, nebo vyměň celý způsob." % slova)
            for i, x in sorted(text.items()) for bad, slova in rules if bad.search(x)]


def _data(p, span):
    """Calendar dates in the offer's own words: the 🏆 card, „Omezení“ and the sentences copied from them."""
    out = []
    for i in range(*span):
        m = re.match(r"(?:> |⏳ |- \*\*Omezení:)", p.lines[i])
        if m and (DATE.search(p.lines[i]) or DATUM.search(p.lines[i])):
            out.append(("F-RYCHLY-DATUM", i, "Nabídka je bez data: místo dne a měsíce napiš počet, třeba „prvních 10 kupujících“."))
    return out


def kontrola(p):
    span = p.chunk("rychly-nabidky")
    return _zpusoby(p) + _nechci(p) + (_obory(p, span) + _mista_kontrola(p) + _data(p, span) if span else [])
