"""The image plan of all 3 offers: folders a/, b/, c/ side by side, each with its own brief.json.

1 brief = 1 offer, so every amount on an image stays verbatim from that offer. Invariant: every brief is
checked, names its `product`, has a feed and a story ad, and the high estimate of the whole plan fits --max-usd and the key limit
before the first paid call; each offer then runs as its own brief with the budget that is left.
"""
from argparse import Namespace
from pathlib import Path

from obrazky_beh import estimate, shot_usd
from obrazky_brief import load
from obrazky_klic import key_remaining, load_key
from obrazky_openrouter import Stop, _usd, check_model
from obrazky_pokryti import ADS, missing, offer_folder  # noqa: F401  ADS re-exported

FOLDERS = ("a", "b", "c")


def plan(root, shots):
    """[{folder, path, brief, shots}] of every offer folder under root; Stop lists every problem at once."""
    rows, err = [], []
    for f in FOLDERS:
        p = Path(root).expanduser() / f / "brief.json"
        if not p.is_file():
            continue
        try:
            b = load(p)
        except Stop as s:
            err.append("%s/brief.json: %s" % (f, s))
            continue
        bad = offer_folder(f, b)
        err += bad
        if bad:
            continue
        looks = {a.get("slug"): a.get("look") for a in b["assets"]}
        rows.append({"folder": f, "path": p, "brief": b, "shots": shots(b), "looks": looks})
    err += missing(root)
    if err:
        raise Stop("\n".join(err))
    if not rows:
        raise Stop("Ve složce %s nejsou a/brief.json, b/brief.json ani c/brief.json." % root)
    return rows


def run(a, shots, run_one, say):
    """Prints every offer's images and price, refuses a plan over the limit, then draws a, b, c in turn."""
    model, rows = check_model(a.model), plan(a.brief, shots)
    if a.gifs_only:
        return [run_one(Namespace(**dict(vars(a), brief=str(r["path"]), out=str(r["path"].parent)))) for r in rows]
    want = {s.strip() for o in a.only or [] for s in o.split(",") if s.strip()}
    unknown = sorted(want - {s["slug"] for r in rows for s in r["shots"]})
    if unknown:
        raise Stop("V žádném briefu není ukázka: " + ", ".join(unknown))
    for r in rows:
        r["todo"] = [s for s in r["shots"] if not want or s["slug"] in want]
        r["need"] = sum(shot_usd(s, model)[1] for s in r["todo"])
        say("Nabídka %s: %s · %s" % (r["folder"].upper(), r["brief"]["offer"]["name"], estimate(r["todo"], model)))
        say("  %s: %s" % (r["folder"], ", ".join("%s (%s)" % (s["slug"], r["looks"].get(s["slug"]) or "scéna") for s in r["todo"])))
    todo, need = [s for r in rows for s in r["todo"]], sum(r["need"] for r in rows)
    if len(rows) > 1:
        say("Všechny %d nabídky: %s" % (len(rows), estimate(todo, model)))
    if a.dry_run:
        if need > a.max_usd:
            say("Pozor: odhad je nad limitem --max-usd %s. Vyber ukázky přes --only." % _usd(a.max_usd))
        return say("Zkouška nanečisto: nic se neposlalo a nic nestálo.")
    if need > a.max_usd:
        raise Stop("Běh může stát až %s, limit --max-usd je %s. Vyber ukázky přes --only, nebo zvyš --max-usd."
                   % (_usd(need), _usd(a.max_usd)))
    left = key_remaining(load_key()[0])
    if left is not None and left < need:
        raise Stop("Na klíči zbývá %s, všechny nabídky můžou stát až %s. Zvyš limit klíče na "
                   "https://openrouter.ai/settings/keys, nebo vyber ukázky přes --only." % (_usd(left), _usd(need)))
    budget = a.max_usd
    for r in rows:
        if r["todo"]:
            run_one(Namespace(**dict(vars(a), brief=str(r["path"]), out=str(r["path"].parent), max_usd=budget,
                                     only=[",".join(s["slug"] for s in r["todo"])] if want else None)))
            budget -= r["need"]
