"""Every offer of the plan gets pictures (UI-9): the 1 check both drawing modes run before the first picture.

offer_folder(f, b) -> problems of 1 offer folder's brief: `product` named, both ad looks there.
rezim(brief, out, rychly) -> THE mode of a picture run; slozka(brief, out) -> the plan folder; vyber(only, slugs, rychly).
missing(root) -> problems: each offer of the plan (its „Moje nabídky“ headings, report.prehled.offers: A, B, C …)
needs <root>/<letter>/brief.json with at least 1 asset. The plan is the `plan` file a brief in root names; with no plan named there is
nothing to compare, so nothing is missing. Network-free.
"""
import json
from pathlib import Path

ADS = ("reklama-feed", "reklama-pribeh")
RYCHLY = "ad"  # plan 2026-12-02 F2: Rychlý draws only each offer's ads (reklama-1, reklama-2, pribeh), 9 for 3 obory
OBRAZKY = "muj-ai-byznys-obrazky"
FOLDERS = ("a", "b", "c", "m")  # the offers, and the pictures of the 10 ways


def slozka(brief, out):
    """The plan folder of a picture run: beside muj-ai-byznys-obrazky/, else the a/b/c/m root, else the output folder."""
    p = Path(brief).expanduser().resolve()
    root = p if p.is_dir() else p.parent.parent if p.name == "brief.json" and p.parent.name in FOLDERS else None
    if root is None:
        root = p.parent if p.parent.name == OBRAZKY else Path(out).expanduser().resolve()
    return root.parent if root.name == OBRAZKY else root


def rezim(brief, out, rychly=False):
    """True = Rychlý: the --rychly flag, and always for a plan saved as Rychlý, so it never runs the 8-picture brief, whose
    file names (06-reklama-1) its drawn ads (01-reklama-1) do not share. Úplný keeps the flag (dodelej's free drawings)."""
    from report.verze import kontrola
    kontrola()
    from stav_planu import PLAN_MD, rezim as ulozeny
    return bool(rychly) or ulozeny(slozka(brief, out) / PLAN_MD) == "rychly"


def vyber(only, slugs, rychly):
    """The slugs --only names; in Rychlý one outside the ads stops with the ads it may name."""
    from obrazky_texty import Stop
    want = {s.strip() for o in only or [] for s in o.split(",") if s.strip()}
    mimo = sorted(want - set(slugs))
    if rychly and mimo:
        raise Stop("Rychlý plán má fotky jen u reklam %s. Tohle mezi nimi není: %s."
                   % (", ".join(dict.fromkeys(slugs)), ", ".join(mimo)))
    return want


def rychle(assets):
    """The assets (or shots) Rychlý draws: those of kind „ad“, in brief order."""
    return [a for a in assets or [] if isinstance(a, dict) and a.get("kind") == RYCHLY]


def jen_reklamy(b):
    """The brief Rychlý checks and draws: only its ads, no GIFs, no product type (it skips the product samples)."""
    return dict(b, assets=rychle(b.get("assets")), gifs=[], product=None) if isinstance(b, dict) else b


def nacti(path, rychly=False, only=None):
    """The checked brief: whole (obrazky_brief.load), or in Rychlý jen_reklamy of it, checked as such and --only
    held to its ads (vyber). Stop on problems."""
    from obrazky_brief import load, validate
    from obrazky_texty import Stop
    try:
        b = json.loads(Path(path).read_text(encoding="utf-8")) if rychly else None
    except (OSError, ValueError):
        b = None  # load names the problem
    if b is None:
        return load(path)
    b = jen_reklamy(b)
    err = validate(b, Path(path).resolve().parent)
    if err:
        raise Stop("Brief neprošel kontrolou:\n- " + "\n- ".join(dict.fromkeys(err)))
    vyber(only, [a["slug"] for a in b["assets"]], True)
    return b


def offer_folder(f, b, rychly=False):
    if b.get("product") is None and not rychly:
        return ["%s/brief.json: chybí „product“, typ produktu nabídky (obrazky-claude-code.md)" % f]
    looks = {a.get("look") for a in b.get("assets") or [] if isinstance(a, dict)}
    return ["%s/brief.json: chybí reklama s lookem %s" % (f, k) for k in ADS if k not in looks]


def _plan(root):
    for f in sorted(Path(root).glob("*/brief.json")):
        try:
            name = json.loads(f.read_text(encoding="utf-8")).get("plan")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(name, str) and (f.parent / name).is_file():
            return (f.parent / name).read_text(encoding="utf-8")
    return None


def missing(root):
    md = _plan(root)
    if md is None:
        return []
    from report.prehled import offers
    err = []
    for o in offers(md):
        f = Path(root) / o["letter"].lower() / "brief.json"
        try:
            assets = json.loads(f.read_text(encoding="utf-8")).get("assets") if f.is_file() else None
        except ValueError:
            assets = None
        if not assets:
            err.append("Nabídka %s „%s“ nemá obrázky: chybí %s/brief.json s aspoň 1 obrázkem."
                       % (o["letter"], o.get("name") or "", o["letter"].lower()))
    return err
