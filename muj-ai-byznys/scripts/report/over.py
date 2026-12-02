"""check: prehled.html against kontrakt.json (head, CSP, hashes, tag/attribute allowlist, links, pictures: SEC-1..10),
the number/link trace back to plan.md, coverage of the obsah.py include list, and the plan's fact rules.

check(md, out, plan=None, dukazy=None, zdroje=None, hledani=None, *, hosted=False, page=None) -> (errors, warnings).
Coverage reads the plan itself, so a renderer that loses a row fails here; a card shown as the „Doplníš“ stub for a
missing part is 1 warning (pokryti.py). hosted: no existing link source is an error. Rules live in bezpecnost.py and
pokryti.py. page="kratce" checks OUT/kratce.html by the same door with its own file, title, style pin and sections
(kontrakt.json "kratce"); it shows a choice of the plan, so the full page's card coverage is skipped and a calendar
date on it (ruling 7) is 1 warning: it comes from plan text, which the page never rewrites.
"""
import re
from pathlib import Path

from .dlazdice import MESICE, V_MESICI
from .bezpecnost import backed, head, known_links, private, provenance, tags  # noqa: F401  backed: report.py's door
from .precti import KONTRAKT, Page, shown_text  # noqa: F401  shown_text is over's door for the tests
from .markdown import Plan
from .pokryti import coverage, trace
from .verze import kontrola

kontrola()
from cteni import DATE  # noqa: E402  the plan's numeric date „1. 2. 2027“
from pocet import MESICE_SK  # noqa: E402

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


MONTH = re.compile(r"(?<!\w)(?:(?:ve? )?(?:%s)(?: \d{4})?)(?!\w)" % "|".join(
    sorted({w for m in MESICE for w in m} | set(V_MESICI) | set(MESICE_SK), key=len, reverse=True)), re.I)


def dates(pg):
    """Ruling 7 warnings: each calendar date the short page shows, a month name or „1. 2. 2027“."""
    text = re.sub(r"\s+", " ", " ".join(pg.plan))
    found = [m.group(0) for m in MONTH.finditer(text)] + [m.group(0) for m in DATE.finditer(text)]
    return ["kratce: krátká verze ukazuje datum „%s“ z textu plánu; má být bez data (ruling 7), ale stránka text plánu "
            "nemění, opraví ho jen nový plán" % d for d in dict.fromkeys(found)]


def check(md, out, plan_path=None, dukazy=None, zdroje=None, hledani=None, *, hosted=False, page=None):
    """(errors, warnings) of OUT/prehled.html (page None) or OUT/kratce.html (page "kratce") for this plan; hosted =
    the runner's page, link sources required. Any other page is a wrong command (Prikaz)."""
    if page not in (None, "kratce"):
        raise Prikaz("unknown page %r: the check knows prehled (default) and kratce" % page)
    short = page == "kratce"
    spec = KONTRAKT["kratce"] if short else KONTRAKT
    f = Path(out) / spec["file"]
    if not f.is_file():
        return ["missing %s (run render first)" % f], []
    if plan_path and Path(plan_path).stat().st_mtime > f.stat().st_mtime:
        return ["%s is older than the plan (run render again)" % f.name], []
    doc = f.read_text(encoding="utf-8")
    plan = Plan(md)
    pg = Page(spec["sections"])
    pg.feed(doc)
    optional = spec["optional"] if short else ["reklamy"]
    secs = [i for i in spec["sections"] if i not in optional or i in pg.ids]
    err = ["contract: section #%s is missing" % i for i in secs if i not in pg.ids]
    if not plan.has("prehled"):
        err.append("plan: the prehled part is missing (### 📋 Můj plán na 1 pohled)")
    ce, cw = ([], dates(pg)) if short else coverage(plan, pg)
    own = {"title": spec["title"], "style": spec["style_sha256"]} if short else {}
    err += head(doc, pg, **own) + tags(pg, doc, out) + private(pg, plan) + trace(pg, md, doc) + ce
    warn = []
    if zdroje and not Path(zdroje).exists():
        warn.append("SEC-2: the saved-pages folder %s does not exist, so no link is backed by a saved page" % zdroje)
    fe, fw = facts(md, dukazy, zdroje if zdroje and Path(zdroje).exists() else None)
    warn += fw
    keys = link_sources(dukazy, zdroje, hledani)
    pe, pw = provenance(pg, keys, hosted)
    return err + fe + pe, cw + warn + pw
