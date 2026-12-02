"""Every offer of the plan gets pictures (UI-9): the 1 check both drawing modes run before the first picture.

offer_folder(f, b) -> problems of 1 offer folder's brief: `product` named, both ad looks there.
missing(root) -> problems: each offer of the plan (its „Moje nabídky“ headings, report.prehled.offers: A, B, C …)
needs <root>/<letter>/brief.json with at least 1 asset. The plan is the `plan` file a brief in root names; with no plan named there is
nothing to compare, so nothing is missing. Network-free.
"""
import json
from pathlib import Path

ADS = ("reklama-feed", "reklama-pribeh")


def offer_folder(f, b):
    if b.get("product") is None:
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
