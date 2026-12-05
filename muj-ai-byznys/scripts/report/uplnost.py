"""The Rychlý page gate (plan 2026-12-02 G6): `chybi(k, obrazky)` names every core section the short page lost, each
with the step that brings it back, so a page without its 10 ways or offers is never published as „ok“.
"""
import contextlib
import io
import json
from pathlib import Path

from .fotky import role

ZPUSOBU, NABIDEK, REKLAM = 10, 3, 3  # what every Rychlý plan has: 10 ways, 3 offers, 3 ads per offer


def obrazku(folder):
    """How many pictures the manifests of a/ b/ c/ name that are really there, the drawn products not counted."""
    n = 0
    for letter in "abc":
        d = Path(folder) / letter
        try:
            found = json.loads((d / "manifest.json").read_text(encoding="utf-8")).get("images") or []
        except (OSError, ValueError, AttributeError):
            continue
        n += sum((d / str(x.get("file"))).is_file() for x in found if isinstance(x, dict) and role(x) != "produkt")
    return n


def moznosti(plan, obrazky):
    """Draws the 10 ways' own pictures (folder m/) and each offer's product (obrazky_produkt) of this plan, in both modes:
    nakresli knows which way changed and keeps the photo of the others. A failure is 1 warning, never a lost page."""
    own = Path(plan).resolve().parent / "muj-ai-byznys-obrazky"  # a folder given from elsewhere is only read
    if Path(obrazky).resolve() != own:
        return
    out = io.StringIO()
    try:
        import obrazky_moznosti
        with contextlib.redirect_stdout(out):
            code = obrazky_moznosti.nakresli(Path(plan), Path(obrazky))
    except Exception as e:  # E's door may be missing or fail: a way card works without its picture
        code = print(repr(e), file=out) or 1
    if code:
        print("warning: kratce: karty možností budou bez obrázku:\n" + out.getvalue().strip())
    out = io.StringIO()
    try:
        import obrazky_produkt
        with contextlib.redirect_stdout(out):
            code = obrazky_produkt.nakresli(Path(plan), Path(obrazky))
    except Exception as e:  # an offer card works without its product picture
        code = print(repr(e), file=out) or 1
    if code:
        print("warning: kratce: karty nabídek budou bez obrázku produktu:\n" + out.getvalue().strip())


def dokresli(plan, obrazky):
    """When a Rychlý plan has no picture at all, code draws the free SVG set (ARCH-4: no key, no network, never over a
    finished picture) and returns its folder, else None. A failed drawing only prints why; chybi() then stops the page."""
    if obrazku(obrazky):
        return None
    import obrazky_zplanu_brief
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            code = obrazky_zplanu_brief.write_from_plan(plan, rychly=True)
    except Exception as e:  # a picture that cannot be drawn must end as chybi()'s fix line, never as a crash
        code = print(repr(e), file=out) or 1
    if code:
        print("warning: kratce: obrázky se nepodařilo nakreslit:\n" + out.getvalue().strip())
        return None
    return Path(plan).parent / "muj-ai-byznys-obrazky"


def chybi(k, obrazky):
    """Czech fix lines, [] = the page is whole; `k` = kratce.build's slots, `obrazky` = the pictures folder."""
    z, out = k["zpusoby"] or {}, []
    n = len(z.get("radky") or [])
    if n < ZPUSOBU:
        out.append("Na stránce chybí možnosti a mapa (je jich %d z %d): ulož znovu krok K01-P07 se všemi kartami podle "
                   "rychly.md, část 2, a spusť report.py kratce znovu." % (n, ZPUSOBU))
    if len(k["obory"]) < NABIDEK:
        out.append("Na stránce chybí nabídky s cenou (je jich %d z %d): ulož znovu krok rychly-nabidky s bloky 🏆 a 💰 "
                   "pro A, B i C (rychly.md, část 3)." % (len(k["obory"]), NABIDEK))
    if len(k["mista"]) < NABIDEK:
        out.append("Na stránce chybí místa, kde najdeš zákazníky (obory s místy: %d z %d): ulož znovu krok rychly-nabidky "
                   "s částí „Kde najdu zákazníky“." % (len(k["mista"]), NABIDEK))
    pics = obrazku(obrazky) if obrazky else 0
    seen = [r.get("pic") for o in k["obory"] for r in o.get("reklamy") or []]
    shown = len({p["file"] for p in seen if p})  # each distinct ad the page really shows; products are not ads
    if obrazky and min(pics, shown) < NABIDEK * REKLAM:
        out.append("Na stránce je %d obrázků z %d: spusť obrazky.py --z-planu \"<plán>\" --rychly a pak report.py kratce "
                   "s --obrazky znovu." % (min(pics, shown), NABIDEK * REKLAM))
    return out
