"""check: prehled.html against kontrakt.json (head, CSP, hashes, tag/attribute allowlist, links, pictures: SEC-1..10),
the number/link trace back to plan.md, coverage of the obsah.py include list, and the plan's fact rules.

check(md, out, plan=None, dukazy=None, zdroje=None, hledani=None, *, hosted=False) -> (errors, warnings). Coverage
reads the plan itself, so a renderer that loses a row fails here; a card shown as the „Doplníš“ stub for a missing
part is 1 warning (pokryti.py). hosted: no existing link source is an error. Rules live in bezpecnost.py and pokryti.py.
"""
from pathlib import Path

from .bezpecnost import backed, head, known_links, private, provenance, tags  # noqa: F401  backed: report.py's door
from .precti import KONTRAKT, Page, shown_text  # noqa: F401  shown_text is over's door for the tests
from .markdown import Plan
from .pokryti import coverage, trace
from .verze import kontrola

FAKTA = "F-"  # the plan-fact rule family (kontrola/fakta.py, slice S2) this check runs on the page's plan


class Prikaz(Exception):
    """A wrong command (e.g. a --zdroje folder that does not exist): exit 2, never „problems found“."""


def facts(md, dukazy=None, zdroje=None):
    """(errors, warnings) of the plan's F- rules; the rules live in kontrola/, this only runs them."""
    kontrola()
    import plan_kontrola  # noqa: E402
    try:
        kw = plan_kontrola.vstupy(dukazy, zdroje)
    except plan_kontrola.Prikaz as e:
        raise Prikaz(str(e))
    found = [f for f in plan_kontrola.zkontroluj(md, cast=None, **kw) if f.kod.startswith(FAKTA)]
    fmt = "facts: %s řádek %s: %s"
    return ([fmt % (f.kod, f.radek, f.ukazka) for f in found if f.uroven == "chyba"],
            [fmt % (f.kod, f.radek, f.ukazka) for f in found if f.uroven != "chyba"])


def link_sources(dukazy=None, zdroje=None, hledani=None):
    """Keys of every backed link, or None when no source was given. A --zdroje folder never made (web off) means no
    saved pages, never a wrong command; with no search list either nothing was looked up, so it counts as no source."""
    if not (dukazy or zdroje or hledani):
        return None
    z = zdroje if zdroje and Path(zdroje).is_dir() else None
    h = hledani if hledani and Path(hledani).is_file() else None
    if zdroje and z is None and h is None:
        return None
    return known_links(z, h)


def check(md, out, plan_path=None, dukazy=None, zdroje=None, hledani=None, *, hosted=False):
    """(errors, warnings) of OUT/prehled.html for this plan; hosted = the runner's page, link sources required."""
    f = Path(out) / KONTRAKT["file"]
    if not f.is_file():
        return ["missing %s (run render first)" % f], []
    if plan_path and Path(plan_path).stat().st_mtime > f.stat().st_mtime:
        return ["%s is older than the plan (run render again)" % f.name], []
    doc = f.read_text(encoding="utf-8")
    plan = Plan(md)
    pg = Page()
    pg.feed(doc)
    secs = [i for i in KONTRAKT["sections"] if i != "reklamy" or i in pg.ids]
    err = ["contract: section #%s is missing" % i for i in secs if i not in pg.ids]
    if not plan.has("prehled"):
        err.append("plan: the prehled part is missing (### 📋 Můj plán na 1 pohled)")
    ce, cw = coverage(plan, pg)
    err += head(doc, pg) + tags(pg, doc, out) + private(pg, plan) + trace(pg, md, doc) + ce
    warn = []
    if zdroje and not Path(zdroje).exists():
        warn.append("SEC-2: the saved-pages folder %s does not exist, so no link is backed by a saved page" % zdroje)
    fe, fw = facts(md, dukazy, zdroje if zdroje and Path(zdroje).exists() else None)
    warn += fw
    keys = link_sources(dukazy, zdroje, hledani)
    pe, pw = provenance(pg, keys, hosted)
    return err + fe + pe, cw + warn + pw
