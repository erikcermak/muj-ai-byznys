"""The image plan of all 3 offers: folders a/, b/, c/ side by side, each with its own brief.json, and its 1 photo door.

1 brief = 1 offer, so every amount on an image stays verbatim from that offer. Invariant: every brief is
checked, names its `product`, has a feed and a story ad, and the high estimate of the whole plan fits --max-usd and the key limit
before the first paid call; each offer then runs as its own brief on the 1 budget of the plan (obrazky_rozpocet.py).
fotky(): every paid run of the plan's photo folder ends with exactly 1 line for the person (owner run 2026-12-05); the
ways' and products' photos follow the ads (obrazky_moznosti_foto.po_reklamach).
"""
import contextlib, sys
from argparse import Namespace
from pathlib import Path

from obrazky_beh import estimate, shot_usd
from obrazky_klic import key_remaining, load_key
from obrazky_openrouter import Stop, _usd, check_model
from obrazky_rozpocet import otevri
from obrazky_pokryti import ADS, OBRAZKY, missing, nacti, offer_folder, rezim, vyber  # noqa: F401  ADS re-exported

FOLDERS = ("a", "b", "c")


def plan(root, shots, rychly=False):
    """[{folder, path, brief, shots}] of every offer folder under root; Stop lists every problem at once."""
    rows, err = [], []
    for f in FOLDERS:
        p = Path(root).expanduser() / f / "brief.json"
        if not p.is_file():
            continue
        try:
            b = nacti(p, rychly)
        except Stop as s:
            err.append("%s/brief.json: %s" % (f, s))
            continue
        bad = offer_folder(f, b, rychly)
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
    """Prints every offer's images and price, refuses a plan over the limit, then draws a, b, c in turn; `--rychly`
    draws only each offer's ads (obrazky_pokryti.rychle), no GIFs."""
    quick = getattr(a, "rychly", False)
    from obrazky_klic import model as zvoleny
    (model, a.zdroj), rows = ((check_model(a.model), "zadaný") if getattr(a, "model", None) else zvoleny()), plan(a.brief, shots, quick)
    a.model = model
    if a.gifs_only:
        return [run_one(Namespace(**dict(vars(a), brief=str(r["path"]), out=str(r["path"].parent)))) for r in rows]
    want = vyber(a.only, [s["slug"] for r in rows for s in r["shots"]], quick)
    unknown = sorted(want - {s["slug"] for r in rows for s in r["shots"]})
    if unknown:
        raise Stop("V žádném briefu není ukázka: " + ", ".join(unknown))
    if a.dry_run:
        return _kresli(a, rows, want, model, None, run_one, say)
    with otevri(a.brief, a.brief, quick, a.max_usd) as a.rozpocet:  # the door reads its brakes after the run
        _kresli(a, rows, want, model, a.rozpocet, run_one, say)


def _kresli(a, rows, want, model, rozpocet, run_one, say):
    quick = getattr(a, "rychly", False)
    for r in rows:
        r["todo"] = r["shots"] if quick else [s for s in r["shots"] if not want or s["slug"] in want]
        if rozpocet and not (want and not quick):
            r["todo"] = [s for s in r["todo"] if not rozpocet.hotova(r["path"].parent, s, model, a.quality)]
        r["need"] = sum(shot_usd(s, model)[1] for s in r["todo"])
        if not r["todo"]:
            say("Nabídka %s: fotky už jsou hotové, znovu se neplatí." % r["folder"].upper())
            continue
        say("Nabídka %s: %s · %s" % (r["folder"].upper(), r["brief"]["offer"]["name"], estimate(r["todo"], model)))
        say("  %s: %s" % (r["folder"], ", ".join("%s (%s)" % (s["slug"], r["looks"].get(s["slug"]) or "scéna") for s in r["todo"])))
    todo, need = [s for r in rows for s in r["todo"]], sum(r["need"] for r in rows)
    if not todo:
        return None
    if len(rows) > 1:
        say("Všechny %d nabídky: %s" % (len(rows), estimate(todo, model)))
    if a.dry_run:
        if need > a.max_usd:
            say("Pozor: odhad je nad limitem --max-usd %s. Vyber ukázky přes --only." % _usd(a.max_usd))
        if quick:
            say(vejde(todo, need, a.max_usd))
        return say("Zkouška nanečisto: nic se neposlalo a nic nestálo.")
    if need > a.max_usd:
        raise Stop("Běh může stát až %s, limit --max-usd je %s. Vyber ukázky přes --only, nebo zvyš --max-usd."
                   % (_usd(need), _usd(a.max_usd)))
    nejmin = min(shot_usd(s, model)[1] for s in todo)
    rozpocet.over(nejmin)
    left = key_remaining(load_key())
    if left is not None and left < need:
        raise Stop("Na klíči zbývá %s, všechny nabídky můžou stát až %s. Zvyš limit klíče na "
                   "https://openrouter.ai/settings/keys, nebo vyber ukázky přes --only." % (_usd(left), _usd(need)))
    for r in rows:
        if r["todo"]:
            if rozpocet.zbyva() < max(nejmin, rozpocet.nejvyssi(model)):
                say("Zastavuji u nabídky %s: další fotka by překročila limit." % r["folder"].upper())
                break
            run_one(Namespace(**dict(vars(a), brief=str(r["path"]), out=str(r["path"].parent), rozpocet=rozpocet,
                                     only=[",".join(s["slug"] for s in r["todo"])] if want and not quick else None)))


def vejde(todo, need, limit):
    """The Rychlý dry-run verdict: how many pictures, their high estimate and whether it fits --max-usd."""
    return "Rychlý: %d obrázků, nejvýš %s, limit --max-usd %s: %s." % (
        len(todo), _usd(need), _usd(limit), "vejde se" if need <= limit else "NEVEJDE SE")


KREDIT = "openrouter.ai/settings/credits"
LIMIT = "openrouter.ai/settings/keys"
T = {
    "cs": {"vse": "Fotky: %d z %d.", "cast": "Fotky: %d z %d, %s", "nic": "Fotky nevznikly: %s",
           "limit": ("další by přešla limit %s.", "limit %s na fotky k tomuhle plánu je vyčerpaný."),
           "brzda": ("další jsem neobjednal: %s.", "%s."), "jine": ("zbytek se nepovedl a zůstal nakreslený.",
                                                                  "žádná se nepovedla, obrázky zůstaly nakreslené."),
           "mrtvy": "klíč nefunguje. Vytvoř nový na openrouter.ai/keys a vlož ho do souboru %s.",
           "dosel": "na klíči došel kredit. Dobij ho na %s, nebo zvyš limit klíče na %s." % (KREDIT, LIMIT),
           "402": "na OpenRouteru nemáš kredit. Dobij ho na %s." % KREDIT,
           "malo": "na klíči zbývá %s, fotky můžou stát až %s. Zvyš limit klíče na " + LIMIT + ".",
           "sit": "OpenRouter teď nejde spojit. Až budeš chtít, napiš „fotky“.", "odkud": " Klíč jsem vzal ze souboru %s."},
    "sk": {"vse": "Fotky: %d z %d.", "cast": "Fotky: %d z %d, %s", "nic": "Fotky nevznikli: %s",
           "limit": ("ďalšia by prekročila limit %s.", "limit %s na fotky k tomuto plánu je vyčerpaný."),
           "brzda": ("ďalšie som radšej neobjednal.", "radšej som ich neobjednal."),
           "jine": ("zvyšok sa nepodaril a ostal nakreslený.", "žiadna sa nepodarila, obrázky ostali nakreslené."),
           "mrtvy": "kľúč nefunguje. Vytvor nový na openrouter.ai/keys a vlož ho do súboru %s.",
           "dosel": "na kľúči došiel kredit. Dobi ho na %s alebo zvýš limit kľúča na %s." % (KREDIT, LIMIT),
           "402": "na OpenRouteri nemáš kredit. Dobi ho na %s." % KREDIT,
           "malo": "na kľúči zostáva %s, fotky môžu stáť až %s. Zvýš limit kľúča na " + LIMIT + ".",
           "sit": "OpenRouter sa teraz nedá spojiť. Keď budeš chcieť, napíš „fotky“.", "odkud": " Kľúč som vzal zo súboru %s."},
}


class _Tee:
    """stdout as it is, plus a copy: the per-picture errors carry their HTTP code („(402)“)."""

    def __init__(self, out):
        self.out, self.text = out, []

    def write(self, x):
        self.text.append(x)
        return self.out.write(x)

    def flush(self):
        self.out.flush()


def fotky(a, run_one, say):
    """The plan's 1 photo door: with a key the paid run goes, then exactly 1 line for the person, printed last and saved as
    `_fotky` in muj-ai-byznys-stav.json (`fotky` is the person's „ne“); no key ever given or a „ne“ = no line, nothing
    bought. Exit 0 either way. Dry runs, GIFs and briefs outside the plan's photo folder run as they are."""
    p = Path(a.brief).expanduser().resolve()
    root = p if p.is_dir() else p.parent.parent
    if a.dry_run or a.gifs_only or root.name != OBRAZKY or not (p.is_dir() or p.name == "brief.json"):
        return run_one(a)
    import obrazky_klic as k
    from obrazky_kopie import PREVZATO
    from obrazky_rychle import jazyk
    from stav_planu import PLAN_MD, doc, fotky as souhlas, zapis_stav
    plan = root.parent / PLAN_MD
    try:
        t = T[jazyk(plan.read_text(encoding="utf-8"))]
    except OSError:
        t = T["cs"]
    line, d = "", doc(plan)
    byly = set(d.get("_fotky", {}).get("slozky", [])) if isinstance(d.get("_fotky"), dict) else set()
    slozky = None if p.is_dir() else sorted(byly | {p.parent.name})  # Úplný runs a, b, c one by one: count those so far
    if k.where() != "claude.ai" and souhlas(plan):
        k.prepare_env(open_new=False)
        ok, why = k.has_key()
        if ok or not why.endswith(k.KLIC_NENI):
            line = _beh(a, root, run_one, t, k, slozky) if ok else t["nic"] % (why + ".")
            line += t["odkud"] % PREVZATO[0] if ok and PREVZATO and line else ""
    with contextlib.suppress(OSError):
        d = doc(plan)
        d["_fotky"] = {"radek": line, **({"slozky": slozky} if slozky else {})}
        zapis_stav(plan, d)
    if line:
        say(line)


def _beh(a, root, run_one, t, k, slozky=None):
    """The paid run and its 1 line, from the key's credit, the pictures on disk and the plan's budget brakes."""
    from obrazky_prompty import shots
    try:
        left = k.key_remaining(k.load_key())
    except Stop as e:
        st = getattr(e, "status", 0)
        return t["nic"] % (t["mrtvy"] % k.ENV_FILE if st == 401 else t["sit"] if st is None else str(e).splitlines()[0])
    if left is not None and left <= 0:
        return t["nic"] % t["dosel"]
    tee, err = _Tee(sys.stdout), None
    with contextlib.redirect_stdout(tee):
        try:
            run_one(a)
        except Stop as e:
            err = e
    seen = "".join(tee.text) + str(err or "")
    from obrazky_moznosti_foto import po_reklamach
    po, po_proc = po_reklamach(a, root, slozky, seen)  # before the re-check: 1 broken brief never costs the ways
    try:
        rows = [r for r in plan(root, shots, rezim(a.brief, a.out, getattr(a, "rychly", False)))
                if slozky is None or r["folder"] in slozky]
        m = getattr(a, "model", None) or k.model()[0]
    except Stop as e:
        return t["nic"] % str(e).splitlines()[0].rstrip(".") + "." + po
    ma = [(s, any(r["path"].parent.glob(s["file"] + ".[pjw]*"))) for r in rows for s in r["shots"]]
    chybi, n, total = [s for s, ok in ma if not ok], sum(ok for _, ok in ma), len(ma)
    if not chybi:
        return t["vse"] % (n, total) + po + po_proc
    r, need = getattr(a, "rozpocet", None), sum(shot_usd(s, m)[1] for s in chybi)
    proc, i = (r.proc() if r else None), int(not n)  # i: the wording for no photo at all
    if "(401)" in seen:
        why = t["mrtvy"] % k.ENV_FILE
    elif "(402)" in seen:
        why = t["402"]
    elif proc:
        why = t["brzda"][i] % proc if "%s" in t["brzda"][i] else t["brzda"][i]
    elif r and r.zbyva() < min(shot_usd(s, m)[1] for s in chybi):
        why = t["limit"][i] % _usd(min(r.strop, a.max_usd)).replace(",00 ", " ")
    elif left is not None and left < need:
        why = t["malo"] % (_usd(left), _usd(need))
    else:
        why = str(err).splitlines()[0].rstrip(".") + "." if err and not n else t["jine"][i]
    return (t["cast"] % (n, total, why) if n else t["nic"] % why) + po
