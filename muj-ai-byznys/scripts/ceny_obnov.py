#!/usr/bin/env python3
"""Freshness of the dated price tables (references/ceny-v-cesku.md, ceny-na-slovensku.md), for the maintainer.

ceny_obnov.py [--trh Česko|Slovensko]  ->  per table: its age in days, every link that does not open (dead), every row
none of whose amounts stands on any of its open pages (changed). Exit 1 when anything is listed or a table is older than
STARI days (the skill's test fails at the same age), so the maintainer re-checks those rows and moves „Viděno“.
zprava(trh, fetch, dnes) -> {"stari", "mrtve": [url], "zmenene": [služba]}: `fetch` is stranka.fetch (tests pass a fake).
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "kontrola"))
import ceny_trhu  # noqa: E402

STARI = 180
CISLO = re.compile(r"\d+(?:[  .]\d{3})*(?:,\d+)?")


def _cisla(text):
    """Every number of a text as digits only („1 600“, „1.600“ and „1600“ are the same)."""
    return {re.sub(r"[  .]", "", m).partition(",")[0] for m in CISLO.findall(text or "")}


def zprava(trh, fetch, dnes=None):
    dnes = dnes or datetime.date.today()
    datum = ceny_trhu.datum(trh)
    stranky, mrtve, zmenene = {}, [], []
    for r in ceny_trhu.radky(trh):
        for u in r["odkazy"]:
            if u not in stranky:
                f = fetch(u)
                stranky[u] = _cisla(f["text"]) if f.get("ok") else None
                if stranky[u] is None:
                    mrtve.append(u)
        nase = _cisla(r["text"])
        if not any(nase & (stranky[u] or set()) for u in r["odkazy"]):
            zmenene.append(r["sluzba"])
    return {"stari": (dnes - datum).days if datum else None, "mrtve": mrtve, "zmenene": zmenene}


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--trh", choices=sorted(ceny_trhu.TABULKY), action="append")
    args = a.parse_args(argv)
    import stranka  # the one guarded fetcher
    vadne = False
    for trh in args.trh or sorted(ceny_trhu.TABULKY):
        z = zprava(trh, stranka.fetch)
        print("%s (%s): viděno před %s dny" % (trh, ceny_trhu.TABULKY[trh], z["stari"]))
        for u in z["mrtve"]:
            print("  NEOTEVŘE SE: %s" % u)
        for s in z["zmenene"]:
            print("  ČÁSTKA SE ZMĚNILA (na žádné stránce řádku není): %s" % s)
        vadne |= bool(z["mrtve"] or z["zmenene"]) or z["stari"] is None or z["stari"] > STARI
    return 1 if vadne else 0


if __name__ == "__main__":
    sys.exit(main())
