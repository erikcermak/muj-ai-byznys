"""The dated Czech and Slovak price tables (references/ceny-v-cesku.md, ceny-na-slovensku.md) as data.

TRHY = the closed set of buyer markets {name: (--trh code, currency)}; a market label in a plan is 1 of these names.
radky(trh) -> [{sluzba, cena (rychly_cena.rozmezi), text, odkazy, poznamka, videno (date), trh}] of 1 table, `trh` a
TRHY name with a table (TABULKY); najdi(sluzba, trh) -> 1 row by its exact service name | None; hodina(trh) -> the hourly band. vadne(trh) -> the
table lines whose „Cena“ cell the shared grammar refuses (a test keeps it empty). dukazy() -> 1 evidence row per
table link (zdroj „tabulka“, rok and videno from the table date), so dukazy.py knows the links without a saved page.
"""
import datetime
import functools
import re
from pathlib import Path

import rychly_cena

TRHY = {"Česko": ("cz", "Kč"), "Slovensko": ("sk", "€"), "USA": ("us", "$"), "Velká Británie": ("gb", "£"),
        "Německo": ("de", "€"), "Rakousko": ("at", "€")}
TABULKY = {"Česko": "ceny-v-cesku.md", "Slovensko": "ceny-na-slovensku.md"}
SLOZKA = Path(__file__).resolve().parents[2] / "references"
VIDENO = re.compile(r"^Viděno: (\d{1,2})\. (\d{1,2})\. (\d{4})\.")
URL = re.compile(r"https?://\S+")


def _klic(s):
    return " ".join((s or "").replace("„", "").replace("“", "").split()).casefold()


@functools.lru_cache(maxsize=None)
def _cti(trh):
    """(rows, bad lines) of 1 table; a missing file reads as no rows."""
    path = SLOZKA / TABULKY[trh]
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    datum = next((datetime.date(int(m[3]), int(m[2]), int(m[1])) for m in map(VIDENO.match, text.splitlines()) if m), None)
    rows, bad = [], []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("| ") else []
        if len(cells) != 4 or cells[0] == "Služba":
            continue
        c = rychly_cena.rozmezi(cells[1])
        if not c or c["mena"] != TRHY[trh][1] or not URL.search(cells[2]):
            bad.append(line)
            continue
        rows.append({"sluzba": cells[0], "cena": c, "text": c["text"], "odkazy": URL.findall(cells[2]),
                     "poznamka": cells[3], "videno": datum, "trh": trh})
    return tuple(rows), tuple(bad)


def radky(trh):
    return list(_cti(trh)[0]) if trh in TABULKY else []


def vadne(trh):
    return list(_cti(trh)[1]) if trh in TABULKY else []


def najdi(sluzba, trh):
    return next((r for r in radky(trh) if _klic(r["sluzba"]) == _klic(sluzba)), None)


def datum(trh):
    rows = radky(trh)
    return rows[0]["videno"] if rows else None


def hodina(trh):
    """(low, high) of the table's „Hodina práce“ rows in the market currency, or None."""
    c = [r["cena"] for r in radky(trh) if r["sluzba"].startswith("Hodina práce")]
    return (min(x["jednou"] for x in c), max(x.get("jednou_do") or x["jednou"] for x in c)) if c else None


def videno(r):
    """„4. 12. 2026“ of a row."""
    return "%d. %d. %d" % (r["videno"].day, r["videno"].month, r["videno"].year) if r.get("videno") else ""


def dukazy():
    """Evidence rows of every table link: the quote is the row's own price, so its amounts are the row's values."""
    import dukazy as d  # lazy: dukazy imports this module
    out = []
    for trh in TABULKY:
        for r in radky(trh):
            citace = "%s: %s" % (r["sluzba"], r["text"])
            for u in r["odkazy"]:
                out.append({"url": u, "citace": citace, "hodnoty": d._hodnoty(citace), "rok": str(r["videno"].year),
                            "videno": r["videno"].strftime("%Y-%m"), "zdroj": "tabulka", "trh": TRHY[trh][0]})
    return out
