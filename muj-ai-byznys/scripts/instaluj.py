"""Install or update this skill in 1 step: `python3 <rozbalený zip>/muj-ai-byznys/scripts/instaluj.py` (Windows `py`).

Leaves exactly 1 copy in ~/.claude/skills/muj-ai-byznys: Claude Code runs a personal skill over a project one of the
same name (code.claude.com/docs/en/skills, "Resolve skills that share a name"). Every other copy it can see is moved,
never deleted, to ~/muj-ai-byznys-zaloha/<datum>, outside every .claude/skills. The key (.env) is carried over and never
printed. A 2nd run with the same build changes nothing. Stdlib only, Python 3.9+, Windows / Mac / Linux.
"""
import hashlib
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import obrazky_kopie as kopie  # noqa: E402
import obrazky_klic as klic  # noqa: E402

SKIP = {"__pycache__", ".ruff_cache", ".env", ".DS_Store"}


def _cil():
    return Path.home() / ".claude" / "skills" / kopie.NAZEV


def _stejne(a, b):
    try:
        return a.resolve() == b.resolve()
    except OSError:
        return False


def _otisk(d):
    """Hash of every file of the build (.env and caches left out): same hash = the same version is installed."""
    h = hashlib.sha256()
    for p in sorted(d.rglob("*")):
        rel = p.relative_to(d)
        if p.is_file() and not SKIP.intersection(rel.parts) and p.suffix != ".pyc":
            h.update(rel.as_posix().encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


def _kopie(src, cil):
    """Other copies Claude Code could load: the finder's (exact folder name) plus renamed folders in the 2 skill folders."""
    out = list(kopie.instalace(src))
    for skills in (Path.home() / ".claude" / "skills", Path.cwd() / ".claude" / "skills"):
        try:
            out += [d for d in sorted(skills.iterdir()) if d.name != kopie.NAZEV and kopie._nas(d)]
        except OSError:
            continue
    if src.parent.name == "skills" and src.parent.parent.name == ".claude":
        out.append(src)  # the zip was unpacked straight into a skills folder: that copy goes too, after the copy-in
    seen, res = set(), []
    for d in out:
        r = d.resolve()
        if r not in seen and not _stejne(d, cil):
            seen.add(r)
            res.append(d)
    return res


def _ma_klic(env):
    try:
        return bool(env.is_file() and klic._cizi(env))
    except OSError:
        return False


def _zabezpec(env):
    if os.name == "posix" and env.exists():
        os.chmod(env, 0o600)


def _kopie_slovo(n):
    return "%d starou kopii" % n if n == 1 else "%d staré kopie" % n if n < 5 else "%d starých kopií" % n


class _Zaloha:
    """The dated backup folder; each moved copy gets a unique name and a line in odkud.txt (paths only)."""

    def __init__(self):
        self.dir = Path.home() / "muj-ai-byznys-zaloha" / time.strftime("%Y-%m-%d-%H%M%S")
        self.odkud = []

    def presun(self, d):
        """False when the system refuses (on Windows: a folder still open in Claude Code or a terminal)."""
        self.dir.mkdir(parents=True, exist_ok=True)
        kam = self.dir / ("%d-%s" % (len(self.odkud) + 1, d.name))
        try:
            shutil.move(str(d), str(kam))
        except OSError:
            return False
        self.odkud.append("%s -> %s" % (d, kam.name))
        (self.dir / "odkud.txt").write_text("\n".join(self.odkud) + "\n", encoding="utf-8")
        return True


def instaluj(src=kopie.SKILL_DIR):
    """Installs the skill folder `src` as the only copy; returns the 1–3 Czech lines for the person (+ failure lines)."""
    src, cil = Path(src).resolve(), _cil()
    jine = _kopie(src, cil)
    stara = cil.is_dir() and not _stejne(src, cil)
    nova = stara or not cil.is_dir()
    nova = nova and not (stara and _otisk(cil) == _otisk(src))
    zdroj = None  # the .env the install gets, when its own has no key
    if nova or not _ma_klic(cil / ".env"):
        kandidati = ([cil / ".env"] if cil.is_dir() else []) + [d / ".env" for d in jine] + [src / ".env"]
        zdroj = next((e for e in kandidati if _ma_klic(e)), None)
    domaci = zdroj is None or _stejne(zdroj.parent, cil) or _stejne(zdroj.parent, src)
    zaloha, radky = _Zaloha(), []

    if nova:
        stage = zaloha.dir.parent / (".nova-" + zaloha.dir.name)
        shutil.rmtree(str(stage), ignore_errors=True)
        shutil.copytree(str(src), str(stage), ignore=shutil.ignore_patterns("__pycache__", ".ruff_cache", "*.pyc"))
        if zdroj and not _stejne(zdroj.parent, src):
            shutil.copy2(str(zdroj), str(stage / ".env"))
        _zabezpec(stage / ".env")
        if stara and not zaloha.presun(cil):
            shutil.rmtree(str(stage), ignore_errors=True)
            return ["Složku %s nejde přesunout. Zavři Claude Code a spusť příkaz znovu." % cil]
        cil.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(stage), str(cil))
        radky.append("Skill je nainstalovaný v %s." % cil)
    else:
        if zdroj and not _stejne(zdroj.parent, cil):
            shutil.copy2(str(zdroj), str(cil / ".env"))
            _zabezpec(cil / ".env")
        radky.append("Skill už je nainstalovaný v %s%s." % (cil, "" if jine else ", nic jsem neměnil"))

    selhalo = [d for d in jine if not zaloha.presun(d)]
    try:
        zaloha.dir.parent.rmdir()  # only when empty: nothing was moved
    except OSError:
        pass
    if zaloha.odkud:
        radky.append("%s jsem přesunul do zálohy %s." % (_kopie_slovo(len(zaloha.odkud)).capitalize(), zaloha.dir))
    radky += ["Složku %s nejde přesunout. Zavři Claude Code a smaž ji ručně." % d for d in selhalo]

    if _ma_klic(cil / ".env"):
        radky.append("Klíč k fotkám zůstal." if domaci else "Klíč k fotkám jsem přenesl ze staré kopie.")
    elif _ma_klic(klic.ZALOHA):
        radky.append("Klíč k fotkám zůstal, skill si ho při spuštění vezme ze zálohy.")
    else:
        radky.append("Klíč k fotkám zatím nemáš. Plán uděláš i bez něj.")
    return radky


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    try:
        radky = instaluj()
    except OSError as e:
        radky = ["Instalace se nepovedla (%s). Zavři Claude Code a spusť příkaz znovu." % type(e).__name__]
    print("\n".join(radky))
    return 0 if radky and radky[0].startswith("Skill") else 1


if __name__ == "__main__":
    sys.exit(main())
