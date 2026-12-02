"""Prehled fact rules (fakta.py): „📋 Můj plán na 1 pohled“ copies other parts word for word (F-PREHLED) and its tiles
come from 1 named source row each (F-DLAZDICE). The tile table is a code table until the manifest has source-row keys
(ARCH-5).
"""
from cast import PREHLED
from cteni import CISLA, MESIC, MONEY, _first_step, _last, _money
from karty import HLAVNI

# Tile -> (source part, source row) per casti.md „📋 Můj plán na 1 pohled“: a row label, 1 = the part's 1st row,
# MESIC = the month sub-row where the goal is met. An unknown tile is checked against every part.
TILES = {"Cíl": (CISLA, "Cíl měsíčně"), "Čas": (CISLA, "Kolik klientů zvládnu"), "Cena": ("Moje ceny", 1),
         "K cíli": (CISLA, MESIC)}


def _prehled(p, chunks, out):
    span = p.chunk(PREHLED)
    rows = {lab: (i, v) for i, _, lab, v in p.rows(span)}
    head = span[0] + 1 if span[0] + 1 < span[1] else span[0]
    for need in ("Plán v 1 větě", "První krok"):
        if need not in rows:
            out.append(("F-PREHLED", head, "Přidej řádek „%s“ do části „📋 Můj plán na 1 pohled“." % need, ()))
    if "Plán v 1 větě" in rows:
        i, v = rows["Plán v 1 větě"]
        rest = "\n".join(l for k, l in enumerate(p.lines) if p.at.get(k) != PREHLED)
        for m in MONEY.finditer(v):
            if m.group(0) not in rest:
                out.append(("F-PREHLED", i, "Částka %s v plánu není: dej do věty jen částky z uložených částí."
                            % m.group(0), ()))
    if "První krok" in rows:
        src, step = _first_step(p)
        i, v = rows["První krok"]
        if step and v.rstrip(".") != step.rstrip("."):
            out.append(("F-PREHLED", i, "„První krok“ zkopíruj slovo od slova z 1. úkolu Týdne 1: „%s“" % step,
                        (p.at.get(src),)))
    stav = next((l for l in p.lines if l.startswith("**Stav:**")), "")
    named = {lab[len(HLAVNI):] for lab in rows if lab.startswith(HLAVNI)}
    for c in chunks:
        for name in c.get("makes", []) if c["id"] in p.pos else []:
            if name in stav and name not in named:
                named.add(name)
                out.append(("F-PREHLED", head, "Chybí řádek „%s%s“ s hlavní větou té části." % (HLAVNI, name), ()))
    main = p.main_letter()
    for lab, (i, v) in rows.items():
        if lab.startswith(HLAVNI):
            name = lab[len(HLAVNI):]
            src = p.part(name)
            own = [k for k, x in p.lettered(src) if main is None or x in (None, main)]
            if src is None or not any(v.rstrip(".") in p.lines[k] for k in own):
                out.append(("F-PREHLED", i, "Zkopíruj větu slovo od slova z 1 řádku části „%s“%s." % (
                    name, " pro hlavní obor %s" % main if main else ""), (p.at.get(src[0]),) if src else ()))
    _dlazdice(p, rows, head, out)


def _zdroj(p, src, row):
    """(line index or None, what) of the 1 source row of a tile in part span `src`."""
    if row == 1:
        first = p.rows(src)
        return (first[0][0] if first else None), "1. řádku"
    if row == MESIC:
        goal = _money(p.row(src, "Cíl měsíčně")[1] or "")[0]
        months = p.months(src)
        met = [i for i, v in months if goal and _last(v) >= goal]
        return (met[0] if met else months[-1][0] if months else None), "podřádku měsíce, kdy cíl vyjde"
    return p.row(src, row)[0], "řádku „%s“" % row


def _dlazdice(p, rows, head, out):
    tiles = {lab[:-len(" na 1 pohled")]: iv for lab, iv in rows.items() if lab.endswith(" na 1 pohled")}
    for name in TILES:
        if name not in tiles:
            out.append(("F-DLAZDICE", head, "Přidej řádek „%s na 1 pohled: číslo · slova“." % name, ()))
    for name, (i, v) in tiles.items():
        sides = v.rstrip(".").split(" · ")
        if len(sides) != 2 or not sides[0][:1].isdigit():
            out.append(("F-DLAZDICE", i, "Napiš dlaždici jako „číslo · slova“, obojí z 1 uložené části.", ()))
            continue
        part, row = TILES.get(name, (None, None))
        src = p.part(part) if part else None
        if src:
            at, what = _zdroj(p, src, row)
            hay, where = (p.lines[at] if at is not None else ""), "%s části „%s“" % (what, part)
        else:
            at, hay = None, "\n".join(l for k, l in enumerate(p.lines) if p.at.get(k) != PREHLED)
            where = "části „%s“" % part if part else "plánu"
        for side in sides:
            if side not in hay:
                out.append(("F-DLAZDICE", i, "„%s“ zkopíruj slovo od slova z %s." % (side, where),
                            (p.at.get(at if at is not None else src[0]),) if src else ()))
    goal, reach = (_money(tiles[k][1])[0] if k in tiles else None for k in ("Cíl", "K cíli"))
    if goal and reach is not None and reach < goal:
        fix = "„K cíli“ je menší než „Cíl“: dej tam součet, který cíl splní."
        out.append(("F-DLAZDICE", tiles["K cíli"][0], fix, ()))
