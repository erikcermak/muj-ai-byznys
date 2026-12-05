"""Where the door's files are: the plan-folder defaults (the one rule for `cast.py krok` and `report.py`), the report
page and its freshness, the output folder, and the reading list from the SKILL.md „## Kroky plánu“ table (plan C1, the
only one). The plan folder is `<pracovní složka>/Můj AI byznys/pracovni` (plan 2026-12-02 §5): every working file keeps
its ASCII name next to the plan; `cast.py vystupy` copies the finished ones to the folder above with friendly names
(claude.ai: to /mnt/user-data/outputs/Můj AI byznys, where the person downloads them). The end page is kratce.html in
Rychlý, prehled.html in Úplný."""
import re, unicodedata
from pathlib import Path

from stav_planu import rezim

ZDROJE = "muj-ai-byznys-zdroje"
STRANKA = Path("muj-ai-byznys-prehled") / "prehled.html"
KRATCE = STRANKA.with_name("kratce.html")
CLAUDE_AI = Path("/mnt/user-data/outputs")  # claude.ai's download folder; it exists only there
SKILL = Path(__file__).resolve().parents[2] / "SKILL.md"
HLAVNI, PRACOVNI, STARSI = "Můj AI byznys", "pracovni", "starsi"
OBRAZKY = "muj-ai-byznys-obrazky"
# friendly name at the folder top -> (working file next to the plan, modes that make it)
VYSTUPY = {"Celý plán.md": ("muj-ai-byznys-plan.md", ("rychly", "uplny")),
           "Přehled.html": (str(STRANKA), ("uplny",)),
           "Krátce.html": (str(KRATCE), ("rychly", "uplny")),
           "Můj AI byznys.pdf": ("Můj AI byznys.pdf", ("uplny",)),
           "obrázky": (OBRAZKY, ("rychly", "uplny"))}


def _jmeno(p):
    return unicodedata.normalize("NFC", p.name)


def slozka_vystupu(plan_path):
    """The folder the person opens: on claude.ai „Můj AI byznys“ in its download folder; else above
    „Můj AI byznys/pracovni“, the plan folder itself when it is „Můj AI byznys“, else (an older plan lying loose, or a
    „pracovni“ under another name) „Můj AI byznys“ next to the plan. Names compare NFC (macOS writes NFD)."""
    if CLAUDE_AI.is_dir():
        return CLAUDE_AI / HLAVNI
    here = Path(plan_path).resolve().parent
    if _jmeno(here) == PRACOVNI and _jmeno(here.parent) == HLAVNI:
        return here.parent
    return here if _jmeno(here) == HLAVNI else here / HLAVNI


def zdroje(plan_path):
    """(evidence.jsonl, saved-pages folder) next to the plan."""
    base = Path(plan_path).parent / ZDROJE
    return base / "evidence.jsonl", base


def stranka(plan_path, page=None):
    """The end page of the plan's mode: given `page`, else kratce.html (Rychlý) or prehled.html next to the plan."""
    if page:
        return Path(page)
    return Path(plan_path).parent / (KRATCE if rezim(plan_path) == "rychly" else STRANKA)


def stranka_starsi(plan_path, page=None):
    """True when the report page exists and is older than the plan (a chunk was saved after the last render)."""
    page, plan = stranka(plan_path, page), Path(plan_path)
    return page.is_file() and plan.is_file() and plan.stat().st_mtime_ns > page.stat().st_mtime_ns


def cerstve(od, plan_path, page=None):
    """The mode's page, or in Úplný a PDF next to the plan, was written at or after `od` (ns, the prehled accept)."""
    pdf = [] if rezim(plan_path) == "rychly" else list(Path(plan_path).parent.glob("*.pdf"))  # Rychlý makes no PDF
    files = [stranka(plan_path, page)] + pdf
    return any(f.is_file() and f.stat().st_mtime_ns >= od for f in files)


def tabulka():
    """{chunk id: ([absolute file paths], hint)} from the table; {} when it does not parse."""
    try:
        lines = SKILL.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    out, inside = {}, False
    for l in lines:
        if l.startswith("## "):
            inside = l.strip() == "## Kroky plánu"
        m = re.match(r"\|\s*`([^`]+)`\s*\|([^|]*)\|", l) if inside else None
        if m:
            files = re.findall(r"`([^`]+\.md)`", m.group(2))
            hint = m.group(2)[m.group(2).rfind("`") + 1:].strip(" ,\t") if files else ""
            out[m.group(1)] = ([str(SKILL.parent / "references" / f) for f in files], hint)
    return out
