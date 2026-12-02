"""Prehled fact rules (fakta.py): „📋 Můj plán na 1 pohled“ copies other parts word for word (F-PREHLED); its 4 tiles
are the calculator's (penize.py), so a plan with the input block has no written „… na 1 pohled“ rows and no date in
„Plán v 1 větě“ (the short page's cover has no dates, ruling 7).
"""
import re

import penize
from cast import PREHLED
from cteni import DATE, MONEY, _first_step

_MESIC = "|".join(sorted(set(penize.MESICE + penize.MESICE_2 + penize.V_MESICI), key=len, reverse=True))
DATUM = re.compile(r"%s|(?:\b(?:ve?|od|do|na|po|před|koncem|začátkem)\s+)?\b(?:%s)\b(?:\s+\d{4})?" % (DATE.pattern,
                                                                                                   _MESIC), re.I)
from karty import HLAVNI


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
    if penize.blok(p) and "Plán v 1 větě" in rows:
        i, v = rows["Plán v 1 větě"]
        for m in DATUM.finditer(v):
            out.append(("F-PREHLED", i, "„Plán v 1 větě“ piš bez data: smaž „%s“, měsíce ukáže stránka plánu."
                        % m.group(0), ()))
    if penize.blok(p):  # the 4 tiles come from the calculator (penize.py) once the input block exists
        for lab, (i, _) in rows.items():
            if lab.endswith(" na 1 pohled"):
                out.append(("F-PREHLED", i, "Řádek „%s“ smaž: dlaždice počítá kód z bloku „%s“." % (lab, penize.BLOK),
                            ()))
