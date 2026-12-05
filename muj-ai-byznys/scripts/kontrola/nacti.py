"""The checker's data from the generated `lekce-kontrola.json` (build_kits --skill): card rows per lesson and per
skill-only part, the chain chunks, counts, limits, the R12 lessons and the rule patterns. Not all of it is data yet:
karty.VOLNE (row slots) and the labels behind fakta.py are code tables until the manifest has a slot marker
(ARCH-5). Rychlý mode (plan 2026-12-02 §4) overlays the hand-owned `rychly.json` (chain, counts, row changes) on the
generated file, which is never hand-edited."""
import json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLOT = HERE / "lekce-kontrola.json"
RYCHLY = HERE / "rychly.json"
UPLNY = "uplny"
RULE_FIELDS = {"line": ("code", "pattern", "where", "message_cs", "scope"),
               "messageBlock": ("code", "pattern", "where", "message_cs", "scope", "minSentences", "outside")}


class ChybiData(Exception):
    """The check file is missing or incomplete: a checker fault (exit 3), no command retry can fix it."""


class Prikaz(ValueError):
    """A wrong command, path or chunk id (exit 2): fixing the command fixes it."""


def _pravidla(raw):
    if not raw:
        raise ChybiData("datový soubor nemá žádná pravidla")
    out = []
    for r in raw:
        need = RULE_FIELDS.get(r.get("where"))
        if need is None:
            raise ChybiData("pravidlo %s: neznámé where %r" % (r.get("code"), r.get("where")))
        missing = [f for f in need if f not in r]
        if missing:
            raise ChybiData("pravidlo %s: chybí %s" % (r.get("code"), ", ".join(missing)))
        if not isinstance(r.get("outside", []), list):
            raise ChybiData("pravidlo %s: outside musí být seznam částí nebo nadpisů" % r.get("code"))
        flags = re.M if "m" in r.get("flags", "") else 0
        out.append(dict(r, re=re.compile(r["pattern"], flags), level=r.get("level", "chyba")))
    return out


def _sekce(doc):
    """Lesson sections in lesson order (lessons in file order, then `order` inside a lesson), lesson id as `lekce`."""
    out = [dict(s, lekce=s.get("cast") or s["lesson"], poradi=s.get("order", i)) for i, s in enumerate(doc["sections"])]
    first = {}
    for i, s in enumerate(out):
        first.setdefault(s["lekce"], i)
    return sorted(out, key=lambda s: (first[s["lekce"]], s["poradi"]))


def _radky(rows, zmeny, pridej):
    """Card rows with Rychlý changes: {prefix: {field: value, null = drop it}} plus new rows at the end."""
    out = []
    for r in rows:
        r = dict(r, **zmeny.get(r["prefix"], {}))
        out.append({k: v for k, v in r.items() if v is not None})
    return out + [dict(x) for x in pridej]


def _rychly(doc):
    """The generated data with rychly.json laid over it: its chain, counts, per-card row changes and an optional
    heading `match` regex (the place headings „#### Obor A, obor“ are no „Moje nabídky“ cards)."""
    if not RYCHLY.is_file():
        raise ChybiData("chybí %s" % RYCHLY.name)
    r = json.loads(RYCHLY.read_text(encoding="utf-8"))
    zmeny = {(z.get("lekce"), z["heading"]): z for z in r.get("sekce", [])}

    def uprav(s):
        z = zmeny.get((s.get("lesson"), s["heading"]))  # a skill-only part has no lesson
        if z is None:
            return s
        cards = dict(s["cards"], rows=_radky(s["cards"]["rows"], z.get("rows", {}), z.get("pridej", [])))
        if "shapes" in z:
            cards["shapes"] = z["shapes"]
        return dict(s, cards=cards, **({"match": z["match"]} if "match" in z else {}))
    return dict(doc, chunks=r["chunks"], counts=r["counts"], sections=[uprav(s) for s in doc["sections"]],
                parts=[uprav(s) for s in doc["parts"]], maxKontrol=r.get("maxKontrol"))


def nacti(rezim=UPLNY):
    """{sections, parts, chunks, counts, limits, r12, rules, zdroj, rezim, maxKontrol}; `rezim` „rychly“ overlays
    rychly.json. Raises ChybiData when a file is missing or incomplete."""
    if not SLOT.is_file():
        raise ChybiData("chybí %s" % SLOT.name)
    doc = json.loads(SLOT.read_text(encoding="utf-8"))
    for key in ("sections", "parts", "chunks", "counts", "r12", "rules"):
        if key not in doc:
            raise ChybiData("%s nemá %s, spusť build_kits --skill" % (SLOT.name, key))
    if rezim and rezim != UPLNY:
        doc = _rychly(doc)
    return {"sections": _sekce(doc), "parts": doc["parts"], "chunks": doc["chunks"], "counts": doc["counts"],
            "limits": doc.get("limits", {}), "r12": doc["r12"],
            "rules": _pravidla(doc["rules"]), "zdroj": SLOT.name, "rezim": rezim or UPLNY,
            "maxKontrol": doc.get("maxKontrol")}
