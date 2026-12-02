"""The plain-text fallback of 1 card: the plan's own parts for that card (obsah.INCLUDE), shown as rows, notes and
tables through the normal markdown -> html path, with the same chat-only drops as coverage (pokryti.units). The page
model uses it when a card builder cannot read a block whose part is there, so nothing in the plan is lost.

body(plan, card) -> [block]; every text it shows is a text pokryti.units asks for, never a new one.
"""
from .markdown import Para, Part, Row, Table, clean, sentences
from .obsah import DROP, INCLUDE, PRICE_ROWS, path
from .pokryti import included

SENT, NO_PRICE, LABELS = DROP[0][1], DROP[2][1], DROP[3][1]


def _rows(rs):
    out = []
    for r in rs:
        if r.label == "Poslední věta":
            out.append({"label": None, "text": r.text, "subs": []})
        elif r.label not in LABELS:
            out.append({"label": r.label, "text": r.text, "subs": _rows(r.subs)})
    return out


def _grid(t, caption, every):
    keep, seen = [], []
    for lab, cs, _ in t.rows:
        if not every and (all(c.strip() in NO_PRICE for c in cs) or cs in seen):
            continue
        seen.append(cs)
        keep.append({"label": clean(lab.strip("*")), "cells": [{"md": c} for c in cs]})
    return {"kind": "grid", "caption": caption, "cols": [{"name": h} for h in t.head], "rows": keep, "hl": None,
            "price": None}


def _walk(p, own):
    out, chat = [], path(p) if p.title == DROP[1][1] else []
    for b in p.blocks:
        if b in chat:
            continue
        if isinstance(b, Row):
            rows = _rows([b])
            if rows and out and out[-1]["kind"] == "rows":
                out[-1]["rows"] += rows
            elif rows:
                out.append({"kind": "rows", "rows": rows})
        elif isinstance(b, Para):
            keep = " ".join(s for s in sentences(b.text) if not SENT.match(s))
            if keep:
                out.append({"kind": "note", "text": keep})
        elif isinstance(b, Table):
            out.append(_grid(b, p.title, False))
        elif isinstance(b, Part) and not own:
            out += [{"kind": "grp", "text": b.title}] + _walk(b, own)
    return out


def _part(p, mode):
    if mode == "table":
        t = p.table()
        return [_grid(t, p.title, True)] if t is not None else _walk(p, False)
    if mode == "price":
        out = [{"kind": "rows", "rows": _rows([r for r in p.rows() if r.label and PRICE_ROWS.match(r.label)
                                               and r.label != "Omezení"])}]
        t = p.table()
        out += [_grid(t, p.title, False)] if t is not None else []
        for sp in p.parts():
            if sp.title == "Námitky k ceně":
                out += [{"kind": "grp", "text": sp.title}] + _walk(sp, False)
        return out
    return _walk(p, mode == "own")


def body(plan, card):
    out = []
    for _, _, mode, c, parts in included(plan):
        for p in parts if c == card else ():
            out += [{"kind": "grp", "text": p.title}] + _part(p, mode)
    return out


def titles(card):
    """The part titles of 1 card, for its key line from the `prehled` chunk."""
    return [t for _, t, _, c in INCLUDE if c == card and isinstance(t, str)]
