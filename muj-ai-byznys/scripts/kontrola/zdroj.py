"""Source rows for V1 (lekce-kontrola.json row `zdroj`): a lesson row that must stand on opened pages holds at least
`min` different full links in its block, the row plus the lines indented under it (`prvni.min` on the first
`prvni.karty` cards of its section, `odhad` when the block says odhad, `nebo` rows' links count too; Rychlý `jinak`:
past the first cards that text in the row's block stands in for the links). D1 proves each
link; this only counts. „Doplníš:“ stands in from the step's 2nd check on (the model was told to search), or on the
1st while najdi has recorded no network (najdi.BEZ_SITE)."""
import re
from pathlib import Path

from adresy import klic, odkazy
from najdi import BEZ_SITE
from radky import ODHAD_PROC, bez_vs

DOPLNIS = "Doplníš:"
NAPOVEDA = ("V řádku „**%s:**“ je odkazů na různé otevřené stránky %d, potřeba je aspoň %d. Vyhledej a otevři stránku "
            "toho, kdo to prodává, dělá nebo píše (`vyzkum.md`, Náhradní cesty 1–4), najdi na ní větu přes "
            "`stranka.py --najdi` a její odkaz dej do řádku. „Doplníš:“ napiš, jen když ani to nevyšlo.")
RYCHLE = ("V řádku „**%s:**“ je odkazů na otevřené stránky %d, potřeba je aspoň %d. Máš-li větu s cenou v uložených stránkách, dej "
          "její odkaz. Jinak nech „odhad, protože …“ beze změny a nic dalšího nehledej.")
def napoveda(r):
    return RYCHLE if r["zdroj"].get("jinak") else NAPOVEDA


_ODHAD = re.compile(r"\bodhad", re.I)


def _odsazeni(line):
    return len(line) - len(line.lstrip())


def _blok(body, rx):
    """(index, lines) of the first row `rx` matches in `body`, with the more indented lines under it; (None, [])."""
    at = next((i for i, l in enumerate(body) if rx.search(l)), None)
    if at is None:
        return None, []
    indent, out = _odsazeni(body[at]), [body[at]]
    for line in body[at + 1:]:
        if not line.strip() or _odsazeni(line) <= indent:
            break
        out.append(line)
    return at, out


def bez_site(zdroje):
    return bool(zdroje) and (Path(zdroje) / BEZ_SITE).is_file()


def slabe(plan, hits, radek, zdroje=None, pokus=1):
    """[(row line index, row, links found, links needed)] for each present source row short of links. `radek(row)` =
    the row-label regex (karty._radek_re); `hits` = karty.prirad output; `pokus` = the step's check number."""
    down, seen, out = pokus > 1 or bez_site(zdroje), {}, []
    for i, s, miss in hits:
        pos = seen[id(s)] = seen.get(id(s), -1) + 1
        body = [bez_vs(l) for l in plan.lines[i + 1:plan.konec(i)]]
        for r in s["cards"]["rows"]:
            z = r.get("zdroj")
            if not z or r in miss:
                continue
            at, own = _blok(body, radek(r))
            block = own + [l for lab in z.get("nebo", ()) for l in _blok(body, radek({"emoji": "", "prefix": lab}))[1]]
            urls = {klic(u) for l in block for u in odkazy(l)}
            first = "prvni" in z and pos < z["prvni"]["karty"]
            need = z["prvni"]["min"] if first else z["min"]
            if "odhad" in z and any(_ODHAD.search(l) for l in own):
                need = max(need, z["odhad"])
            if z.get("jinak") and (not first or pokus > 1) and any(ODHAD_PROC.search(l) for l in own):
                continue
            if len(urls) < need and not (down and any(DOPLNIS in l for l in own)):
                out.append((i + 1 + at, r, len(urls), need))
    return out
