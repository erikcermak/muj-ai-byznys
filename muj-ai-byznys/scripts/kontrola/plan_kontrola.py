#!/usr/bin/env python3
"""The one check engine for a plan chunk (plan 2026-11-30 §4, W4 C1/C2): the skill and the web runner run this code
through cast.py (`zkontroluj_cast`, `cast.py krok`); this CLI stays for a whole-file check.

python3 plan_kontrola.py PLAN.md [--cast <chunk id>] [--dukazy evidence.jsonl] [--zdroje DIR] [--json]
Exit 0 = pass (warnings allowed) · 1 = errors · 2 = wrong command (path, unknown --cast) · 3 = checker crash.
Text output (`vypis`): at most 40 Czech `CHYBA <kód> ř. N: „…“ → oprav: …` lines; on the first check also the
warnings, the judgement checklist and the usudek.json `prvniPohled` lines.
API: zkontroluj(text, *, dukazy=(), zdroje=None, cast=None, poradi=()) -> [Nalez], line numbers of `text`. With
`cast` only that chunk's region is checked (no `<!-- cast: … -->` markers: the whole text, plus a warning), plus the
cross-part facts (fakta.py) that chunk owns; cast=None is the whole-plan pass with every fact. `poradi` = chunk ids in
first-save order (fakta.py). With `cast`, V-STRANKA runs the renderer's card readers on that chunk (report/ulozeni.py);
P-ZAPIS fails a number in English or German form (tvary.zapis). Line rules and card rows come from data (nacti.py);
code tables remain until the manifest has a slot marker and source-row keys: karty.VOLNE and the part, row and tile
labels behind fakta.py (ARCH-5).
"""
import argparse, json, sys
from collections import namedtuple
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cast import rozsah, useky, znacka  # noqa: E402
from castky import r12  # noqa: E402
from dukazy import Stranky, nacti_dukazy, zkontroluj_dukazy  # noqa: E402,F401  (nacti_dukazy: runner import)
from fakta import nalezy as fakta  # noqa: E402
from karty import delky, pocty, prirad, radky_karet  # noqa: E402
from nacti import ChybiData, Prikaz, nacti  # noqa: E402,F401
from pravidla import trh, zkontroluj_pravidla  # noqa: E402
from radky import Plan  # noqa: E402
from tvary import zapis  # noqa: E402

Nalez = namedtuple("Nalez", "kod uroven radek ukazka oprava")
MAX_LINES = 40
USUDEK = Path(__file__).resolve().parent / "usudek.json"
POHLED_RADKY, POHLED_ZNAKY = 12, 1500


def _cast(data, cast):
    if cast is None:
        return None
    for c in data["chunks"]:
        if c["id"] == cast:
            return c
    raise Prikaz("neznámá část %r, platné: %s" % (cast, ", ".join(c["id"] for c in data["chunks"])))


def _kandidati(data, chunk):
    """Card sections a region may hold, in lesson order: a chunk's own lessons and parts, else every one."""
    if chunk is None:
        return [s for s in data["sections"] if not s.get("numbered")] + data["parts"]
    les = chunk.get("lekce", [])
    own = sorted((s for s in data["sections"] if s["lekce"] in les), key=lambda s: (les.index(s["lekce"]), s["poradi"]))
    return own + [p for p in data["parts"] if p["part"] in chunk.get("makes", [])]


def _patri(chunk):
    if chunk is None:
        return lambda s: True
    les, makes = chunk.get("lekce", []), chunk.get("makes", [])
    return lambda s: s.get("lekce") in les if "lekce" in s else s.get("part") in makes


def _v1(lines, data, own, chunk, numbered, zdroje, pokus):
    """V1 + V-POCET on one region: candidates of chunk `own` (None: every lesson except numbered cards, which only
    the `numbered` chunk's own lessons add), reports only `chunk`'s sections."""
    plan = Plan("\n".join(lines))
    pool = _kandidati(data, own)
    if own is None and numbered is not None:
        pool += [s for s in _kandidati(data, numbered) if s.get("numbered")]
    hits = prirad(plan, pool, _patri(chunk))
    lessons = chunk.get("lekce", []) if chunk else {s.get("lekce") for _, s, _ in hits}
    out = radky_karet(plan, hits, Nalez, zdroje, pokus)
    return out + pocty(plan, hits, data["sections"], data["counts"], lessons, Nalez)


def _karty(lines, data, chunk, zdroje, pokus):
    """A lesson's sections are matched only inside its own chunk's region (unmarked text: against every lesson in
    lesson order, reporting only the chunk's own)."""
    marks = useky(lines)
    if chunk is not None or not marks:
        return _v1(lines, data, chunk if marks else None, chunk, chunk, zdroje, pokus)
    by_id = {c["id"]: c for c in data["chunks"]}
    out = []
    for own, a, b in [(None, 0, marks[0][1])] + [(by_id.get(cid), a, b) for cid, a, b in marks]:
        out += [f._replace(radek=f.radek + a) for f in _v1(lines[a:b], data, own, own, None, zdroje, pokus)]
    return out


def _nalezy(text, data, chunk, dukazy, zdroje, pokus):
    plan = Plan(text)
    lessons = chunk.get("lekce", []) if chunk else []
    labels = trh_stitky(data)
    out = zkontroluj_pravidla(plan, data["rules"], lessons, Nalez, trh(plan.lines, labels) if labels else {})
    out += _karty(plan.lines, data, chunk, zdroje, pokus)
    out += delky(plan, data["limits"], Nalez)
    out += [Nalez("D2", "chyba", n, raw, "U částky dej odkaz a rok, nebo napiš „odhad“ a hned pod něj "
                  "2 podobné nabídky s odkazy na 2 různé stránky.") for n, raw in _r12(plan, data, lessons)]
    out += zkontroluj_dukazy(plan, list(dukazy), Stranky(zdroje), Nalez, trh=labels)
    out += [Nalez("P-ZAPIS", "chyba", n, raw, "Piš číslo česky: „%s“ (tisíce odděluje mezera, desetinná místa čárka, "
                  "slova česky)." % right) for n, line in enumerate(plan.lines, 1) for raw, right in zapis(line)]
    return out


def _stranka(text, cast):
    """V-STRANKA: the renderer's own card readers (report/ulozeni.py) on the saved chunk; a block the page could show
    only as plain text, or not at all, fails here instead of on the page."""
    scripts = str(Path(__file__).resolve().parent.parent)
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from report.ulozeni import chyby
    return [Nalez("V-STRANKA", "chyba", n, ukazka, oprava) for n, ukazka, oprava in chyby(text, cast)]


def trh_stitky(data):
    """All market-price row labels (lekce-kontrola.json `r12.rows`: {lesson id: [labels]}), for D4 and `mimoTrh`."""
    return sorted({lab for labs in (data["r12"].get("rows") or {}).values() for lab in labs}, key=len, reverse=True)


def _r12(plan, data, lessons):
    """R12 for the R12 lessons of this chunk. A lesson with market labels in `r12.rows` is checked only in its
    market-price text (its own price, price table and cost carry no web price); any other R12 lesson on every line."""
    les = [l for l in lessons if l in data["r12"]["lessons"]]
    rows = data["r12"].get("rows") or {}
    if not les:
        return []
    bad = r12(plan.lines)
    if not all(l in rows for l in les):
        return bad
    market = trh(plan.lines, sorted({lab for l in les for lab in rows[l]}, key=len, reverse=True))

    def inside(n, raw):
        at = plan.lines[n - 1].find(raw)
        return any(a <= at < b for a, b in market.get(n - 1, ()))
    return [(n, raw) for n, raw in bad if inside(n, raw)]


def zkontroluj(text, *, dukazy=(), zdroje=None, cast=None, poradi=(), pokus=1):
    """All findings for one chunk (or the whole plan), sorted by line. `dukazy` = evidence rows; `zdroje` = the
    saved-pages folder; `poradi` = first-save order of the chunks; `pokus` = the step's check number (zdroj.py). An
    unknown `cast` raises Prikaz."""
    data = nacti()
    chunk = _cast(data, cast)
    lines = text.splitlines()
    a, b, marked = rozsah(lines, cast) if cast else (0, len(lines), True)
    out = [] if marked else [Nalez("CAST", "varování", 1, znacka(cast), "Plán nemá značky částí, kontroluju celý "
                                   "soubor: každou část ukládej přes cast.py krok.")]
    found = _nalezy("\n".join(lines[a:b]), data, chunk, dukazy, zdroje, pokus)
    out += [f._replace(radek=f.radek + a) if f.radek else f for f in found]  # radek 0 = a file-level note (D0)
    out += fakta(lines, data["chunks"], cast, Nalez, poradi)  # cross-part facts read the whole plan, own line numbers
    out += _stranka(text, cast) if cast else []
    return sorted(set(out), key=lambda f: (f.radek, f.kod, f.ukazka))


def _usudek():
    return json.loads(USUDEK.read_text(encoding="utf-8"))


def usudek(cast):
    doc = _usudek()
    return doc["vzdy"] + doc.get(cast or "", [])


def prvni_pohled(cast, radky):
    """`ř. N: „…“` for the step lines whose row label usudek.json `prvniPohled[cast]` names; [] without the key.
    `radky` = [(krok.md line, saved line)]."""
    try:
        labels = _usudek().get("prvniPohled", {}).get(cast or "", [])
    except (OSError, ValueError, AttributeError):
        return []
    out, size = [], 0
    for n, line in radky:
        if any("**%s:**" % lab in line for lab in labels) and len(out) < POHLED_RADKY:
            row = "ř. %d: „%s“" % (n, line.strip())
            if size + len(row) > POHLED_ZNAKY:
                break
            out.append(row)
            size += len(row)
    return out


def _radek(slovo, akce, f, kde):
    return "%s %s %s%s → %s: %s" % (slovo, f.kod, kde(f), ": „%s“" % f.ukazka if f.ukazka else "", akce, f.oprava)


def _otazky(cast):
    try:
        return usudek(cast)
    except (OSError, ValueError, KeyError, TypeError):  # a broken usudek.json drops the checklist, not the check
        return []


def vypis(found, cast, notes, *, prvni=True, kde=None, akce=None, pohled=()):
    """CHYBA lines, then (first check only) warnings, `notes`, the judgement header + checklist and the first-look
    lines. `kde(f)` = the printed place, default `ř. <plan line>`; `akce(f)` = the CHYBA order, default „oprav“."""
    kde, akce = kde or (lambda f: "ř. %d" % f.radek), akce or (lambda f: "oprav")
    errs = [f for f in found if f.uroven == "chyba"]
    warns = [f for f in found if f.uroven != "chyba"]
    rows = [_radek("CHYBA", akce(f), f, kde) for f in errs[:MAX_LINES]]
    if len(errs) > MAX_LINES:
        rows.append("… a dalších %d" % (len(errs) - MAX_LINES))
    rows += [_radek("Varování", "zkontroluj", f, kde) for f in warns[:MAX_LINES]] if prvni else []
    rows += notes
    otazky = _otazky(cast) if prvni else []
    if otazky:
        rows += ["Posuď v přemýšlení, do chatu nepiš:"] + ["• " + q for q in otazky]
    if prvni:
        rows += ["Řádky na první pohled:"] + list(pohled) if pohled else []
    return "\n".join(rows)


def vstupy(dukazy=None, zdroje=None):
    """kw for zkontroluj from the CLI paths. A missing evidence file is no rows (every link D1); a missing pages
    folder is no saved pages."""
    kw = {"dukazy": nacti_dukazy(dukazy)}
    if zdroje and Path(zdroje).is_dir():
        kw["zdroje"] = Path(zdroje)
    return kw


def spust(fn):
    """Exit-code policy of every check CLI: Prikaz → 2, any other exception → 3 (never 1, which means findings)."""
    try:
        return fn()
    except Prikaz as e:
        print("Špatný příkaz: %s" % e, file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001  a crash must never read as „errors found“
        print("Kontrola spadla (%s: %s)." % (type(e).__name__, e), file=sys.stderr)
        return 3


def _main(a):
    p = Path(a.plan)
    if not p.is_file():
        raise Prikaz("plán neexistuje: %s" % p)
    found = zkontroluj(p.read_text(encoding="utf-8"), cast=a.cast, **vstupy(a.dukazy, a.zdroje))
    if a.json:
        print(json.dumps([f._asdict() for f in found], ensure_ascii=False, indent=1))
    else:
        ok = not any(f.uroven == "chyba" for f in found)
        print(vypis(found, a.cast, ["Kontrola kódem prošla." if ok else "Oprav to a spusť kontrolu znovu."]))
    return 1 if any(f.uroven == "chyba" for f in found) else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="plan_kontrola.py")
    ap.add_argument("plan")
    ap.add_argument("--cast")
    ap.add_argument("--dukazy")
    ap.add_argument("--zdroje")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    return spust(lambda: _main(a))


if __name__ == "__main__":
    sys.exit(main())
