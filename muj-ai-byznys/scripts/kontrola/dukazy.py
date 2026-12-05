"""Facts against evidence.jsonl and the saved pages (D0, D1, D3, D4).

Every link needs an evidence row (D1): no rows, or no evidence file at all, means every link is D1, never a skip.
A row's page is its `url` (after redirects) or `od` (the URL asked for).
D4 blocks a row with an empty quote, a `hodnoty` value outside the quote, a line amount outside `hodnoty`, or a quote
off its saved page; rows come from `stranka.py --najdi` only. Levels: `stranka` · `format` · `neověřeno`.
shoda.py is the one on-the-page rule, shared with najdi.py. Broken lines are skipped and named as D0 warnings.
"""
import json, re
from pathlib import Path

from adresy import URL_RE, klic, odkazy
from castky import klice
from stranka import MIN_TEXT_CHARS
from shoda import MAX_CITACE, VETA_RE, ceny, ceny_sedi, cisty, na_strance, norm, sedi
from tvary import bez_prepoctu, castky
import ceny_trhu
import pravidla
import shoda

LINK_DATE_RE = re.compile(r"\[[^\]]*\]\([^)]*\)(?:\s*,\s*(?:viděno\s+)?(?:\d{1,2}/)?\d{4})?|viděno\s+(?:\d{1,2}/)?\d{4}"
                          r"|\(?\d{1,2}/\d{4}\)?")
STAT_RE = re.compile(r"(?<!\d)(?:19|20)\d\d(?!\d)|\d+(?:[.,]\d+)?\s?%")
VADNY = "vadny_radek"
ROK_RE = re.compile(r"(?<!\d)(?:19|20)\d\d(?!\d)")
NAJDI = "najdi větu přes `stranka.py --najdi` (`SKILL.md`, „Výzkum“), jinak údaj i odkaz vynech"


def _radek(r):
    """The row with null `citace`/`hodnoty` read as empty, or None when its shape is wrong."""
    if not isinstance(r, dict) or not isinstance(r.get("url"), str):
        return None
    r = dict(r, citace=r.get("citace") or "", hodnoty=r.get("hodnoty") or [])
    ok = isinstance(r["citace"], str) and isinstance(r["hodnoty"], list) and all(isinstance(h, str) for h in r["hodnoty"])
    return r if ok else None


def nacti_dukazy(path):
    """Evidence rows of evidence.jsonl; a missing file gives []. A broken line (bad JSON, wrong shape) is kept as
    {VADNY: line_no}, so the D0 warning survives list() and every caller that passes rows through."""
    p = Path(path) if path else None
    if not p or not p.is_file():
        return []
    out = []
    for n, l in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if not l.strip():
            continue
        try:
            row = json.loads(l)
        except ValueError:
            row = None
        out.append(_radek(row) or {VADNY: n})
    return out


class Stranky:
    """muj-ai-byznys-zdroje/: index.json {klic: {soubor, stazeno, zkraceno}} + one .txt per page."""

    def __init__(self, folder):
        self.dir = Path(folder).resolve() if folder else None
        idx = self.dir / "index.json" if self.dir else None
        try:
            self.index = json.loads(idx.read_text(encoding="utf-8")) if idx and idx.is_file() else {}
        except (OSError, ValueError):
            self.index = {}
        self.index = self.index if isinstance(self.index, dict) else {}

    def text(self, url):
        """(normalised page text, zkraceno) or None when the page is not saved."""
        e = self.index.get(klic(url))
        if not self.dir or not isinstance(e, dict):
            return None
        p = (self.dir / str(e.get("soubor", ""))).resolve()
        if self.dir not in p.parents or not p.is_file():
            return None
        text = norm(cisty(p.read_text(encoding="utf-8", errors="replace")))
        return (text, bool(e.get("zkraceno"))) if len(text) >= MIN_TEXT_CHARS else None


def _v_citaci(h, citace):
    """A value is inside the quote: by amount key when it is an amount, else as normalised text."""
    return ceny_sedi(h, citace) if castky(h) else na_strance(norm(h), norm(citace))


def uroven(row, stranky):
    q = norm(row.get("citace", ""))
    if not q:
        return "neověřeno"
    page = stranky.text(row.get("url", ""))
    if page and na_strance(q, page[0]):
        return "stranka"
    return "format" if all(_v_citaci(h, row["citace"]) for h in row.get("hodnoty", [])) else "neověřeno"


def _radky_s_dukazy(line, rows):
    """Evidence rows this line leans on: by its links, or by its amounts when it has no link."""
    urls = {klic(u) for u in odkazy(line)}
    if urls:
        return [r for r in rows if _adresy(r) & urls]
    have = klice(line)
    return [r for r in rows if have & {k for h in r.get("hodnoty", []) for k in klice(h)}] if have else []


def _adresy(r):
    return {klic(u) for u in (r.get("url"), r.get("od")) if isinstance(u, str) and u}


def _kryto(token, linked):
    t = norm(token)
    for r in linked:
        if na_strance(t, norm(r.get("citace", ""))) or any(t == str(r.get(k) or "")[:4] for k in ("rok", "videno")):
            return True
    return False


def zkontroluj_dukazy(plan, rows, stranky, nalez, trh=None):
    """D0/D1/D3/D4 for every plan line; `rows` may be empty (then every link is D1). `trh` = all market-price labels
    of lekce-kontrola.json r12.rows. Only an amount in market-price text or in the clause a link closes must be in
    the linked row's `hodnoty`; own price and cost in other sentences of the line are not quotes."""
    market = pravidla.trh(plan.lines, trh) if trh else {}
    out = [nalez("D0", "varování", 0, "evidence.jsonl ř. %d" % r[VADNY], "Řádek je vadný, kontrola ho přeskočila: "
                 + NAJDI + ".") for r in rows if VADNY in r]
    rows = [r for r in rows if VADNY not in r] + ceny_trhu.dukazy()  # the dated price tables are known evidence
    known = set().union(*map(_adresy, rows))
    for i, line in enumerate(plan.lines):
        n = i + 1
        for u in odkazy(line):
            if klic(u) not in known:
                out.append(nalez("D1", "chyba", n, u, "Odkaz nemá důkaz: " + NAJDI + "."))
        linked = _radky_s_dukazy(line, rows)
        if odkazy(line):
            rest = LINK_DATE_RE.sub(" ", line)
            for c in castky(rest):  # digit-bounded: a bare low end „3“ never eats the „3“ of „2023“
                rest = re.sub(r"(?<!\d)%s(?!\d)" % re.escape(c.raw), " ", rest, count=1)
            for tok in STAT_RE.findall(URL_RE.sub(" ", rest)):
                if not _kryto(tok, linked):
                    out.append(nalez("D3", "chyba", n, tok, "Rok nebo procento není v citaci zdroje: "
                                     + NAJDI + "."))
        out.extend(_d4(n, line, linked, stranky, nalez, list(market.get(i, ())) + _u_odkazu(line)))
    return out


LINK_RE = re.compile(r"\[[^\]]*\]\([^)\s]*\)|https?://[^\s)\]]+")
CLAUSE_END_RE = re.compile(r"[.!?;](?:\s|$)")


def _u_odkazu(line):
    """Spans of the clause each link closes: from the previous link or sentence/`;` end up to the link's end."""
    out, prev = [], 0
    for m in LINK_RE.finditer(line):
        ends = [e.end() for e in CLAUSE_END_RE.finditer(line, prev, m.start())]
        out.append((ends[-1] if ends else prev, m.end()))
        prev = m.end()
    return out


def _amounts_in(line, spans):
    """Amounts (shoda.Cena) whose text starts inside one of the market spans of the line."""
    line = bez_prepoctu(URL_RE.sub(lambda m: " " * len(m.group(0)), line))
    out, at = [], 0
    for c in ceny(line):
        at = line.find(c.castka.raw, at)
        if any(a <= at < b for a, b in spans):
            out.append(c)
        at += len(c.castka.raw)
    return out


def _ceny_radku(r):
    """The row's `hodnoty` amounts with the period its quote writes after them."""
    keys = klice(" ".join(r.get("hodnoty", [])))
    return [c for c in ceny(r.get("citace", "")) if c.castka.klic in keys]


def _d4(n, line, linked, stranky, nalez, spans):
    out = []
    if odkazy(line) and linked:
        for c in _amounts_in(line, spans):
            if not any(sedi(c, h) for r in linked for h in _ceny_radku(r)):
                out.append(nalez("D4", "chyba", n, c.castka.raw, "Částka není v důkazu k odkazu: " + NAJDI +
                                 "; vlastní cenu dej na řádek bez odkazu. Přepočet piš hned za cenu: „3 500 $ (asi "
                                 "80 000 Kč)“."))
    for r in linked:
        what, q = (r.get("hodnoty") or [r.get("url", "")])[0], norm(r.get("citace", ""))
        if not q:
            out.append(nalez("D4", "chyba", n, what, "Citace z %s je prázdná: %s." % (r.get("url", ""), NAJDI)))
            continue
        for h in r.get("hodnoty", []):
            if not _v_citaci(h, r["citace"]):
                out.append(nalez("D4", "chyba", n, h, "Hodnota není v citaci z %s: %s." % (r.get("url", ""), NAJDI)))
        if r.get("zdroj") == "tabulka":  # the dated table is its own source; its quote is the row itself
            continue
        page = stranky.text(r.get("url", ""))
        if page is None or not na_strance(q, page[0]):  # SEC-4: a row must sit on its saved page
            out.append(nalez("D4", "chyba", n, what, "Citace z %s není na uložené stránce: %s." % (r.get("url", ""), NAJDI)))
    return out


def radek_ze_stranky(veta, url, text, volne=False):
    """The evidence row {url, citace, hodnoty, rok?, zdroj} for `veta` on this page text, or None. `citace` is page
    text only: 1–3 of its sentences, else a ≤ MAX_CITACE window of its words; never the search text. `volne`: the
    shoda.veta fallback instead of the exact search (najdi.py runs it only after no page had an exact hit)."""
    q, page, on = norm(veta), norm(text), na_strance
    if len(q) < 3:
        return None
    if volne:
        citace = shoda.veta(veta, text)
    elif not on(q, page):
        return None
    else:
        sents = [" ".join(s.split()) for s in VETA_RE.split(text) if s.strip()]
        citace = next((c for w in (1, 2, 3) for i in range(len(sents)) for c in [" ".join(sents[i:i + w])]
                       if len(c) <= MAX_CITACE and on(q, norm(c)) and on(norm(c), page)), None)
        citace = citace or _okno(q, text.split(), page)
    if citace and not on(norm(citace), page):
        return None
    row = citace and _radek({"url": url, "citace": citace, "hodnoty": _hodnoty(citace)})
    if not row or not all(_v_citaci(h, citace) for h in row["hodnoty"]):
        return None
    row = {"url": url, "citace": citace, "hodnoty": row["hodnoty"]}
    amounts = [c.raw for c in castky(citace)]  # „2026 Kč“ is a price, not a year; a bare „3“ never hides „2023“
    years = {y for y in ROK_RE.findall(citace) if not any(re.search(r"(?<!\d)%s(?!\d)" % y, a) for a in amounts)}
    if len(years) == 1:
        row["rok"] = years.pop()
    row["zdroj"] = "stranka"
    return row


def _okno(q, words, page):
    """The middle one of the ≤ MAX_CITACE runs of page words that hold `q`; no run starts or ends inside a number."""
    hits = []
    for s in range(len(words)):
        if s and words[s][:1].isdigit() and words[s - 1][-1:].isdigit():
            continue
        e, n = s, -1
        while e < len(words) and n + 1 + len(words[e]) <= MAX_CITACE:
            n, e = n + 1 + len(words[e]), e + 1
        while s < e < len(words) and words[e - 1][-1:].isdigit() and words[e][:1].isdigit():
            e -= 1
        c = " ".join(words[s:e])
        if na_strance(q, norm(c)):
            hits.append(c)
        elif hits:
            break
    c = hits[len(hits) // 2] if hits else None
    return c if c and na_strance(norm(c), page) else None


def _hodnoty(citace):
    """Amounts as they stand in the quote, market conversions („(asi 80 000 Kč)“) left out; a range stays whole."""
    text, out, at, low = bez_prepoctu(citace), [], 0, None
    for c in castky(text):
        if not klice(c.raw):  # the low end of „3 000–5 000 Kč“: kept with its high end
            low = c.raw
            continue
        start = text.find(c.raw, at)
        lo = text.rfind(low, at, start) if low else -1  # backwards, so a bare „3“ never matches inside „2023“
        raw = text[lo if lo >= 0 else start:start + len(c.raw)]
        at, low = start + len(c.raw), None
        if raw not in out:
            out.append(raw)
    return out
