"""The K01-P07 card's text rows for zpusoby.py's `radky` (both pages and the check).

pridej(p, rows, k, ind, lab, v, end) files 1 card row as (line index, value): a top row under its label, a „Jak
získáš zákazníky a peníze“ sub-row (POD) under („pod“, label), the benefit lines under („◦“,) as (its line, [(line index,
line)]), repeated top row labels under DVAKRAT as (1st repeat's line, [label]); dvakrat(rows, n) -> their findings.
pole(rows, nazev) -> {co_je, osloveni, prinos: [{titul, veta}], pro_koho, problem, plati, hotova_vec, cim, ai, ty, kind,
penize, barva} and the rows of plans before 2026-12-03: popis, prinese: [{cislo, jednotka, stitek}]. A missing row is None
or []. `hotova_vec` stays as written, „<druh> · <věc>“, kind = obrazky_druh.druh(nazev, hotova_vec); bez_formatu(v) is
the thing alone, druh_ukazky(v) its written kind (obrazky_druh.prefix, None = no known word). penize = {co, kde, jak} when
„Jak ti zaplatí“ (a sub-row in Úplný, a top row in Rychlý) has 3 parts split by „ · “, else None (`plati` stays raw). barva = the „Barva produktu“ #RRGGBB (upper case) or None.
"""
import re
import sys
from pathlib import Path

from cteni import NUM

if (_S := str(Path(__file__).resolve().parent.parent)) not in sys.path:
    sys.path.append(_S)  # scripts/: the kind door; appended so kontrola/ modules keep their names
import obrazky_druh  # noqa: E402

POD = ("Pro koho", "Hlavní problém", "Jak ti zaplatí")
DVAKRAT = ("2×",)
PRINOS_RADEK, PRINESE = "Co z toho má zákazník", "Co to přinese"  # new, old
DRUHY = tuple(obrazky_druh.DRUHY)
BARVA = re.compile(r"^(#[0-9A-Fa-f]{6})\b")
# 1 benefit line: „◦ Ušetří 2 hodiny týdně · Texty dostane hotové.“
ZISK = re.compile(r"^[ \t]*(?:[-*•][ \t]+)?◦[ \t]+(?P<titul>[^·]*[^·\s])[ \t]*·[ \t]*(?P<veta>\S.*?)[ \t]*$")
# The old line: „◦ 3 až 5 h/týden · ÚŠETŘENÝ ČAS“ or „3-5“/„3–5“ (the list dash before ◦ is optional); the unit never
# starts with a digit, dash or „až“, so „◦ 3 50 h“ or „◦ 3 -50 h“ never hides a second number from the caps.
PRINOS = re.compile(r"^[ \t]*(?:[-*•][ \t]+)?◦[ \t]+(?P<cislo>(?:%s)(?:(?: až |[ \t]*[-–][ \t]*)(?:%s))?)[ \t]*"
                    r"(?P<jednotka>(?![\d\s–-]|až\b)[^·]*?)[ \t]*·[ \t]*(?P<stitek>\S.*?)[ \t]*$" % (NUM, NUM))


def pridej(p, rows, k, ind, lab, v, end):
    if not ind and lab in rows:  # a 2nd top row of a label would be read as the 1st silently
        rows.setdefault(DVAKRAT, (k, []))[1].append(lab)
    if not ind:
        rows.setdefault(lab, (k, v))
    elif lab in POD:
        rows.setdefault(("pod", lab), (k, v))
    if not ind and lab in (PRINOS_RADEK, PRINESE):
        e = k + 1
        while e < end and p.lines[e].startswith((" ", "\t")):
            e += 1
        rows[("◦",)] = (k, [(x, p.lines[x]) for x in range(k + 1, e) if "◦" in p.lines[x]])


def prinosy(lines):
    """[{cislo, jednotka, stitek}] of the benefit lines that parse (PRINOS)."""
    return [{"cislo": m["cislo"], "jednotka": m["jednotka"], "stitek": m["stitek"]}
            for m in (PRINOS.match(line) for _, line in lines) if m]


def ukazka(rows):
    """The 2026-12-03 card rows: F-ZPUSOB-UKAZKA when „Ukázka hotové věci“ does not start with a word the kind door
    knows; F-ZPUSOB-PENIZE when a card in that format (its Ukázka has the kind) has „Jak ti zaplatí“ without 3 parts."""
    i, v = rows.get("Ukázka hotové věci", (0, None))
    if v is None:
        return []
    if not druh_ukazky(v):
        return [("F-ZPUSOB-UKAZKA", i, "Začni řádek druhem toho, co kupec uvidí první: „- **Ukázka hotové věci:** "
                 "<druh> · <1 konkrétní věc>“, druh z %s." % " | ".join(DRUHY))]
    i, v = rows.get(("pod", "Jak ti zaplatí")) or rows.get("Jak ti zaplatí") or (0, None)
    return [] if v is None or penize(v) else [(
        "F-ZPUSOB-PENIZE", i, "Piš „Jak ti zaplatí“ jako 1 větu ze 3 částí oddělených „ · “: <co prodáš> · <kde to "
        "lidi uvidí> · <jak to koupí>.")]


def dvakrat(rows, n):
    """F-ZPUSOB-RADEK for each top row label written twice or more on card n."""
    i, labs = rows.get(DVAKRAT, (0, []))
    return [("F-ZPUSOB-RADEK", i, "Řádek „%s“ je v kartě %d %d×, nech 1." % (lab, n, labs.count(lab) + 1))
            for lab in dict.fromkeys(labs)]


def druh_ukazky(v):
    return obrazky_druh.prefix(v)[0]


def bez_formatu(v):
    return obrazky_druh.prefix(v)[1] if v else v


def penize(v):
    parts = [x.strip() for x in re.split(r"[ \t]+·[ \t]+", v or "")]
    return dict(zip(("co", "kde", "jak"), parts)) if len(parts) == 3 and all(parts) else None


def pole(rows, nazev=""):
    val = lambda key: rows[key][1] if key in rows else None  # noqa: E731
    pod = lambda *labs: next((v for x in labs for v in (val(("pod", x)), val(x)) if v), None)  # noqa: E731
    novy, lines = PRINOS_RADEK in rows, val(("◦",)) or []
    return {"co_je": val("Co to je"), "osloveni": val("Oslovení"), "popis": val("Popis"),
            "prinos": [{"titul": m["titul"], "veta": m["veta"]} for m in (ZISK.match(x) for _, x in lines) if m] if novy else [],
            "prinese": [] if novy else prinosy(lines),
            "pro_koho": pod("Pro koho"), "problem": pod("Hlavní problém", "Pro koho a s jakým problémem"),
            "plati": pod("Jak ti zaplatí"), "hotova_vec": val("Ukázka hotové věci"),
            "cim": val("Čím to uděláš nejsnáz"), "ai": val("Co udělá AI"), "ty": val("Co uděláš ty"),
            "kind": obrazky_druh.druh(nazev, val("Ukázka hotové věci") or ""), "penize": penize(pod("Jak ti zaplatí")),
            "barva": (m.group(1).upper() if (m := BARVA.match(val("Barva produktu") or "")) else None)}
