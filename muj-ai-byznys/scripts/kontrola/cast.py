#!/usr/bin/env python3
"""The one door for muj-ai-byznys-plan.md chunks (integrated plan 2026-12-01 §3): storage, regions and state here;
the step flow and every printed sentence in krok.py. A chunk runs from `<!-- cast: <id> -->` to the next marker.

python3 cast.py krok PLAN CAST [--stranka HTML]: the step is always <plan dir>/muj-ai-byznys-krok.md; exit 2 before
    any write, saves, checks, prints ONE next action. python3 cast.py dalsi PLAN [--odeslano CAST]: resume, line 1 =
    chunk id | report | hotovo, read-only without --odeslano. Exit 0 ok · 1 fix · 2 wrong command · 3 checker crash.
State muj-ai-byznys-stav.json: {cast: {zkontrolovano, cizi?, odeslano, zastarala?, hotova, zbyva}, "_ceka": [ids
printed for chat; the next krok call for another id marks them sent], "_konec": {od, kolo, vynechana?}}.
"""
import argparse, json, os, re, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from karty import tucne  # noqa: E402
import cesty  # noqa: E402
from cesty import SKILL, STRANKA, ZDROJE, cerstve, stranka_starsi, tabulka, zdroje  # noqa: E402,F401
from nacti import Prikaz, nacti  # noqa: E402

MARKER_RE = re.compile(r"^<!-- cast: (\S+) -->[ \t]*$")
STAV, CEKA, KONEC = "muj-ai-byznys-stav.json", "_ceka", "_konec"
PREHLED, REPORT = "prehled", "report"
PLAN_MD, KROK_MD = "muj-ai-byznys-plan.md", "muj-ai-byznys-krok.md"
MAX_KOL = 2  # page-fix rounds after prehled (konec-planu.md, krok 1)


def znacka(cast_id):
    return "<!-- cast: %s -->" % cast_id


def useky(lines):
    """[(chunk id, start, end)] of the marked regions, 0-based line indexes, the marker line included."""
    starts = [(i, m.group(1)) for i, l in enumerate(lines) for m in [MARKER_RE.match(l)] if m]
    return [(cid, i, starts[k + 1][0] if k + 1 < len(starts) else len(lines)) for k, (i, cid) in enumerate(starts)]


def rozsah(lines, cast_id):
    """(start, end, marked): the chunk's region; a plan with no markers is the whole file (marked False)."""
    found = useky(lines)
    if not found:
        return 0, len(lines), False
    for cid, a, b in found:
        if cid == cast_id:
            return a, b, True
    raise Prikaz("část %s v plánu není: nejdřív ji ulož přes cast.py krok" % cast_id)


def oblast(plan_text, cast_id):
    lines = plan_text.splitlines()
    a, b, _ = rozsah(lines, cast_id)
    return "\n".join(lines[a:b])


def mista(found, lines, cast_id, src, n_body, lead):
    """Plan findings → (finding, krok.md line | None, place, quote, other part | None) (C3): region start + marker −
    stripped leading blank lines (`lead` = (stripped, own marker)); another part's line keeps its plan place."""
    a, marks, out = rozsah(lines, cast_id)[0], useky(lines), []
    for f in found:
        j, k, cizi = f.radek - a - 2, None, None
        if f.radek == 0:
            misto, q = f.ukazka, ""
        elif 0 <= j < n_body or (j == -1 and lead[1]):
            k = lead[0] + lead[1] + j + 1
            q = next((c for c in (f.ukazka, f.ukazka.replace("**", "")) if c and c in src[k - 1]), src[k - 1].strip())
            misto = "ř. %d" % k
        elif a < f.radek <= a + n_body + 2:
            misto, q = "celý krok", ""
        else:
            cizi = next((cid for cid, s, e in marks if s < f.radek <= e), None) or "plán"
            misto, q = ("část %s, ř. %d" % (cizi, f.radek) if cizi != "plán" else "plán, ř. %d" % f.radek), f.ukazka
        out.append((f, k, misto, q, cizi))
    return out


def retez():
    """Chunk ids in chain order, from the generated check file."""
    return [c["id"] for c in nacti()["chunks"]]


def over(cast_id):
    ids = retez()
    if cast_id not in ids:
        raise Prikaz("neznámá část %r, platné: %s" % (cast_id, ", ".join(ids)))
    return cast_id


def _zapis(path, text):
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix="." + path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def doc(plan_path):
    """The whole state file ({} when missing or broken; a broken entry is dropped, never a crash after a save)."""
    try:
        d = json.loads(Path(plan_path).with_name(STAV).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in d.items() if isinstance(v, dict) or k == CEKA} if isinstance(d, dict) else {}


def zapis_stav(plan_path, d):
    _zapis(Path(plan_path).with_name(STAV), json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def stav(plan_path):
    """Chunk entries only, in first-save order."""
    return {k: v for k, v in doc(plan_path).items() if isinstance(v, dict) and not k.startswith("_")}


def ceka(d):
    c = d.get(CEKA) or []
    return [c] if isinstance(c, str) else list(c)


def telo(cast_id, text):
    """(body lines as saved, 1 when the text starts with its own marker); a wrong command raises before any write."""
    over(cast_id)
    body, own = tucne(text.strip("\n").splitlines(), nacti()), 0
    if body and MARKER_RE.match(body[0]) and MARKER_RE.match(body[0]).group(1) == cast_id:
        body, own = body[1:], 1
    if any(MARKER_RE.match(l) for l in body):
        raise Prikaz("text části %s obsahuje značku jiné části: ulož každou část zvlášť" % cast_id)
    return body, own


def uloz_plan(path, cast_id, body):
    """Write `body` as chunk `cast_id` (replace its region, else insert before the next later chunk, else append);
    the plan only, never the state. True when the plan already held prehled."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    region = [znacka(cast_id)] + body + [""]
    found = useky(lines)
    hit = next(((a, b) for cid, a, b in found if cid == cast_id), None)
    if hit is None:
        chain = retez()
        later = [a for cid, a, _ in found if cid in chain and chain.index(cid) > chain.index(cast_id)]
        at = min(later) if later else len(lines)
        if at == len(lines) and lines and lines[-1].strip():
            region = [""] + region
        hit = (at, at)
    lines[hit[0]:hit[1]] = region
    _zapis(path, "\n".join(lines).rstrip("\n") + "\n")
    return any(cid == PREHLED for cid, _, _ in found)


def po_ulozeni(d, cast_id, had_prehled, stale=True):
    """State after saving `cast_id`: its `odeslano` stays; any other save marks a saved prehled stale (it copies the
    parts), with a new count only for a sent prehled so its fix rounds stay capped. stale=False: a page fix."""
    d[cast_id] = {"zkontrolovano": 0, "odeslano": False, **d.get(cast_id, {})}
    if cast_id == PREHLED:
        d[cast_id].pop("zastarala", None)
    elif had_prehled and stale:
        p = d.get(PREHLED, {})
        d[PREHLED] = dict(p, odeslano=False, zastarala=True, **({"zkontrolovano": 0} if p.get("odeslano") else {}))
    return d


def pred_ulozenim(path, cast_id, stranka=None):
    """(state before saving `cast_id`: chunks waiting for chat that another id marks sent, its count reset when it
    was accepted; kind of save: oprava = a page fix in the end flow, zmena = after the plan was done, else novy)."""
    d = doc(path)
    waiting = ceka(d)
    for x in waiting:
        if x != cast_id and isinstance(d.get(x), dict):
            d[x]["odeslano"] = True
    d.pop(CEKA, None)
    d.update({CEKA: [cast_id]} if cast_id in waiting else {})
    p = d.get(PREHLED) if isinstance(d.get(PREHLED), dict) else {}
    druh = "oprava" if okno(d, path, stranka) else \
        "zmena" if cast_id != PREHLED and (p.get("odeslano") or p.get("hotova")) else "novy"
    if isinstance(d.get(cast_id), dict) and d[cast_id].get("hotova"):
        d[cast_id]["zkontrolovano"] = 0
        d[cast_id].pop("cizi", None)
    return d, druh


def uloz(plan_path, cast_id, text):
    """Save `text` as chunk `cast_id` with no check (the web runner's save)."""
    body = telo(cast_id, text)[0]
    had = uloz_plan(plan_path, cast_id, body)
    zapis_stav(plan_path, po_ulozeni(doc(plan_path), cast_id, had))


def zkontroluj_cast(plan_text, cast_id, **kw):
    """Findings for one chunk, line numbers of the whole plan file; kw = dukazy, zdroje as in plan_kontrola."""
    import plan_kontrola  # here, so plan_kontrola can import this module's region helpers
    return plan_kontrola.zkontroluj(plan_text, cast=over(cast_id), **kw)


def okno(d, plan_path, stranka=None):
    """True while the end flow runs: prehled accepted and sent, no page or PDF written since, not given up. A save
    then is a page fix (konec-planu.md, krok 1), never the person's change."""
    k, p = d.get(KONEC), d.get(PREHLED)
    return (isinstance(k, dict) and isinstance(p, dict) and bool(p.get("odeslano")) and not k.get("vynechana")
            and not cerstve(k.get("od", 0), plan_path, stranka))


def pristi(plan_path, stranka=None, d=None):
    """The one next-step rule: (first unsent chain chunk | REPORT | None, akce ∈ napis/znovu/posli/report/hotovo).
    An accepted, unsent chunk is sent from the plan; REPORT while the page is missing or older, unless the end flow
    gave it up (MAX_KOL page-fix rounds, or a PDF written without it)."""
    d, p = doc(plan_path) if d is None else d, Path(plan_path)
    saved = {cid for cid, _, _ in useky(p.read_text(encoding="utf-8").splitlines())} if p.is_file() else set()
    for c in nacti()["chunks"]:
        st = d.get(c["id"]) if isinstance(d.get(c["id"]), dict) else {}
        if c.get("when") or st.get("odeslano"):
            continue
        if c["id"] not in saved:
            return c["id"], "napis"
        return c["id"], "znovu" if st.get("zastarala") or not st.get("hotova") else "posli"
    k = d.get(KONEC) if isinstance(d.get(KONEC), dict) else {}
    if cesty.stranka(p, stranka).is_file() and not stranka_starsi(p, stranka):
        return None, "hotovo"
    if k.get("vynechana") or k.get("kolo", 0) >= MAX_KOL or ("od" in k and cerstve(k["od"], p, stranka)):
        return None, "hotovo"
    return REPORT, "report"


def dal(plan_path, d, stranka=None):
    """(accepted unsent chunks to send now, then pristi's (id, akce)), with `d` marking what is already sent."""
    d, posli = {k: dict(v) if isinstance(v, dict) else v for k, v in d.items()}, []
    while True:
        nxt, akce = pristi(plan_path, stranka, d)
        if akce != "posli":
            return posli, nxt, akce
        posli.append(nxt)
        d[nxt]["odeslano"] = True


def dalsi(plan_path, odeslano=None, stranka=None):
    """pristi()'s chunk id; `odeslano` first marks that chunk sent (harness and resume only)."""
    if odeslano:
        d = doc(plan_path)
        d[over(odeslano)] = {"zkontrolovano": 0, "odeslano": False, **d.get(odeslano, {}), "odeslano": True}
        rest = [c for c in ceka(d) if c != odeslano]
        d.pop(CEKA, None)
        d.update({CEKA: rest} if rest else {})
        zapis_stav(plan_path, d)
    return pristi(plan_path, stranka)[0]


class _Ap(argparse.ArgumentParser):
    def error(self, message):
        raise Prikaz(message)


def main(argv=None):
    import krok  # the CLI dispatch is the only import of krok.py here
    ap = _Ap(prog="cast.py")
    sub = ap.add_subparsers(dest="cmd", required=True, parser_class=_Ap)
    k = sub.add_parser("krok")
    for arg in ("plan", "cast"):
        k.add_argument(arg)
    for arg in ("--dukazy", "--zdroje", "--stranka"):
        k.add_argument(arg)
    d = sub.add_parser("dalsi")
    d.add_argument("plan")
    d.add_argument("--odeslano")
    d.add_argument("--stranka")
    try:
        a = ap.parse_args(argv)
        return {"krok": krok.cli_krok, "dalsi": krok.cli_dalsi}[a.cmd](a)
    except Prikaz as e:
        print(krok.spatny_prikaz(e))
        return 2
    except Exception as e:  # noqa: BLE001  a crash must never read as „fix needed“
        print(krok.nic_neulozeno(e))
        return 3


if __name__ == "__main__":
    sys.exit(main())
