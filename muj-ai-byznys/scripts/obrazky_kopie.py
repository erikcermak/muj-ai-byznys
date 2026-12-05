"""Other installs of this same skill (owner run 2026-12-05: a personal and a project copy, the key in the one that did not run).

The running copy is always this script's own folder: Claude Code runs a personal install (~/.claude/skills) over a
project one, and whichever it ran is the one here. Only folders whose SKILL.md says `name: muj-ai-byznys` count.
instalace(own) -> [other skill folders] · prevezmi(…) takes a key from one · vypis(…) -> the lines of --klic / --ma-klic.
"""
import hashlib, re
from pathlib import Path

NAZEV = "muj-ai-byznys"
VERZE = "2026-12-05"
SKILL_DIR = Path(__file__).resolve().parent.parent
PREVZATO = []  # the other install's .env the key came from in this run


def _nas(d):
    try:
        head = (d / "SKILL.md").read_text(encoding="utf-8", errors="replace")[:600]
    except OSError:
        return False
    return re.search(r"^name:\s*%s\s*$" % NAZEV, head, re.M) is not None


def instalace(own):
    """Other folders of this skill: the personal one, then project ones from the working folder up to HOME (or the root)."""
    home, here = Path.home(), Path.cwd()
    kde = [home]
    for p in (here, *here.parents):
        kde.append(p)
        if p == home:
            break
    out, seen = [], {Path(own).resolve()}
    for p in kde:
        d = p / ".claude" / "skills" / NAZEV
        try:
            r = d.resolve()
        except OSError:
            continue
        if r not in seen and _nas(d):
            seen.add(r)
            out.append(d)
    return out


def verze():
    """Which build ran, for a transcript: the release date and the start of SKILL.md's hash."""
    try:
        h = hashlib.sha256((SKILL_DIR / "SKILL.md").read_bytes()).hexdigest()[:7]
    except OSError:
        h = "chybí"
    return "verze %s · SKILL.md %s" % (VERZE, h)


def prevezmi(own, klic, uloz):
    """Saves the first whole key of another install here (klic(.env) reads it, uloz(key) writes it); "" or why not."""
    for f in [d / ".env" for d in instalace(own)]:
        try:
            key = klic(f)
        except OSError:
            continue
        if key:
            try:
                uloz(key)
            except OSError:
                return "klíč je v souboru %s, skill běží z %s" % (f, own)
            return PREVZATO.append(f) or ""
    return ""


def vypis(klic=False, otevri=False):
    """The lines of --klic / --ma-klic. Line 1 is „ano“, „ne: proč“ or „claude.ai“ (the rules branch on it); then the
    file a key came from, with --klic every other install; last the version stamp, never for the person."""
    import obrazky_klic as k  # obrazky_klic imports this module at its top
    if k.where() == "claude.ai":
        return ["claude.ai", verze()]
    opened = k.prepare_env(force_open=otevri, open_new=klic)
    ok, why = k.has_key()
    out = ["ano" if ok else "ne: " + why + (" (soubor je otevřený v editoru)" if opened else "")]
    out += ["Klíč jsem vzal ze souboru %s a uložil ho i do %s." % (f, k.ENV_FILE) for f in PREVZATO[:1]]
    jine = instalace(k.ENV_FILE.parent) if klic else []
    if jine:
        out.append("Pozor: skill máš nainstalovaný %d×. Claude Code spouští ten v %s. Ostatní (%s) uklidí 1 příkaz "
                   "v terminálu: %s \"%s\" (Mac a Linux python3)." % (len(jine) + 1, k.ENV_FILE.parent,
                   ", ".join(map(str, jine)), "py", Path(__file__).with_name("instaluj.py")))
    return out + [verze()]
