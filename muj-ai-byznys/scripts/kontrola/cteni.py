"""Readers for the cross-part facts (fakta.py): normalised plan lines, part spans by heading label, `**Label:** value`
rows, amounts, dates and the 1st step of „Prvních 30 dní“. The part and row labels here are a code table until the
manifest has source-row keys (ARCH-5); rozhrani.md §2 freezes them.
"""
import datetime as dt
import re

from cast import PREHLED, useky
from radky import bez_vs, nadpis

NUM = r"\d{1,3}(?: \d{3})+(?:,\d+)?|\d+(?:,\d+)?"
MENA = r"Kč|€|EUR|£|GBP|\$|USD"  # the 1 currency list: Kč, €, £ and $ goals all reach the money checks
MONEY = re.compile(r"(%s) ?(%s)(?!\w)" % (NUM, MENA))
DATE = re.compile(r"(?<!\d)(\d{1,2})\. ?(\d{1,2})\. ?(\d{4})")
ROW = re.compile(r"^([ \t]*)(?:>[ \t]*(?:(?:[-•◦*]|\d+\.)[ \t]+)?|(?:[-•◦*]|\d+\.)[ \t]+(?:◦[ \t]+)?)\*\*(.+?):\*\*[ \t]*(.*)$")
FIRST_STEP = re.compile(r"První (?:malý )?krok|👣|(?<!\d)1\. krok")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ„\"])")
CISLA = "Čísla mého byznysu"
MESIC = "Měsíc"
LETTER = re.compile(r"^(?:[^\w\s]+[ \t]+)?(?:Obor[ \t]+([A-Z])\b|([A-Z])(?:\d+\.?|[,:]))")


def _n(s):
    return bez_vs(s).replace("\u00a0", " ").replace("\u202f", " ")


def _num(s):
    return float(s.replace(" ", "").replace(",", "."))


def _money(s):
    m = MONEY.search(s)
    return (_num(m.group(1)), m.group(1)) if m else (None, None)


def _last(s):
    found = [_num(m.group(1)) for m in MONEY.finditer(s)]
    return found[-1] if found else 0


def _date(s):
    m = DATE.search(s)
    return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None


class _Plan:
    """Normalised lines with their chunk, part spans by heading label and `**Label:** value` rows."""

    def __init__(self, lines):
        self.raw, self.lines = lines, [_n(l) for l in lines]
        self.chunks = useky(lines)
        self.pos = {cid: k for k, (cid, _, _) in enumerate(self.chunks)}
        self.at = {}
        for cid, a, b in self.chunks:
            self.at.update({i: cid for i in range(a, b)})

    def chunk(self, cid):
        return next(((a, b) for c, a, b in self.chunks if c == cid), None)

    def part(self, name):
        """(start, end) of the last part headed `#{3,4} (emoji )?name` outside prehled, else None."""
        head = re.compile(r"^(#{3,4})[ \t]+(?:[^\w\s]+[ \t]+)?%s[ \t]*$" % re.escape(name))
        found = None
        for i, line in enumerate(self.lines):
            m = head.match(line)
            if not m or self.at.get(i) == PREHLED:
                continue
            j = i + 1
            while j < len(self.lines) and not self.lines[j].startswith("<!--") and \
                    not (nadpis(self.lines[j]) and nadpis(self.lines[j])[0] <= len(m.group(1))):
                j += 1
            found = (i, j)
        return found

    def text(self, span):
        return "\n".join(self.lines[span[0]:span[1]]) if span else ""

    def rows(self, span):
        """[(line index, indent, label, value)] of the bold-label rows in span."""
        out = []
        for i in range(*span) if span else ():
            m = ROW.match(self.lines[i])
            if m:
                out.append((i, len(m.group(1)), m.group(2).strip(), m.group(3).strip()))
        return out

    def row(self, span, label):
        rows = self.rows(span)  # an exact label first, then the same label behind an emoji („🎬 Způsob“)
        return next(((i, v) for i, _, lab, v in rows if lab == label), None) or \
            next(((i, v) for i, _, lab, v in rows if re.sub(r"^[^\w]+", "", lab) == label), (None, None))

    def sub_rows(self, span, parent):
        """Rows nested under every row whose label starts with `parent`, in order."""
        out, open_ = [], None
        for i, ind, lab, v in self.rows(span):
            if open_ is not None and ind > open_:
                out.append((i, lab, v))
                continue
            open_ = ind if lab.startswith(parent) else None
        return out

    def pod(self, span, parent):
        """[(row line index, [nested line texts])] per row whose label starts with `parent`: its value, then every
        deeper line under it, plain bullets too (Rychlý week tasks carry no bold label)."""
        out, rows = [], {i: (ind, lab, v) for i, ind, lab, v in self.rows(span)}
        for i in sorted(rows):
            ind, lab, v = rows[i]
            if not lab.startswith(parent):
                continue
            body, j = [v] if v else [], i + 1
            while j < span[1] and (not self.lines[j].strip() or len(self.lines[j]) - len(self.lines[j].lstrip()) > ind):
                body += [self.lines[j].strip()] if self.lines[j].strip() else []
                j += 1
            out.append((i, body))
        return out

    def owner(self, involved):
        live = [c for c in involved if c in self.pos]
        return max(live, key=self.pos.get) if live else None

    def main_letter(self):
        stav = next((l for l in self.lines if l.startswith("**Stav:**")), "")
        m = re.search(r"Hlavní obor: ([A-Z])\b", stav)
        return m.group(1) if m else None

    def lettered(self, span):
        """[(line index, obor letter or None)] in span: a row „A, …:“ or the nearest sub-heading „Obor A“, „A1“, „A:“."""
        out, stack = [], []
        for i in range(*span) if span else ():
            h = nadpis(self.lines[i])
            if h and i > span[0]:
                m = LETTER.match(h[1])
                stack = [s for s in stack if s[0] < h[0]]
                stack.append((h[0], (m.group(1) or m.group(2)) if m else (stack[-1][1] if stack else None)))
            r = ROW.match(self.lines[i])
            own = re.match(r"([A-Z]),", r.group(2)) if r else None
            out.append((i, own.group(1) if own else (stack[-1][1] if stack else None)))
        return out

    def months(self, span):
        return [(i, v) for i, _, lab, v in self.rows(span) if re.match(r"%s \d+" % MESIC, lab)]


def _first_step(p):
    """(line index, sentence): the first sentence of the 1st task under „Týden 1“ in „Prvních 30 dní“."""
    rows = p.sub_rows(p.part("Prvních 30 dní"), "Týden 1")
    if not rows:
        return None, None
    i, _, value = rows[0]
    return i, SENTENCE_END.split(value.split("**Hotovo")[0].strip())[0]
