"""Whose offer a brief was written for (SEC-5). A 2nd plan in the same folder starts with a clean brief, and the
pictures of the old offer move to muj-ai-byznys-starsi-obrazky/; an edited price or part of 1 offer keeps its brief.
"""
import hashlib
import re
import shutil

from obrazky_texty import norm
from obrazky_zplanu import _offer_heads, done


def otisk(text, letter):
    """Hash of who and what the offer is: its „Moje nabídky“ heading. An edited price or part keeps the brief."""
    name, _ = _offer_heads(text).get(letter.upper(), (None, ""))
    obor = re.search(r"^#{2,4}[ \t]+🏢[ \t]+(?:Obor|Odbor|Odvetvie) %s,[ \t]*(.+)$" % letter.upper(), text, re.M)
    return hashlib.sha256(norm("%s|%s" % (obor.group(1) if obor else "", name)).encode("utf-8")).hexdigest()[:16]


def platny(old, text, letter):
    """old when it was written for this offer; a brief from before `otisk` is told by its offer name."""
    if not isinstance(old, dict):
        return None
    if old.get("otisk"):
        return old if old["otisk"] == otisk(text, letter) else None
    was, now = old.get("offer"), _offer_heads(text).get(letter.upper(), (None, ""))[0]
    was = was.get("name") if isinstance(was, dict) else None
    return old if not done(was) or not now or norm(str(was)) == norm(now) else None


def odloz(d):
    """Moves the pictures of another offer out of the folder; a paid photo is never deleted."""
    mine = [f for f in d.iterdir() if f.is_file() and re.fullmatch(r"[g\d]\d?-.+\.(?:svg|png|jpe?g|webp|gif)", f.name)]
    n, base = 1, d.parent.parent / "muj-ai-byznys-starsi-obrazky"
    while (base / ("%s-%d" % (d.name, n))).exists():
        n += 1
    for f in mine:
        (base / ("%s-%d" % (d.name, n))).mkdir(parents=True, exist_ok=True)
        shutil.move(str(f), str(base / ("%s-%d" % (d.name, n)) / f.name))
