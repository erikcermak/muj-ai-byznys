#!/usr/bin/env python3
"""Obrázek ke každé z 10 možností plánu: zdarma nakreslená ukázka, s klíčem fotka.

  obrazky_moznosti.py "<muj-ai-byznys-plan.md>" --max-usd 2 [--dry-run]   fotky po reklamách, ze stejného limitu; bez klíče jen kresby
  obrazky_moznosti.py "<muj-ai-byznys-plan.md>" --texty                     m/obrazovky.json: kde a co fotka ukáže (✍ DOPLŇ), kontrola

Folder muj-ai-byznys-obrazky/m/: NN-zpusob.svg (all), NN-zpusob.jpg|webp|png (photos), zpusoby.json (each way's hash:
text, kind, look, brand, Claude's record, PROMPT_VERSION), manifest.json images[{file, caption, n}] (the only thing the
page reads: a way's photo while the page stays under STRANKA bytes, else its drawing), obrazovky.json (the place, scene
and screen texts Claude picks, obrazky_moznosti_texty). Network code loads only in main() (obrazky_moznosti_foto.py).
The paid step also buys 1 product photo per offer (obrazky_produkt.prompty): way 1, the products, the other ways. A photo
is a screenshot of the place Claude picked (else the kind's fallback, obrazky_druh.plocha), built by the ads' assembler
(obrazky_prompty.shots), 1 mini brief per way: photo k keeps drawing k's hue (obrazky_moznosti_prompt). A passing record
also fills the way's drawing (ot.kresba: its preset scene and checked texts).
"""
import hashlib
import json
import os
import re
import sys
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import obrazky_rychle  # noqa: E402
import znacka  # noqa: E402
from kresleni.moznost import kresby  # noqa: E402
from obrazky_druh import druh, platforma  # noqa: E402
import obrazky_moznosti_texty as ot  # noqa: E402
from obrazky_moznosti_prompt import _barvy, _popis, _prompt, poradi, prompty  # noqa: E402,F401  (re-exported)

SLOZKA, OBRAZKY, MANIFEST, STAV = "m", "muj-ai-byznys-obrazky", "manifest.json", "zpusoby.json"
STRANKA, RAMEC = 12_000_000, 400_000  # bytes of 1 page with its pictures inside, and of the page without them
WEB = 10 ** 15  # a hosted page has no weight cap; an int, never inf: todo[:vejde] slices by it
POPISEK = {"cs": "Jak může vypadat: %s", "sk": "Ako môže vyzerať: %s"}
FOTKY = (".jpg", ".webp", ".png")
PROMPT_VERSION = 4  # 4 = platforms, life scenes, uvaha (12-04); a bump re-buys every way photo
CO_DELAS = re.compile(r"\*\*(?:Co budeš dělat|Čo budeš robiť):\*\*[ \t]*(.+)")


def _radky(plan):
    """(the plan's ways, each with its „Co budeš dělat“ as `co_delas`, cs|sk)."""
    from report import pole
    text = Path(plan).read_text(encoding="utf-8")
    radky, co = (pole.cti(text) or {}).get("radky") or [], {}
    for m in re.finditer(r"^####[ \t]+(\d+)\.[^\n]*\n((?:(?!#{1,4}[ \t]).*\n?)*)", text, re.M):
        r = CO_DELAS.search(m.group(2))
        co.setdefault(int(m.group(1)), r.group(1) if r else None)
    for r in radky:
        r.setdefault("co_delas", co.get(r.get("n")))
    return radky, obrazky_rychle.jazyk(text)


def _zpusoby(radky):
    zp = [{"n": r["n"], "nazev": r.get("nazev") or "", "ukazka": r.get("hotova_vec") or r.get("co_je") or ""} for r in radky]
    for z, r in zip(zp, radky):
        z["druh"] = druh(z["nazev"], z["ukazka"])
        z["platforma"] = platforma(z["nazev"], r.get("hotova_vec"), r.get("co_je"), r.get("plati"))
        z["look"] = ot._look(z["druh"], z["platforma"])["look"]
    return zp


def _otisk(brand):
    return hashlib.sha256(json.dumps(brand, sort_keys=True).encode("utf-8")).hexdigest()[:12] if brand else ""


def _json(f):
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _zapis(f, d):
    """Writes f whole or not at all: a cut-off run leaves the old file."""
    fd, tmp = tempfile.mkstemp(dir=str(f.parent), prefix="." + f.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as o:
            o.write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
            o.flush()
            os.fsync(o.fileno())
        os.replace(tmp, str(f))
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def jmeno(n):
    return "%02d-zpusob" % n


def fotka(m, n):
    """The photo of way n that is really an image, or None."""
    from report.fotky import is_image
    return next((f for f in (m / (jmeno(n) + x) for x in FOTKY) if f.is_file() and is_image(f)), None)


def _vlozene(size):
    return size * 4 // 3  # base64, as the page carries it


def misto(m):
    """Bytes of the page still free with every way's drawing and the ads in; WEB on a hosted page (fotky.na_webu)."""
    from report.fotky import na_webu, pictures
    if na_webu():
        return WEB
    ads = sum(Path(p["file"]).stat().st_size for d in m.parent.glob("[a-z]") if d.name != SLOZKA for p in pictures(m.parent, d.name))
    return STRANKA - RAMEC - _vlozene(ads + sum(f.stat().st_size for f in m.glob("*-zpusob.svg")))


def manifest(m, zpusoby, jazyk):
    """Writes manifest.json; returns the numbers of the ways shown as a photo."""
    volno, images, shown = misto(m), [], []
    for z in zpusoby:
        f, svg = fotka(m, z["n"]), m / (jmeno(z["n"]) + ".svg")
        navic = _vlozene(f.stat().st_size - svg.stat().st_size) if f else 0
        if f and navic <= volno:
            volno -= navic
            shown.append(z["n"])
        images.append({"file": f.name if f and z["n"] in shown else svg.name, "caption": POPISEK[jazyk] % z["nazev"], "n": z["n"]})
    _zapis(m / MANIFEST, {"images": images})
    return shown


def _odloz(m, names):
    """Moves a changed way's photos out of m/; a paid photo is never deleted."""
    files = [f for x in names for f in m.glob(x + ".*") if f.suffix in FOTKY]
    n, base = 1, m.parent.parent / "muj-ai-byznys-starsi-obrazky"
    while (base / ("%s-%d" % (m.name, n))).exists():
        n += 1
    for f in files:
        (base / ("%s-%d" % (m.name, n))).mkdir(parents=True, exist_ok=True)
        f.replace(base / ("%s-%d" % (m.name, n)) / f.name)


def nakresli(plan, out):
    """Draws every way's free picture into <out>/m and writes the manifest; a photo of an unchanged way stays.
    0 = done (or the plan has no ways), 1 = failed and said why; never raises, the page works without them."""
    try:
        radky, jazyk = _radky(plan)
        if not radky:
            return 0
        zp, m = _zpusoby(radky), Path(out) / SLOZKA
        m.mkdir(parents=True, exist_ok=True)
        brand = znacka.nacti(out)
        br, ctx, rec = _otisk(brand), ot.kontext_planu(plan, radky, jazyk, brand), ot.nacti(m)
        new = {jmeno(z["n"]): hashlib.sha256(("%s|%s|%s|%s|%s|%s|%d" % (z["nazev"], z["ukazka"], z["druh"], br, z["look"],
                                                                       ot.otisk(rec.get(z["n"]), ctx), PROMPT_VERSION))
                                             .encode("utf-8")).hexdigest()[:16] for z in zp}
        old = _json(m / STAV)
        _odloz(m, [k for k in old if re.fullmatch(r"\d\d-zpusob", k) and old[k] != new.get(k)])
        for f in m.glob("*-zpusob.svg"):
            if f.stem not in new:
                f.unlink()
        for z in zp:
            z.update(ot.kresba(rec.get(z["n"]), ctx))
        for z, doc in zip(zp, kresby(zp, jazyk, out)):
            (m / (jmeno(z["n"]) + ".svg")).write_text(doc, encoding="utf-8")
        _zapis(m / STAV, new)
        manifest(m, zp, jazyk)
        return 0
    except Exception as e:
        print("Obrázky možností se nepodařilo nakreslit: %s: %s" % (type(e).__name__, e))
        return 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    dry = "--dry-run" in argv
    argv = [a for a in argv if a != "--dry-run"]
    if len(argv) == 2 and argv[1] == "--texty":
        plan = Path(argv[0]).expanduser().resolve()
        radky, jazyk = _radky(plan)
        code, msg = ot.texty(plan.parent / OBRAZKY / SLOZKA, _zpusoby(radky), radky,
                             ot.kontext_planu(plan, radky, jazyk, znacka.nacti(plan.parent)))
        print(msg)
        return code
    try:
        plan, flag, usd = argv
        usd = Decimal(usd.replace(",", "."))
        if flag != "--max-usd" or not usd.is_finite() or usd <= 0:
            raise ValueError(usd)
    except (ValueError, InvalidOperation):
        print("Použití: obrazky_moznosti.py \"<muj-ai-byznys-plan.md>\" --max-usd 2 [--dry-run] | --texty")
        return 2
    plan = Path(plan).expanduser().resolve()
    if dry:
        from obrazky_moznosti_foto import odhad
        print(odhad(plan.parent / OBRAZKY, poradi(plan), usd))
        return 0
    if nakresli(plan, plan.parent / OBRAZKY):
        return 1
    m = plan.parent / OBRAZKY / SLOZKA
    if not (m / MANIFEST).is_file():
        print("Plán ještě nemá možnosti, tak k nim nejsou ani obrázky.")
        return 0
    from obrazky_moznosti_foto import fotky_planu
    print(fotky_planu(plan, usd)[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
