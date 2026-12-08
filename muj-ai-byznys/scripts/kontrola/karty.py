"""Lesson card shapes: required rows (V1), card counts (V-POCET), the word caps on the offer sentence (V-VETA) and
the offer name (V-NAZEV), and the row-label grammar `tucne` writes on save. Rows come from the data file; only VOLNE
is a code table, until the manifest has a slot marker (ARCH-5)."""
import re

from radky import QUOTE_RE, bez_vs, nadpis
from starsi import tvar
from tvary import KARTA
from platce import PLATCE, skoro
from zdroj import napoveda, slabe
HLAVNI = "Hlavní věta · "  # prehled row per saved part (casti.md „📋 Můj plán na 1 pohled“)
# Row name -> (lesson word, what may stand there, the V1 hint's text there): the payer instead of
# „firma“/„majitel“ (SKILL.md „Když platí lidé“) and the product's sales page (cena.md).
_PLATI = "<kdo platí>"
VOLNE = {"Co to firmu stojí": ("firmu", PLATCE, _PLATI), "Kolik firmu problém stojí": ("firmu", PLATCE, _PLATI),
         "Slovy majitelů": ("majitelů", PLATCE, _PLATI),
         "Věta na hovor": ("hovor", r"(?:hovor|prodejní stránku)", "<hovor nebo prodejní stránku>")}


def _slova(s):
    return len([w for w in s.split() if re.search(r"[^\W_]", w)])


def _jmeno(prefix):
    """Row-name pattern: the lesson wording, its one VOLNE slot open."""
    if prefix not in VOLNE:
        return re.escape(prefix)
    word, alt, _ = VOLNE[prefix]
    head, tail = prefix.split(word, 1)
    return r"%s%s(?![^\W_])%s" % (re.escape(head), alt, re.escape(tail))


_LEAD = r"[ \t]*(?:>[ \t]*)?(?:(?:[-•◦▪*]|\d+\.)[ \t]+)?"
_BOLD_OUT = re.compile(r"^(%s)\*\*([^*\n]+?)\*\*[ \t]*:(.*)$" % _LEAD)
_BARE = re.compile(r"^(%s)([^:*„“`\n]+?)[ \t]*:(.*)$" % _LEAD)


def _stitky(data):
    """Regex alternatives of every row label in the data file (emoji optional, VOLNE slots open), longest first."""
    alts = {re.escape(HLAVNI + n) for c in data["chunks"] for n in c.get("makes", [])}
    for s in data["sections"] + data["parts"]:
        for r in s["cards"]["rows"]:
            emoji = "(?:%s[ \t]*)?" % re.escape(bez_vs(r["emoji"])) if r["emoji"] else ""
            alts.add(emoji + _jmeno(r["prefix"]))
    return sorted(alts, key=len, reverse=True)


def tucne(lines, data):
    """`lines` with each known row label as `**Label:**` (ARCH-1: one row grammar for every reader). Fixes
    `**Label**:` on any line and `Label:` on a list or `>` line, the bare form only for a whole label or a label
    followed by „, …“ („Týden 1, od …“). Fenced code and labels starting in „…“ or `…` stay. Idempotent."""
    alts = "|".join(_stitky(data))
    whole, start = re.compile(r"(?:%s)(?:,.*)?" % alts), re.compile(alts)
    out, fence = [], False
    for line in lines:
        if line.lstrip().startswith("```"):
            fence = not fence
            out.append(line)
            continue
        m = None if fence else _BOLD_OUT.match(line)
        if m and not start.match(bez_vs(m.group(2).strip())):
            m = None
        if m is None and not fence:
            m = _BARE.match(line)
            if m and not (m.group(1).strip() and whole.fullmatch(bez_vs(m.group(2).strip()))):
                m = None
        if m:
            rest = m.group(3)
            line = "%s**%s:**%s%s" % (m.group(1), m.group(2).strip(), " " if rest[:1] not in ("", " ", "\t") else "", rest)
        out.append(line)
    return out


def _radek_re(emoji, prefix):
    return re.compile(r"^\s*(?:>\s*)?(?:[•◦▪*-]\s+|\d+\.\s+)?(?:\*\*)?\s*%s\s*(?:\*\*)?\s*%s"
                      % (re.escape(bez_vs(emoji)), _jmeno(prefix)))


def _obor(plan, i):
    """Line of the nearest open heading of level ≤ 3: the obor a card belongs to."""
    top = [h for h in plan.stack[i] if h[0] <= 3]
    return top[-1][2] if top else 0


def stitek(row):
    return " ".join(x for x in (row["emoji"], row["prefix"]) if x)


def _napoveda(row):
    """The row label for a V1 hint: a VOLNE slot shows its placeholder, never the lesson's firm word (SKILL.md:128)."""
    if row["prefix"] not in VOLNE:
        return stitek(row)
    word, _, shown = VOLNE[row["prefix"]]
    return stitek(dict(row, prefix=row["prefix"].replace(word, shown, 1)))


def _chybi(plan, i, rows):
    body = [bez_vs(l) for l in plan.lines[i + 1:plan.konec(i)]]
    return [r for r, rx in rows if r["required"] and not any(rx.search(l) for l in body)]


def _plus(a, b):
    return tuple(x + y for x, y in zip(a, b))


def _prirad(cost, scope):
    """Candidate index per occurrence: lesson order kept, 1 occurrence per candidate while there are enough, the
    fewest missing rows, ties toward an in-scope then an earlier candidate (an out-of-scope tie would hide an error)."""
    m, k = len(cost), len(cost[0])
    once = m <= k
    key = lambda o, j: (cost[o][j], 0 if scope[j] else 1, j)  # noqa: E731
    best, back = [[key(0, j) for j in range(k)]], []
    for o in range(1, m):
        row, ptr = [], []
        for j in range(k):
            prev = [p for p in range(j if once else j + 1) if best[-1][p] is not None]
            if not prev:
                row.append(None)
                ptr.append(None)
                continue
            p = min(prev, key=lambda p: best[-1][p])
            row.append(_plus(best[-1][p], key(o, j)))
            ptr.append(p)
        best.append(row)
        back.append(ptr)
    j = min((j for j in range(k) if best[-1][j] is not None), key=lambda j: best[-1][j])
    out = [j]
    for ptr in reversed(back):
        j = ptr[j]
        out.append(j)
    return out[::-1]


def _hlava(s):
    """Group key + heading matcher: a numbered section by its `match` regex, keyed per lesson (`#### 1.` is in several
    lessons and is never split across them); any other section by its heading text as a prefix."""
    if s.get("match"):
        rx = re.compile(s["match"])
        return (s.get("lekce"), s["match"]), lambda line: bool(rx.match(line))
    head = bez_vs(s["heading"])
    return head, lambda line: bez_vs(line).startswith(head)


def _bez_tvaru(plan, i, shape):
    body = [bez_vs(l) for l in plan.lines[i + 1:plan.konec(i)]]
    return [r for r in shape if not any(_radek_re("", r).search(l) for l in body)]


def _ma_tvar(plan, i, shape):
    return not _bez_tvaru(plan, i, shape)


def prirad(plan, kandidati, hlasit=lambda s: True):
    """[(line index, section, missing required rows)] for every card heading of an in-scope section. `kandidati` =
    sections in lesson order; a heading several of them share is split between them in that order, so a lesson's
    rows are never asked of another lesson's block."""
    groups = {}
    for s in kandidati:
        key, test = _hlava(s)
        groups.setdefault(key, (test, []))[1].append(s)
    out = []
    for test, group in groups.values():
        occ = [i for i, line in enumerate(plan.lines) if nadpis(line) and test(line)]
        if not occ:
            continue
        group = [tvar(s, occ, lambda i, r: _ma_tvar(plan, i, [r])) for s in group]
        rows = [[(r, _radek_re(r["emoji"], r["prefix"])) for r in s["cards"]["rows"]] for s in group]
        missing = [[_chybi(plan, i, rs) for rs in rows] for i in occ]
        pick = _prirad([[len(x) for x in m] for m in missing], [hlasit(s) for s in group]) if len(group) > 1 \
            else [0] * len(occ)
        out += [(i, group[j], miss[j]) for i, j, miss in zip(occ, pick, missing) if hlasit(group[j])]
    return sorted(out, key=lambda h: h[0])


def radky_karet(plan, hits, nalez, zdroje=None, pokus=1):
    """V1: every required row of each assigned card, its source links (zdroj.py), and the per-obor card count."""
    out, per_obor = [], {}
    for i, s, miss in hits:
        per_obor.setdefault(id(s), (s, {}))[1].setdefault(_obor(plan, i), []).append(i)
        for r in miss:
            hint = "Do karty doplň řádek „**%s:**“ podle vzoru lekce." % _napoveda(r)
            n, msg = skoro(plan, i, r["prefix"]) or (i, hint)
            out.append(nalez("V1", "chyba", n + 1, plan.lines[n].strip(), msg))
    rx = lambda r: _radek_re(r["emoji"], r["prefix"])  # noqa: E731
    out += [nalez("V1", "chyba", n + 1, plan.lines[n].strip(), napoveda(r) % (_napoveda(r), have, need))
            for n, r, have, need in slabe(plan, hits, rx, zdroje, pokus)]
    for s, obory in per_obor.values():
        want = s["cards"].get("perObor")
        for obor, found in obory.items():
            if obor and want and len(found) != want:
                out.append(nalez("V1", "chyba", obor, plan.lines[obor - 1].strip(),
                                 "V oboru má být %d× „%s“, je jich %d." % (want, s["heading"], len(found))))
    return out


LETTER_RE = re.compile(r"^#+[ \t]+([A-Z])\d")


def _jednotky(plan, per, found):
    """Groups of card lines a count is taken over: the answer, each obor, 1 obor letter, or each letter."""
    if per == "odpoved":
        return [found]
    if per == "obor":
        groups = {}
        for i in found:
            groups.setdefault(_obor(plan, i), []).append(i)
        return list(groups.values())
    letters = {}
    for i in found:
        m = LETTER_RE.match(plan.lines[i])
        letters.setdefault(m.group(1) if m else "", []).append(i)
    if per == "pismeno":
        return list(letters.values())
    return [letters.get(per, [])] if re.fullmatch(r"[A-Z]", per) else None


def pocty(plan, hits, sekce, counts, lessons, nalez):
    """V-POCET: how many cards of a section the lesson asks for (C2 `counts`). Only counts naming a section are
    countable; `obor:<kind>` is `perObor` in V1. `lessons` = the lessons whose answer this text holds."""
    out = []
    for c in counts:
        if c["cast"] not in lessons or not c.get("section") or c["per"].startswith("obor:"):
            continue
        s = next((x for x in [h[1] for h in hits] + sekce
                  if x.get("lekce") == c["cast"] and x["heading"] == c["section"]), None)
        if s is None:
            continue
        shape = s["cards"]["shapes"][c["shape"]] if "shape" in c else None
        for unit in _jednotky(plan, c["per"], [i for i, x, _ in hits if x is s]) or []:
            n = len([i for i in unit if shape is None or _ma_tvar(plan, i, shape)])
            if c["min"] <= n <= c["max"]:
                continue
            want = str(c["min"]) if c["min"] == c["max"] else "%d až %d" % (c["min"], c["max"])
            at = unit[0] if unit else next((i for i, x, _ in hits if x.get("lekce") == c["cast"]), 0)
            whole = " se všemi řádky vzoru" if "shape" in c else ""
            out.append(nalez("V-POCET", "chyba", at + 1, plan.lines[at].strip() if plan.lines else "",
                             "Karet „%s“%s má být %s%s, je jich %d." % (
                                 s["heading"], whole, want, "" if c["per"] in ("odpoved", "pismeno", "obor")
                                 else " v oboru %s" % c["per"], n) + _co_chybi(plan, unit, shape)))
    return out


def _co_chybi(plan, unit, shape):
    i = next((i for i in unit if shape and _bez_tvaru(plan, i, shape)), None)
    return "" if i is None else " Kartě „%s“ chybí řádek „**%s:**“." % (
        plan.lines[i].strip(), ":**“, „**".join(_bez_tvaru(plan, i, shape)))


def karta(line):
    """The offer card heading match (tvary.KARTA, the one card parser), only on a `#` heading line."""
    return KARTA.match(line) if nadpis(line) else None


def delky(plan, limits, nalez):
    out, words, names = [], limits.get("sentenceWords"), limits.get("nameWords")
    for i, line in enumerate(plan.lines):
        m = karta(line)
        if m and names and _slova(m["nazev"]) > names:
            out.append(nalez("V-NAZEV", "chyba", i + 1, m["nazev"],
                             "Název nabídky má %d slov, zkrať ho na nejvýš %d." % (_slova(m["nazev"]), names)))
        if words and "💬" in line:
            q = QUOTE_RE.search(line)
            if q and _slova(q.group(0)) > words:
                out.append(nalez("V-VETA", "chyba", i + 1, q.group(0)[1:-1],
                                 "Věta nabídky má %d slov, zkrať ji na nejvýš %d." % (_slova(q.group(0)), words)))
    return out
