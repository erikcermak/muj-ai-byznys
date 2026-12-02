"""Rows the lesson cards gained in release 2 (plan 2026-12-02 §8, rule „Starší tvar uznej“). The data file cannot say
„required only on new plans“, so this is the one table: plans written before release 2 lack the marker row on every
card of the part and stay clean; once any card has the marker, every card needs every row. Readers: karty.prirad
(V1 + V-POCET, via `tvar`) and zpusoby (`stara`).
"""

# (lesson, card heading) -> (marker row, rows new to the vzor, rows the old vzor had as optional and now requires)
ZAVEDENE = {
    ("K01-P07", "#### 1."): ("Druh výdělku", ("Druh výdělku", "Co udělá AI", "Co uděláš ty", "První peníze"),
                             ("Příklad",)),
    ("K01-P20", "#### Obor"): ("Hotová věc", ("Hotová věc", "Dárek"), ()),
    ("K01-P23", "#### Nástroje na start"): ("Jak to vyrobím s AI", ("Jak to vyrobím s AI", "Čas na 1 hotovou věc"), ()),
}


def stary(lesson, heading, karty, ma=lambda karta, radek: radek in karta):
    """True when the part has release-2 rows and none of `karty` holds its marker; `ma(karta, radek)` tests 1 card."""
    z = ZAVEDENE.get((lesson, heading))
    return bool(z) and not any(ma(k, z[0]) for k in karty)


def tvar(sekce, karty, ma):
    """The lekce-kontrola.json section `karty` (its cards in 1 region) are checked against: for an old-shape part the
    old vzor (new rows gone from rows and shapes, formerly optional rows not required), else `sekce` itself."""
    if not stary(sekce.get("lekce"), sekce["heading"], karty, ma):
        return sekce
    _, nove, volitelne = ZAVEDENE[(sekce["lekce"], sekce["heading"])]
    rows = [dict(r, required=r["required"] and r["prefix"] not in volitelne)
            for r in sekce["cards"]["rows"] if r["prefix"] not in nove]
    cards = dict(sekce["cards"], rows=rows)
    if "shapes" in cards:
        cards["shapes"] = [[p for p in shape if p not in nove] for shape in cards["shapes"]]
    return dict(sekce, cards=cards)
