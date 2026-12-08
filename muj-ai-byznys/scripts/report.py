"""The report door: `report.py extract|render|kratce|check PLAN.md --out DIR [--obrazky DIR] [--hosted|--standalone]
[--dukazy FILE] [--zdroje DIR] [--hledani FILE]`; --dukazy/--zdroje default to the plan folder's
muj-ai-byznys-zdroje/{evidence.jsonl,} when they exist (cesty.zdroje, the door's rule).

extract writes OUT/report.json (the page model); render builds the page from PLAN.md every time (a hand-edited
report.json never reaches it) into a temp folder inside OUT, runs check on it and only then moves OUT/img/,
OUT/prehled.html and OUT/report.json into place, so neither a failing page nor its model is ever served (SEC-5); check
holds every contract page present in OUT (prehled.html, kratce.html) to report/kontrakt.json, traces every number and
link back to the plan, covers the rozhrani §3 include list and runs the plan's fact rules; exit = the worst page's.
A card whose source part is missing renders as a „Doplníš“ stub; the check excuses that card with 1 warning. A card the
renderer cannot read but whose parts are there shows the plan's own text, and a score „(8 z 10)“ is cut: 1 warning each,
printed by extract and render alike.
kratce, and render --hosted, with a link source: a link without a saved page or search hit becomes plain text, 1 warning each; check
still fails any live link without one. A --zdroje folder that does not exist means no saved pages (1 warning).
kratce renders the short version OUT/kratce.html (report/kratce.py + kratce_html.py, kontrakt.json "kratce") from the
same page model, through the same temp folder and check gate (`over.check(page="kratce")`); a slot the plan cannot
fill is left out with 1 warning (in Rychlý a lost core section is exit 1 with its fix line, report/uplnost.py), a
calendar date never reaches it (ruling 7). Rychlý without any picture: code draws the free set first (uplnost.dokresli); in
both modes code draws the 10 ways again (uplnost.moznosti). It never publishes an unchecked page: with a plan to read,
it first deletes its own older OUT/kratce.html (SEC-1, SEC-8). Beside the page it writes OUT/kratce-obrazky.json (every
picture slot, uplnost.zaznam); a hosted page (MUJ_AI_BYZNYS_STRANKA=web, fotky.na_webu) shows each slot's photo, else
its free drawing (a lost Rychlý ad is drawn again, uplnost.dokresli_reklamy), and never fails for a picture.
Exit codes: 0 ok · 1 check found a problem (render: the page was not moved into place) · 2 the plan file is missing or
a wrong command · 3 render failure: the plan lacks a hero row or the recommended offer, or a page asset changed without
its hash.
"""
import argparse, json, os, shutil, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "kontrola"))
from cesty import zdroje as vychozi  # noqa: E402  the door's plan-folder default (one rule)
from stav_planu import rezim  # noqa: E402
from report import html, kratce, kratce_html, over, prehled, stranka, uplnost  # noqa: E402
from report.fotky import na_webu  # noqa: E402
from report.odkazy import is_join  # noqa: E402

RENDER_FAILED = 3
MODEL = "report.json"
SLOTY = "kratce-obrazky.json"
KARTA = "karta „"  # prehled.py's warnings about the full page's cards
STUB = "je jen „Doplníš“"  # prehled.py's stub warning; the check reports the same card in its own words


def _stub(w):
    return STUB in w


def _check(md, out, a, page=None):
    """Prints the check's warnings and errors; returns the exit code (0, 1, or 2 for a wrong command)."""
    kw = {"page": page} if page else {}
    try:
        errs, warns = over.check(md, out, a.plan, a.dukazy, a.zdroje, a.hledani, hosted=a.hosted, **kw)
    except over.Prikaz as e:
        print("report.py: %s" % e, file=sys.stderr)
        return 2
    for w in warns:
        print("warning: " + w)
    for e in errs:
        print(e)
    print("check: %s" % ("ok" if not errs else "%d problem(s)" % len(errs)))
    return 1 if errs else 0


def _check_all(md, a):
    """SEC-4: the full page always (a missing one is a problem), and the short page whenever it is in OUT."""
    pages = [None] + (["kratce"] if (a.out / kratce_html.SPEC["file"]).is_file() else [])
    return max(_check(md, a.out, a, p) for p in pages)


def _smaz(page):
    """SEC-1: no run of the short page, failed at any point, leaves an older one served; SEC-8: only a page this skill
    wrote (its own title) is deleted, never the person's file of the same name."""
    if page.is_file() and any("<title>%s</title>" % kratce_html.titulek(j) in page.read_text(encoding="utf-8", errors="replace") for j in ("cs", "sk")):
        page.unlink()


def _model(model, folder, name=MODEL):
    rj = folder / name
    rj.write_text(json.dumps(model, ensure_ascii=False, indent=1), encoding="utf-8")
    return rj


def _render(md, model, a):
    short = a.step == "kratce"
    tmp = Path(tempfile.mkdtemp(prefix=".render-", dir=a.out))
    try:
        pics = stranka.Pics(tmp, a.standalone)
        try:
            if short:
                k = kratce.build(model, a.obrazky or a.plan.parent, md)
                for w in k["varovani"]:
                    print("warning: " + w)
                pics_dir = a.obrazky or a.plan.parent / "muj-ai-byznys-obrazky"  # no flag is no way around the gate
                web = na_webu()
                k, sloty = uplnost.fotky_napred(k) if web else (k, uplnost.sloty(k))
                gone = uplnost.chybi(k, pics_dir, web) if rezim(a.plan) == "rychly" else []  # G6: never ok with a lost section
                if gone:
                    print("\n".join("CHYBA STRANKA: " + x for x in gone))
                    print("kratce: stránka nevznikla, %d část(i) chybí" % len(gone))
                    return 1
                doc = kratce_html.page(k, pics)
                _model(uplnost.zaznam(sloty, web), tmp, SLOTY)
            else:
                doc = stranka.page(model, pics)
        except RuntimeError as e:
            print("report.py: %s" % e, file=sys.stderr)
            return RENDER_FAILED
        pics.write()
        name = kratce_html.SPEC["file"] if short else stranka.KONTRAKT["file"]
        (tmp / name).write_text(doc, encoding="utf-8")
        rc = _check(md, tmp, a, "kratce" if short else None)
        if rc:
            for w in [] if short else filter(_stub, model["warnings"]):  # the renderer's own reason for each stub helps to read the failure
                print("warning: " + w)
            print("render: %s was not moved into place" % (a.out / name))
            return rc
        if (tmp / "img").is_dir():
            (a.out / "img").mkdir(exist_ok=True)
            for f in (tmp / "img").iterdir():
                os.replace(f, a.out / "img" / f.name)
        os.replace(_model(model, tmp), a.out / MODEL)
        if short:
            os.replace(tmp / SLOTY, a.out / SLOTY)
        os.replace(tmp / name, a.out / name)  # the page last: it links pictures that are already in place
        print("render: %s" % (a.out / name))
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # CR-11: an old Windows console cannot print „➜“
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="report.py")
    ap.add_argument("step", choices=("extract", "render", "kratce", "check"))
    ap.add_argument("plan", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--obrazky", type=Path, help="folder with a/ b/ c/ manifest.json; default = the plan's folder")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--hosted", action="store_true", help="the runner's page: pictures copied to OUT/img (also the default) and a link source is required (check, render)")
    mode.add_argument("--standalone", action="store_true", help="pictures inlined as data:")
    ap.add_argument("--dukazy", type=Path, help="evidence.jsonl for the fact rules; it backs no link (check, render)")
    ap.add_argument("--zdroje", type=Path, help="folder of saved pages with index.json (check, render)")
    ap.add_argument("--hledani", type=Path, help="zdroje-z-hledani.md of the runner (check, render)")
    a = ap.parse_args(argv)
    dukazy, zdroje = vychozi(a.plan)  # no flag: the plan folder's own evidence and pages, when they exist
    a.dukazy = a.dukazy or (dukazy if dukazy.is_file() else None)
    a.zdroje = a.zdroje or (zdroje if zdroje.is_dir() else None)
    if not a.plan.is_file():
        print("report.py: plan not found: %s" % a.plan, file=sys.stderr)
        return 2
    short, rychly = a.step == "kratce", rezim(a.plan) == "rychly"
    if short:
        _smaz(a.out / kratce_html.SPEC["file"])
        (a.out / SLOTY).unlink(missing_ok=True)
        own = a.plan.parent / "muj-ai-byznys-obrazky"
        a.obrazky = (uplnost.dokresli(a.plan, a.obrazky or own) if rychly else None) or a.obrazky
        uplnost.moznosti(a.plan, a.obrazky or own)
        if rychly and na_webu():
            uplnost.dokresli_reklamy(a.plan, a.obrazky or own)
    md = a.plan.read_text(encoding="utf-8")
    if a.step == "check":
        return _check_all(md, a)
    try:
        model = prehled.build(md, a.obrazky or a.plan.parent)
    except prehled.Chyba as e:
        print("report.py: %s" % e, file=sys.stderr)
        return RENDER_FAILED
    if not rychly:  # G6 is Rychlý's: the Úplný model stays as it was
        model.pop("zpusoby")
    for w in model["warnings"]:  # render: the check prints 1 warning per accepted stub, so not the renderer's too
        if a.step == "extract" or not (_stub(w) or short and rychly and w.startswith(KARTA)):
            print("warning: " + w)
    for w in [] if short and rychly else model["fallbacks"]:  # ARCH-11: full-page cards Rychlý never shows
        print("warning: " + w)
    keys = over.link_sources(a.dukazy, a.zdroje, a.hledani) if short or a.step == "render" and a.hosted else None
    if keys is not None:  # the short page and the runner's full page: a link no saved page or search hit backs is shown as plain text
        ok = over.backed(keys)
        model, gone = html.unlink(model, lambda u: is_join(u) or ok(u))
        for u in gone:
            print("warning: SEC-2: the link %s has no saved page or search hit, so the page shows only „%s“"
                  % (u[:80], html.shows(u)))
    a.out.mkdir(parents=True, exist_ok=True)
    if a.step != "extract":
        return _render(md, model, a)
    print("extract: %s" % _model(model, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
