"""Where the door's files are: the plan-folder defaults (the one rule for `cast.py krok` and `report.py`), the report
page and its freshness, and the reading list from the SKILL.md „## Kroky plánu“ table (plan C1, the only one)."""
import re
from pathlib import Path

ZDROJE = "muj-ai-byznys-zdroje"
STRANKA = Path("muj-ai-byznys-prehled") / "prehled.html"
SKILL = Path(__file__).resolve().parents[2] / "SKILL.md"


def zdroje(plan_path):
    """(evidence.jsonl, saved-pages folder) next to the plan."""
    base = Path(plan_path).parent / ZDROJE
    return base / "evidence.jsonl", base


def stranka(plan_path, page=None):
    return Path(page) if page else Path(plan_path).parent / STRANKA


def stranka_starsi(plan_path, page=None):
    """True when the report page exists and is older than the plan (a chunk was saved after the last render)."""
    page, plan = stranka(plan_path, page), Path(plan_path)
    return page.is_file() and plan.is_file() and plan.stat().st_mtime_ns > page.stat().st_mtime_ns


def cerstve(od, plan_path, page=None):
    """The page or a PDF next to the plan was written at or after `od` (ns, the prehled accept)."""
    files = [stranka(plan_path, page)] + list(Path(plan_path).parent.glob("*.pdf"))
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
