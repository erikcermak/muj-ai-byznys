"""The page readers at save time: `cast.py kontrola` asks, for the chunk being saved, which block the page could show only
as plain text (prosa.py), using the very card builders the renderer runs (prehled.py), never a second parser.

chyby(text, cast) -> [(line, shown, fix)], 1-based lines of `text`, fix = 1 Czech line naming the expected shape. Only
blocks of `cast` count: a card that also needs a chunk not saved yet is skipped, the `prehled` key lines are not read.
"""
import re

from .markdown import Plan
from .nabidky import offers_of
from .obsah import INCLUDE
from .pokryti import included, missing
from .prehled import CARDS, _Page, _said
from .precti import squash
from .zaklad import Chybi

SHAPES = ((re.compile(r"chybí část „(.+?)“"), "„### %s“"), (re.compile(r"chybí tabulka"), "„| … | … |“ pod nadpisem"),
          (re.compile(r"chybí řádek „(.+?)“"), "„- **%s:** …“"), (re.compile(r"chybí blok nabídky „(.+?)“"), "„#### 🏆 A1 „%s““"))

OWN = {"komunita": ("dodani",)}  # the band reads „Další krok“ in Další kroky


class _Cteni(_Page):
    """The page's card builders without the `prehled` chunk: key lines are empty, the recommended offer is unknown."""

    def __init__(self, text):
        self.p, self.text = Plan(text), text
        self.pictures, self.obrazky, self.pre, self.rec = (lambda o, L: []), None, None, None
        self.offers = offers_of(self.p)

    def key(self, part):
        return ""


def oprava(e):
    """1 Czech line: what the renderer misses and the plan shape that fixes it."""
    tvar = next((t % m.groups() if m.groups() else t for r, t in SHAPES for m in [r.search(str(e))] if m), None)
    page = "místo karty jen „Doplníš v chatu“" if "chybí část" in str(e) else "tuhle kartu jen jako prostý text"
    return "%s. Stránka by ukázala %s.%s" % (str(e).rstrip("."), page, " Napiš to takhle: %s." % tvar if tvar else "")


def _chunks(card):
    return OWN.get(card) or tuple(dict.fromkeys(c for c, _, _, k in INCLUDE if k == card and c))


def chyby(text, cast):
    r = _Cteni(text)
    lines = text.splitlines()
    out = []

    def hit(line, e):
        fix = oprava(e)
        if all(f != fix for _, _, f in out):  # the grid and the price card read the same P21 row
            out.append((line, lines[line - 1].strip() if 0 < line <= len(lines) else "", fix))
    marker = next((i for i, ln in enumerate(lines, 1) if re.match(r"^\s*<!-- cast: %s -->\s*$" % re.escape(cast), ln)), 1)
    heads = r.p.part("K01-P20", "Moje nabídky") if cast == "K01-P20" else None
    if heads is not None and not r.offers:
        try:
            r.need_offers()
        except Chybi as e:
            hit(heads.line, e)
    for o in r.offers:
        if (o["versions"] == 1 and cast == "K01-P20") or (o["versions"] > 1 and o["part"].chunk == cast):
            blocks = r.p.parts("K01-P20", lambda t, L=o["letter"]: re.match(r"^%s\d+ " % L, t) is not None)
            blk = next((b for b in blocks if "„%s“" % o["name"] in b.title), None)
            try:
                r.terms(o)
            except Chybi as e:
                hit((blk or o["part"]).line if o["versions"] == 1 else o["part"].line, e)
    if cast == "K01-P21" and r.offers:
        for o in r.offers:
            try:
                r.sheet(o["letter"])
            except Chybi as e:
                p21 = r.p.part("K01-P21", lambda t, L=o["letter"]: t.startswith(L + ", "))
                hit(p21.line if p21 else marker, e)
    found = {}
    for chunk, _, _, card, parts in included(r.p):
        found.setdefault(card, []).append((chunk, parts))
    built = []
    for sid, label, fn in CARDS:
        if cast not in _chunks(sid) or sid in ("nabidky", "reklamy") or (sid == "cena" and not r.offers):
            continue
        if any(not parts for chunk, parts in found.get(sid, []) if chunk != cast):
            continue  # needs a chunk not saved yet
        at = next((p[0].line for chunk, p in found.get(sid, []) if chunk == cast and p), marker)
        try:
            built.append((at, {"id": sid, "label": label, **getattr(r, fn)()}))
        except Chybi as e:
            hit(at, e)
    whole = squash(_said({"plan": "", "step": ""}, [], [c for _, c in built]))  # the chunk's cards side by side
    for at, c in built:
        gone = missing(r.p, c["id"], whole)
        if gone:
            hit(at, "Karta „%s“ by vynechala text „%s…“, napiš ho jako řádek „- **…:** …“ pod nadpisem části"
                % (c["label"], gone[0][:40]))
    return out
