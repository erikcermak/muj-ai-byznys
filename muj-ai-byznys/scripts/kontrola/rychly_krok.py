"""Rychlý inside `cast.py krok` (plan 2026-12-02 G1–G4, G8): what code writes around the model's text of 1 step.

kusy(path, cast_id, text, posledni) -> [Kus(cast_id, text, src, ceny, poznamky)]: the chunks this step saves (1, or 3
for the last step), each with the 0-based line of the model's text every line came from, [(obor, price)] code set on
the last round (`posledni`, zaokrouhli.krok) and the note lines code prints first (rychly_kapacita); Úplný: the text as
it is (src None), K01-P07 with its price rows (rychly_karty.uplny).
zpet(k, q, kus, text) -> (line, quote) of a finding in the model's own krok.md, which code never rewrites.
obnov(path, dopocitej) -> True when the last 3 chunks were written again from the parts after a later change (H2).
obnov_priklad(path, cast_id) -> True when K01-P07 was written again after the offers or the lead offer changed, so way
1's „Příklad“ is the offer's price the page shows (cena_zpusobu.py); a plan without TRH_KUPCE stays as saved.
"""
from collections import namedtuple
from pathlib import Path

import cast
from cteni import _Plan
from krok_vety import CISLA_ID, rychly
import rychly_karty
import rychly_nabidky
import rychly_zapis
import rychly_zaver
import zaokrouhli
from cena_cteni import TRH_KUPCE
from zpusoby import P07

Kus = namedtuple("Kus", "cast_id text src ceny poznamky", defaults=((), ()))


def _radky_planu(path, bez=()):
    lines = Path(path).read_text(encoding="utf-8").splitlines() if Path(path).is_file() else []
    for cid, a, b in reversed(cast.useky(lines)):
        if cid in bez:
            del lines[a:b]
    return lines


def _kus(cast_id, rs):
    return Kus(cast_id, rychly_zapis.spoj(rs), [r.src for r in rs])


def kusy(path, cast_id, text, posledni=False, dukazy=()):
    if not rychly(path):
        if cast.over(cast_id, path) != P07:
            return [Kus(cast_id, text, None)]
        return [_kus(cast_id, rychly_karty.uplny(rychly_zapis.radky(text), _Plan(_radky_planu(path, (P07,))), dukazy))]
    rs = rychly_zapis.oprav_vse(rychly_zapis.radky(text), cast.data(path))
    rs, ceny = zaokrouhli.krok(cast_id, rs, _Plan(_radky_planu(path, (cast_id,))), posledni)
    poznamky = []
    if cast.over(cast_id, path) == P07:
        rs = rychly_karty.rozvin(rs, _Plan(_radky_planu(path, (P07,))), dukazy)
    elif cast_id == "rychly-nabidky":
        rs = rychly_nabidky.rozvin(rs, _Plan(_radky_planu(path, (cast_id,))), poznamky)
    elif cast_id == rychly_zaver.START:
        ted = _radky_planu(path, (cast_id,))
        if rychly_zaver.kratky(rs) or CISLA_ID not in {c for c, _, _ in cast.useky(ted)}:
            rest = _radky_planu(path, (CISLA_ID, cast_id, cast.PREHLED))
            return [_kus(c, x) for c, x in rychly_zaver.rozdel(rs, rest)]
    elif cast_id == cast.PREHLED and "**Hlavní věta" not in text:
        rs = rychly_zaver.prehled(*rychly_zaver.veta(rs), _Plan(_radky_planu(path, (cast_id,))))
    return [_kus(cast_id, rs)._replace(ceny=ceny, poznamky=tuple(poznamky))]


def zpet(k, q, kus, text):
    if kus.src is None or k is None or not 0 < k <= len(kus.src):
        return k, q
    n = kus.src[k - 1]
    mine = text.splitlines()
    line = mine[n] if n < len(mine) else ""
    return n + 1, q if q and q in line else line.strip() or q


def obnov(path, dopocitej):
    """cisla, rychly-start and prehled again from the saved parts and the model's own inputs, month rows by `dopocitej`."""
    lines = _radky_planu(path)
    casti = {c: lines[a + 1:b] for c, a, b in cast.useky(lines) if c in (CISLA_ID, rychly_zaver.START, cast.PREHLED)}
    new = rychly_zaver.znovu(_radky_planu(path, casti), casti) if len(casti) == 3 else None
    for cid, rs in new or ():
        body = [r.line for r in rs]
        cast.uloz_plan(path, cid, body)
        if cid == CISLA_ID:
            dopocitej(path, body)
    return obnov_prehled(path)


def obnov_prehled(path):
    """The overview again from the parts, „Plán v 1 větě“ kept; False when there is none, or the check refuses it."""
    lines = _radky_planu(path)
    span = next(((a, b) for c, a, b in cast.useky(lines) if c == cast.PREHLED), None)
    if span is None:
        return False
    veta, _ = rychly_zaver.veta(rychly_zapis.radky("\n".join(lines[span[0]:span[1]])))
    p = _Plan(lines[:span[0]] + lines[span[1]:])
    cast.uloz_plan(path, cast.PREHLED, [r.line for r in rychly_zaver.prehled(veta, 0, p)])
    found = cast.zkontroluj_cast(Path(path).read_text(encoding="utf-8"), cast.PREHLED, path)
    return not any(f.uroven == "chyba" for f in found)


def obnov_priklad(path, cast_id, dukazy=()):
    r = rychly(path)
    if cast_id not in (("rychly-nabidky", rychly_zaver.START) if r else ("K01-P20", "K01-P21")):
        return False
    lines = _radky_planu(path)
    span = next(((a, b) for c, a, b in cast.useky(lines) if c == P07), None)
    if span is None or not any(TRH_KUPCE in x for x in lines[span[0]:span[1]]):
        return False
    old = lines[span[0] + 1:span[1]]
    zapis = rychly_karty.rozvin if r else rychly_karty.uplny
    new = [x.line for x in zapis(rychly_zapis.radky("\n".join(old)), _Plan(_radky_planu(path, (P07,))), dukazy)]
    bez = lambda xs: "\n".join(xs).rstrip("\n")  # noqa: E731  uloz_plan adds the blank line before the next part
    if bez(new) == bez(old):
        return False
    cast.uloz_plan(path, P07, new)
    return True
