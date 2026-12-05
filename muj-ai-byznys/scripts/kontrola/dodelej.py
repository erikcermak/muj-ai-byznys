"""What the model forgot or gave up at the end of Úplný, made by code before the outputs are copied (K3 2026-12-02: no
pictures, no page, the PDF elsewhere). `dodelej(plan)` runs only for a finished plan (its `prehled` chunk is saved) and only
the missing or stale outputs; a failed one is left for vystupy's „Chybí“. Rychlý has its own gate (report/uplnost.py)."""
import datetime
import subprocess
import sys
from pathlib import Path

from cesty import KRATCE, OBRAZKY, STRANKA, VYSTUPY
from stav_planu import rezim

SKRIPTY = Path(__file__).resolve().parent.parent
PDF = "Můj AI byznys.pdf"
HOTOVY = "<!-- cast: prehled -->"
LIMIT = 180  # seconds for 1 script


def _spust(*args):
    try:
        return subprocess.run([sys.executable, *map(str, args)], capture_output=True, timeout=LIMIT).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _chybi(f, plan):
    return not f.is_file() or f.stat().st_mtime_ns < plan.stat().st_mtime_ns


def dodelej(plan):
    plan = Path(plan).resolve()
    if rezim(plan) != "uplny" or HOTOVY not in plan.read_text(encoding="utf-8"):
        return
    here = plan.parent
    pics, nove = here / OBRAZKY, False
    if not any(p.suffix in (".png", ".svg") for p in pics.rglob("*")):
        nove = _spust(SKRIPTY / "obrazky.py", "--z-planu", plan, "--rychly")  # free drawings, no key, no network
    hledani = here / "zdroje-z-hledani.md"
    for krok, page in (("render", STRANKA), ("kratce", KRATCE)):
        if nove or _chybi(here / page, plan):
            _spust(SKRIPTY / "report.py", krok, plan, "--obrazky", pics, "--out", here / page.parent,
                   *(["--hledani", hledani] if hledani.is_file() else []))
    if _chybi(here / VYSTUPY[PDF][0], plan):
        d = datetime.date.today()
        _spust(SKRIPTY / "plan_pdf.py", plan, "--out", here / VYSTUPY[PDF][0], "--date", "%d. %d. %d" % (d.day, d.month, d.year))
