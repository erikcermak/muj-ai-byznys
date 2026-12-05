"""`cast.py vystupy PLAN` (plan 2026-12-02 §5): copies the finished outputs of the plan's mode from the plan folder to
the folder top under friendly names (cesty.VYSTUPY), after moving any earlier, different top output to
`starsi/<datum čas>/` (a new folder each run). Works on Windows paths and on claude.ai (cesty.slozka_vystupu); a locked
or missing file is skipped and named, never a crash. A copied page carries its `img/` pictures inside (data: URIs), so
it opens on its own (Úplný: dodelej.py first makes what is missing); the pictures folder gets only the pictures, never briefs, manifests or JSON.

vystupy(plan, otazka, jen_seznam) -> what the CLI prints: 1 status line for the model, the instruction, then the end
block (vystupy_blok.py) the model pastes as is; `jen_seznam` only prints it again („kde to najdu“), copying nothing.
"""
import base64, datetime, re, shutil
from pathlib import Path

import cast
from cesty import STARSI, VYSTUPY, slozka_vystupu
from dodelej import dodelej
from nacti import Prikaz
from vystupy_blok import blok, otevri_slozku

VLOZ = "Pod větu „Plán je hotový. …“ (`zpravy.md`, „Závěrečné věty“) vlož do chatu všechno pod ▼ beze změny."
BEZ = "Na konci napiš jen všechno pod ▼ beze změny (`bez-otazek.md`, část 2)."
RYCHLY = "Teď do chatu jen shrnutí z `rychly.md`, část 6, krok 5. "
ZNOVU = "Pošli člověku všechno pod ▼ beze změny."
OTAZKA = ' Otázka na konci je jediná otázka po rozhovoru: polož ji, na „ano“ spusť `cast.py otevri "<plán>"` (`zpravy.md`).'
TICHO = " Nic o kontrolách, varováních, datech ani o tom, odkud jsou ceny."


PRIKAZY = ("vystupy", "otevri")


def prikazy(sub):
    """`cast.py vystupy PLAN [--bez-otazky] [--jen-seznam]` and `cast.py otevri PLAN` on cast.py's parser."""
    v = sub.add_parser("vystupy")
    v.add_argument("plan")
    for flag in ("--bez-otazky", "--jen-seznam"):
        v.add_argument(flag, action="store_true")
    sub.add_parser("otevri").add_argument("plan")


def cli(a):
    if a.cmd == "otevri":
        return otevri_slozku(a.plan)
    return vystupy(a.plan, otazka=not a.bez_otazky, jen_seznam=a.jen_seznam)


def _vypis(pokyn, b):
    text, asks = b
    return "\n".join((pokyn + (OTAZKA if asks else ""), "▼", text))


MARKER = re.compile(r"^<!-- cast: \S+ -->[ \t]*\n?", re.M)
IMG = re.compile(r'(src=")img/([^"/\\]+)(")')
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif",
        ".svg": "image/svg+xml"}


def _obsah(src, name):
    """The bytes a file output gets at the top: the plan without chunk markers, a page with its pictures inside."""
    raw = src.read_bytes()
    if name.endswith(".md"):
        return MARKER.sub("", raw.decode("utf-8")).lstrip("\n").encode("utf-8")
    if name.endswith(".html"):
        def inline(m):
            pic = src.parent / "img" / m.group(2)
            if not pic.is_file() or pic.suffix.lower() not in MIME:
                return m.group(0)
            return "%sdata:%s;base64,%s%s" % (m.group(1), MIME[pic.suffix.lower()],
                                               base64.b64encode(pic.read_bytes()).decode(), m.group(3))
        return IMG.sub(inline, raw.decode("utf-8")).encode("utf-8")
    return raw


def _obrazky(folder):
    """{relative path: bytes} of the pictures under `folder` (the only files the person gets)."""
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in sorted(folder.rglob("*"))
            if f.is_file() and f.suffix.lower() in MIME}


def _kopie(src, dst):
    dst.mkdir(parents=True, exist_ok=True)
    for rel, data in _obrazky(src).items():
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        (dst / rel).write_bytes(data)


def _stejne(top, src, data):
    if top.is_dir() and src.is_dir():
        return {p.relative_to(top).as_posix() for p in top.rglob("*") if p.is_file()} == set(_obrazky(src)) and \
            _obrazky(top) == _obrazky(src)
    return top.is_file() and data is not None and top.read_bytes() == data


def _archiv(top):
    """A new `starsi/<datum čas>` folder name: microseconds, then a number, so 2 runs never share one."""
    base = out = top / STARSI / datetime.datetime.now().strftime("%Y-%m-%d %H-%M-%S-%f")
    n = 0
    while out.exists():
        n += 1
        out = base.with_name("%s-%d" % (base.name, n))
    return out


def vystupy(plan_path, otazka=True, jen_seznam=False):
    plan = Path(plan_path)
    if not plan.is_file():
        raise Prikaz("plán neexistuje: %s" % plan)
    if jen_seznam:
        return _vypis(ZNOVU, blok(plan, otazka))
    dodelej(plan)
    mode, top = cast.rezim(plan), slozka_vystupu(plan)
    top.mkdir(parents=True, exist_ok=True)
    old = _archiv(top)
    hotovo, chybi = [], []
    for name, (rel, modes) in VYSTUPY.items():
        src, dst = plan.parent / rel, top / name
        made = mode in modes and (bool(_obrazky(src)) if src.is_dir() else src.exists())  # an empty folder is no output
        try:
            data = _obsah(src, name) if made and src.is_file() else None
            if (dst.exists() or dst.is_symlink()) and (dst.is_symlink() or not (made and _stejne(dst, src, data))):
                old.mkdir(parents=True, exist_ok=True)
                shutil.move(str(dst), str(old / name))
            if made and not dst.exists() and not dst.is_symlink():
                if src.is_dir():
                    _kopie(src, dst)
                else:
                    dst.write_bytes(data)
            if made:
                hotovo.append(name + ("/" if src.is_dir() else ""))
            elif mode in modes:
                chybi.append(name)
        except OSError:  # a file open in another program (Windows) is skipped, never a crash
            chybi.append(name)
    line = "Výstupy jsou nahoře ve složce „%s“: %s." % (top.name, ", ".join(hotovo) or "nic")
    line += " Chybí: %s." % ", ".join(chybi) if chybi else ""
    pokyn = (RYCHLY if mode == "rychly" and otazka else "") + (VLOZ if otazka else BEZ) + TICHO
    return line + "\n" + _vypis(pokyn, blok(plan, otazka))
