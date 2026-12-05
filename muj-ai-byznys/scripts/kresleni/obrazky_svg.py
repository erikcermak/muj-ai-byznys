#!/usr/bin/env python3
"""Free pictures without a key: each brief asset drawn as a pure SVG file (no script, no outside link, no photo).

  python3 obrazky.py brief.json|SLOŽKA-S-a/b/c [--kresli svg] [--dry-run] [--out SLOŽKA] [--only SLUG]   (obrazky.py routes here)

Doors: `kresli(brief, out, only)` checks (obrazky_brief.validate + `problems`), draws, writes galerie.html +
manifest.json; `problems(b)` (Czech lines, [] = drawable); `draw(b, out, only=None)` -> [Path]. No network code is
loaded. Every area text is drawn exactly once and fits its box; a photo look is refused with a look to use.
`--dry-run` runs every check and lays every picture out in memory, writing nothing. Problems name the picture's file.
"""
import json, sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent.parent
for _p in (str(_SCRIPTS),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from obrazky_brief import validate  # noqa: E402
from obrazky_galerie import demo_link, write_gallery  # noqa: E402
from obrazky_nabidka import LOOKS  # noqa: E402
from obrazky_prompty import shots  # noqa: E402
from obrazky_obrazovka import split_areas  # noqa: E402
from kresleni import balicek, chat, dokument, mrizka, reklama, video, zarizeni  # noqa: E402
from kresleni.platno import SIZES, Platno, paleta  # noqa: E402
from obrazky_pokryti import jen_reklamy, missing, offer_folder, rezim  # noqa: E402
from kresleni.ui import strings  # noqa: E402

DRAWERS = {"reklama": reklama.draw, "zarizeni": zarizeni.draw, "balicek": balicek.draw, "mrizka": mrizka.draw,
           "dokument": dokument.draw, "chat": chat.draw, "video": video.draw}
FREE = LOOKS["svg_bez_looku"]  # family of an asset without a look: by kind, then by a word in kind


def _norm(s):
    return " ".join(s.replace(" ", " ").replace("‑", "-").split())


def family(a):
    """The family that draws asset a, or None when its look is a photo / unknown."""
    look = LOOKS["looks"].get(a.get("look")) or {}
    if look.get("photo"):
        return None
    if a.get("kind") == "package":
        return "balicek"
    if a.get("look"):
        return look.get("svg")
    kind = (a.get("kind") or "").lower()
    return FREE["kind"].get(kind) or next((f for w, f in FREE["slova"] if w in kind), FREE["jinak"])


def swap(look):
    return (LOOKS["looks"].get(look) or {}).get("bez_klice") or "web-notebook"


def problems(b):
    err = []
    for a in b.get("assets") or []:
        w, look = a.get("slug", "?"), a.get("look")
        if (LOOKS["looks"].get(look) or {}).get("photo"):
            err.append("%s: look „%s“ je fotka a bez klíče se fotka nekreslí. Dej mu look „%s“, ten se nakreslí, "
                       "nebo si fotky udělej s klíčem (--kresli gpt)." % (w, look, swap(look)))
        elif family(a) is None:
            err.append("%s: look „%s“ neznám, vyber look z obrazky-looky*.json" % (w, look))
        if a.get("ratio") not in SIZES:
            err.append("%s: poměr stran „%s“ je jeden z %s" % (w, a.get("ratio"), ", ".join(SIZES)))
    return err


class Nelze(ValueError):
    """Czech lines: what could not be drawn; `hotove` = the files that were still written."""

    def __init__(self, msg, hotove=()):
        super().__init__(msg)
        self.hotove = list(hotove)


def soubor(b, a):
    """„04-nabidka-2.svg“: the file name of asset a (brief order numbering, like the paid path)."""
    return "%02d-%s.svg" % (b["assets"].index(a) + 1, a["slug"])


def picture(b, a):
    """(svg text, problem lines) for one asset; each line starts with the picture's file name."""
    c = Platno(a["ratio"], paleta(b, a.get("viewer", "kupujici"), tma_ok=family(a) == "reklama"))  # ads write in text roles
    over, screen = split_areas(b, a)
    DRAWERS[family(a)](c, b, a, over, screen)
    name = soubor(b, a)
    err = ["%s: %s" % (name, e) for e in c.problems()]
    drawn = " ".join(_norm(t) for t in c.texts())
    want = [_norm(t) for ar in over + screen for t in strings(ar)]
    joined = " ".join(want)
    for t in dict.fromkeys(want):
        if drawn.count(t) != joined.count(t):
            err.append("%s: text „%s“ je na obrázku %d×, má být %d×" % (name, t, drawn.count(t), joined.count(t)))
    return c.svg(a.get("caption") or a["slug"]), err


def draw(b, out, only=None, dry=False):
    """Write NN-slug.svg for every asset; -> written paths (`dry`: none written, every asset still laid out).
    Raises Nelze before drawing when problems(b) is not empty, and after drawing when an asset failed its check."""
    err = problems(b)
    if err:
        raise Nelze("\n".join(err))
    out = Path(out)
    done, bad = [], []
    for a in b["assets"]:
        if only and a["slug"] not in only:
            continue
        doc, e = picture(b, a)
        if e or dry:
            bad += e
            continue
        out.mkdir(parents=True, exist_ok=True)
        f = out / soubor(b, a)
        f.write_text(doc, encoding="utf-8")
        done.append(f)
    if bad:
        raise Nelze("\n".join(bad + ["Hotové obrázky: %d." % len(done)]), done)
    return done


def _folder(target, out):
    """[(brief path, out dir)]: 1 brief, or every a/, b/, c/ offer folder (each drawn into its own folder)."""
    t = Path(target).expanduser()
    if not t.is_dir():
        return [(t, Path(out).expanduser())]
    found = [(t / f / "brief.json", t / f) for f in ("a", "b", "c") if (t / f / "brief.json").is_file()]
    if not found:
        raise Nelze("Ve složce %s nejsou a/brief.json, b/brief.json ani c/brief.json." % t)
    gap = missing(t)
    for b, f in found:
        try:
            gap += offer_folder(f.name, json.loads(b.read_text(encoding="utf-8")))
        except ValueError:
            pass  # kresli() names a broken brief itself
    if gap:
        raise Nelze("\n".join(gap))
    return found


def kresli(path, out, only=None, dry=False, rychly=False):
    """Check, draw and write galerie.html + manifest.json for one brief -> (gallery path, drawn files, slugs);
    `dry` checks and lays out only -> (None, [], slugs); `rychly` checks and draws only the ads (jen_reklamy)."""
    try:
        b = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Nelze("Soubor s briefem %s neexistuje." % path)
    except ValueError as e:
        raise Nelze("Brief není platný JSON: %s" % e)
    b = jen_reklamy(b) if rychly else b
    base, out = Path(path).resolve().parent, Path(out).resolve()
    err = (problems(b) if isinstance(b, dict) else []) + validate(b, base)
    if not err and any(b.get(k) for k in ("web", "logos", "plan")) and out != base:
        err.append("Web, loga a plán leží vedle briefu, tak spusť s --out %s." % base)
    if err:
        raise Nelze("Brief neprošel kontrolou:\n- " + "\n- ".join(dict.fromkeys(err)))
    done = draw(b, out, only, dry)
    if dry:
        return None, [], [x["slug"] for x in b["assets"]]
    return write_gallery(out, b, shots(b), demo_link(b, path, out)), done, [x["slug"] for x in b["assets"]]


def main(argv=None):
    import argparse
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="obrazky.py", description="Obrázky bez klíče: SVG z briefu, zdarma.")
    ap.add_argument("brief", help="brief.json, nebo složka s nabídkami a/, b/, c/")
    ap.add_argument("--kresli", default="svg", choices=["svg"])
    ap.add_argument("--out", default="muj-ai-byznys-obrazky")
    ap.add_argument("--only", action="append")
    ap.add_argument("--dry-run", action="store_true", help="jen kontrola briefu, nic nenakreslí")
    ap.add_argument("--rychly", action="store_true", help="Rychlý režim: jen 3 reklamy na nabídku")
    a = ap.parse_args(argv)
    a.rychly = rezim(a.brief, a.out, a.rychly)  # a Rychlý plan is always Rychlý
    only = {s.strip() for o in a.only or [] for s in o.split(",") if s.strip()} or None
    bad, seen = 0, set()
    try:
        jobs = _folder(a.brief, a.out)
    except Nelze as e:
        print(str(e))
        return 1
    for path, out in jobs:
        try:
            gallery, done, slugs = kresli(path, out, None if a.rychly else only, a.dry_run, a.rychly)
            seen.update(slugs)
            if a.dry_run:
                print("%s: brief prošel kontrolou, všechny obrázky se vejdou. Nic nevzniklo, zdarma." % path)
            else:
                print("%s: %d obrázků SVG · galerie %s · zdarma, nic to nestálo." % (path, len(done), gallery))
        except (Nelze, OSError) as e:
            bad += 1
            print("%s:\n%s" % (path, e))
    if only and not bad and only - seen:
        print("V briefu není ukázka: " + ", ".join(sorted(only - seen)))
        bad = 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
