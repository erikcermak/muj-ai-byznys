"""Base pieces of the page model (prehled.py and its card modules): the 2 errors and the row/block builders."""
import re

from .markdown import sentences


class Chyba(Exception):
    """The page cannot be built (a hero row, the recommended offer or a page rule); the message names it in Czech."""


class Chybi(Chyba):
    """1 card cannot read its source: the card shows the plan's own text (prosa.py), or a stub when a part is missing;
    the rest of the page still renders."""


def need(x, what):
    if x is None:
        raise Chybi("V plánu chybí %s." % what)
    return x


def item(row, subs=True):
    return {"label": row.label, "text": row.text, "subs": [item(s) for s in row.subs] if subs else []}


def listed(rows):
    return {"kind": "rows", "rows": [item(r) for r in rows]}


def digits(s):
    d = re.sub(r"\D", "", re.sub(r"~~|\*\*", "", s or ""))
    return int(d) if d else 0


def first_sentence(text):
    s = sentences(text)
    return s[0] if s else text


def plural(n):
    return "obrázek" if n == 1 else "obrázky" if 2 <= n <= 4 else "obrázků"


def joined(letters):
    return letters[0] if len(letters) == 1 else ", ".join(letters[:-1]) + " a " + letters[-1]
