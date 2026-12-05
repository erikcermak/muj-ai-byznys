"""Trace and coverage: every number, amount and link on the page is in the plan, and every part of the obsah.py
include list is on the page (the plan read here); CR-1 grid guarantees; each slider opens on its card."""
import re

from .html import URL
from .precti import nums, shown_text, squash
from .markdown import Para, Row, Table, clean, sentences
from .obsah import DROP, INCLUDE, PRICE_ROWS, STUB_NOTE, Krok, path
from .dlazdice import spocitane
from .kratce_karty import cisty, otvira
from .nabidky import LABELS, VALUE
from .odkazy import door
from .pokryti_pole import pole
from .verze import garance, pismena, revised, verze
from .zaklad import Chyba

VALUE_ROW = LABELS[5][2]  # „Hodnota celkem“, the P21 row both grids show as VALUE
BLOCK = re.compile(r"^[A-Z]\d+ ")  # a K01-P20 offer block: „A1 „…““


def trace(pg, md, out_doc, navic=""):
    """`navic`: text computed from the plan again plus the fixed facts (kratce_cisla.zobrazene); its numbers count too."""
    err = []
    from obrazky_texty import tokens  # noqa: E402  money tokens, the one amount reader (kontrola/tvary)
    text = " ¦ ".join(pg.plan)  # a number never runs on into the next text piece
    calc = re.sub(r"<[^>]+>", " ", spocitane(md))  # the money calculator's numbers (tiles, chart): the plan's own block
    allowed = nums(md) | nums(calc) | nums(navic)
    m = re.search(r'<details class="card" id="reklamy".*?</details>', out_doc, re.S)
    if m:  # the picture count in the Reklamy key line is computed; it must equal the pictures in that card
        n = len(re.findall(r"<img ", m.group(0)))
        k = re.search(r'<span class="sum-k">(\d+)[ \u00a0]', m.group(0))
        if not k or int(k.group(1)) != n:
            err.append("trace: the Reklamy key line does not count its %d pictures" % n)
        allowed.add(str(n))
    err += ["trace: the number %s is not in the plan" % n for n in sorted(nums(text) - allowed)]
    money = {squash(t) for t in tokens(md) + tokens(calc) + tokens(navic)}
    err += ["trace: the amount „%s“ is not in the plan" % t for t in tokens(text) if squash(t) not in money]
    links = {u[:-1] if u.endswith(".") else u for u in (m.group(2) or m.group(0) for m in URL.finditer(md))}
    for tag, attrs, _, _ in pg.tags:  # SEC-3: a whole plan link (inl's grammar), never a cut-short prefix of one
        href = dict(attrs).get("href") if tag == "a" else None
        if href and not href.startswith("#") and not door(href) and href not in links:
            err.append("trace: the link %s is not in the plan" % href[:80])
    return err


def soucty(doc, jezdce):
    """(page minus its checked slider rows, errors): each `ul.sums` is its way's rows (kratce_cisla.jezdce), its
    start shown, row 1 the card's price (CR-2)."""
    err, seen = [], set()

    def slider(m):
        n = re.findall(r'id="kolik-(\d+)"', m[0])
        n = int(n[0]) if len(n) == 1 else None
        j = jezdce.get(n) if n not in seen else None
        seen.add(n)
        got = [cisty(x) for x in re.findall(r"<li[^>]*>(.*?)</li>", m[0], re.S)]
        start = [cisty(x) for x in re.findall(r'<span class="cs">(.*?)</span></p>', m[0], re.S)]
        if not j or got != [cisty(x) for x in j["texty"]] or start != got[j["start"] - 1:j["start"]]:
            err.append("trace: the slider of way %s does not show the computed sums" % n)
            return m[0]
        if not otvira(doc, n, got[0]):
            err.append("trace: the slider of way %d does not open on its card's price" % n)
        out = re.sub(r'(<span class="cs">).*?(</span></p>)', r"\1\2", m[0], flags=re.S)
        return re.sub(r"(<li[^>]*>).*?(</li>)", r"\1\2", out, flags=re.S)
    out = re.sub(r'<div class="calc".*?</ul>', slider, doc, flags=re.S)
    err += ["trace: the slider of way %d is not on the page" % n for n in sorted(set(jezdce) - seen)]
    return out, err


def units(part, mode):
    """(where, plan text) pairs the page must show for 1 included part."""
    sent, cells, labels = DROP[0][1], DROP[2][1], DROP[3][1]
    out = []

    def rows(rs, where):
        for r in rs:
            if r.label in labels and mode != "hero":
                if r.label == "Poslední věta":
                    out.append((where, r.text))
                continue
            if r.text:
                out.append((where, r.text))
            elif r.label:
                out.append((where, r.label))
            rows(r.subs, where)

    def table(t, where):
        out.extend((where, h) for h in t.head)
        seen = []
        for lab, cs, _ in t.rows:
            if all(c.strip() in cells for c in cs) or cs in seen:
                continue
            seen.append(cs)
            out.append((where, VALUE if clean(lab) == VALUE_ROW else clean(lab)))  # nabidky shows it relabelled
            out.extend((where, c) for c in cs)

    def walk(p, where):
        chat = path(p) if p.title == DROP[1][1] else []
        for b in p.blocks:
            if b in chat:
                continue
            if isinstance(b, Row):
                rows([b], where)
            elif isinstance(b, Para):
                keep = [s for s in sentences(b.text) if not sent.match(s)]
                out.extend((where, s) for s in keep)
            elif isinstance(b, Table):
                table(b, where)
            elif mode != "own":
                out.append((where, b.title))
                walk(b, where + " › " + b.title)

    if mode == "table":
        t = part.table()
        if t is not None:
            out.extend((part.title, h) for h in t.head[0:])
            for lab, cs, _ in t.rows:
                out.append((part.title, clean(lab)))
                out.extend((part.title, c) for c in cs)
        return out
    if mode == "price":
        for r in part.rows():
            if r.label and PRICE_ROWS.match(r.label) and r.label != "Omezení":
                out.append((part.title, r.text))
                rows(r.subs, part.title)
        t = part.table()
        if t is not None:
            table(t, part.title)
        for sp in part.parts():
            if sp.title == "Námitky k ceně":
                out.append((part.title, sp.title))
                walk(sp, part.title + " › " + sp.title)
        return out
    if mode == "pole":  # the rows are the chart (pole()), the paragraphs stay text
        return [(part.title, x) for b in part.blocks if isinstance(b, Para) for x in sentences(b.text) if not sent.match(x)]
    if mode == "hero":
        for r in part.rows():
            if r.label == "První krok":  # its date sits in the chip (chip()), the rest in the band (obsah.Krok)
                out.append((part.title, Krok(r.text)[0]))
            elif r.label and not r.label.startswith("Hlavní věta · "):
                out.extend((part.title, x) for x in r.text.split(" · "))
        return out
    walk(part, part.title)
    return out


def included(plan):
    """[(chunk, title, mode, card, parts)] per obsah.INCLUDE entry: the plan parts the page must show, [] when missing."""
    out = []
    for chunk, title, mode, card in INCLUDE:
        parts = plan.parts(chunk, title) if chunk is not None else [p for p in (revised(plan),) if p]
        out.append((chunk, title, mode, card, parts[:1] if isinstance(title, str) else parts))
    return out


def missing(plan, card, whole):
    """Plan texts of `card` that the squashed page text `whole` lacks (the coverage rule of 1 card)."""
    return [txt for _, _, mode, c, parts in included(plan) if c == card for p in parts for _, txt in units(p, mode)
            if squash(shown_text(txt)) not in whole]


def coverage(plan, pg):
    """(errors, warnings): every included part on the page. A card whose part is missing from the plan may show the
    „Doplníš“ stub instead (ARCH-2): its parts are excused with 1 warning; a missing hero part is always an error."""
    whole = squash(" ".join(pg.all))
    err, warn = [], []
    try:
        found = included(plan)
    except Chyba as e:
        return ["coverage: %s" % e], []
    stub = {card for chunk, _, mode, card, parts in found if not parts and mode != "hero"
            and squash(STUB_NOTE) in squash("".join(pg.cards.get(card, [])))}
    for chunk, title, mode, card, parts in found:
        name = "%s / %s" % (chunk or "*", title if isinstance(title, str) else "A, …")
        if card in stub:
            if not parts:
                warn.append("coverage: the plan has no part %s, so card #%s is a „Doplníš“ stub" % (name, card))
            continue
        if not parts:
            err.append("coverage: the plan has no part %s" % name)
        for p in parts:
            for where, txt in units(p, mode):
                if squash(shown_text(txt)) not in whole:
                    err.append("coverage: %s / %s: „%s…“ is not on the page" % (p.chunk, where, txt[:60]))
            err += chip(p, pg) if mode == "hero" else pole(plan, pg) if mode == "pole" else []
    g_err, g_warn = guarantees(plan, pg)
    return err + g_err, warn + g_warn


def chip(part, pg):
    """The hero's first-step chip says exactly the day and date obsah.Krok reads from „První krok“; no date, no chip."""
    r = part.row("První krok")
    k = Krok(r.text if r else "")
    want = ["%s %s" % k[1:]] if k[2] else []
    got = [re.sub(r"\s+", " ", c).strip() for c in pg.chips]
    if got == want:
        return []
    return ["coverage: the first-step chip says „%s“, the plan's „První krok“ says „%s“"
            % (" | ".join(got) or "no chip", want[0] if want else "no date")]


def guarantees(plan, pg):
    """CR-1: the grid's Garance cell of each offer column names the guarantee (`Garance „…“`) of that letter's latest
    version (verze.py): a letter only K01-P20 saved -> the 🧯 row of the P20 block its „name“ names; a letter re-saved
    later (K01-P24) -> its own „Nabídka a garance“ row, never a P20 block. Forms: kontrola's vazby.NAMED (verze.garance).
    (errors, warnings): no grid at all means the offers card shows the plan text (prosa.py), a warning."""
    grid = next((t for t in pg.tables if any(r and squash(r[0][0]) == "garance" for r in t)), None)
    if grid is None:
        return [], ["coverage: the offer grid has no Garance row"] if plan.part("K01-P20", lambda t: BLOCK.match(t)) else []
    row = next(r for r in grid if r and squash(r[0][0]) == "garance")
    try:
        versions = pismena(verze(plan))
    except Chyba as e:
        return ["coverage: %s" % e], []
    err = []
    for j, (_, badge) in enumerate(grid[0][1:], 1):
        L = badge.strip()[:1]
        subs = versions.get(L, [])
        if len(subs) == 1:
            q = re.search(r"„(.+)“$", subs[0].title)
            blk = next((b for b in plan.parts("K01-P20", lambda t: BLOCK.match(t)) if b.title[:1] == L and q
                        and "„%s“" % q.group(1) in b.title), None)
            r, where = (blk.row("Když to nevyjde") if blk else None), "K01-P20 / offer %s: no 🧯 row" % (L or "?")
        else:
            r = subs[-1].row("Nabídka a garance") if subs else None
            where = "%s / offer %s: no „Nabídka a garance“ row" % (subs[-1].chunk if subs else "?", L or "?")
        g = next((m for m in (garance().match(x) for x in sentences(r.text)) if m), None) if r else None
        if g is None:
            err.append("coverage: %s with a guarantee name (Garance „…“)" % where)
        elif j >= len(row) or squash(g.group(0)) not in squash(row[j][0]):
            err.append("coverage: the offer grid Garance cell of %s lacks %s" % (L, g.group(0)))
    return err, []
