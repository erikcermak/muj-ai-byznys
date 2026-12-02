"""Rows and pages for plan_pdf.py: wrapped text, light tables, callouts, pictures; sections flow, blocks stay whole.

Blocks (from pdf_md.parse, plus the kinds a caller adds): ("h", level, runs) · ("p", runs) · ("lead", runs)
· ("li", depth, marker, runs) · ("quote", blocks) · ("callout", icon, blocks) · ("hr",) · ("table", head, rows)
· ("img", jpeg, w, h[, caption, max_h]). A callout icon is a name from pdf_vzhled.ICONS.
"""
import re

from pdf_vzhled import BODY, H, INK, LEAD, LINE, MB, ML, MR, MT, MUTE, ORANGE, SIZE, TEAL, TINT, W, table

GAP = {1: 36, 2: 36, 3: 26, 4: 16}


class Layout:
    def __init__(self, doc):
        self.doc, self.rows, self.prev, self.part, self.depth, self.nums, self.tied = doc, [], None, 0, 0, [], []

    def segs(self, text, style):
        """[(font, text)]: the symbol font only for characters the text font lacks."""
        style = "b" if style is True else style or ""
        main, out = {(1, 0): "B", (0, 1): "I", (1, 1): "X"}.get(("b" in style, "i" in style), "R"), []
        for c in text:
            if not self.doc.has(main, c) and not self.doc.has("S", c):
                continue  # no font has it (an emoji): leave it out instead of an empty box
            k = main if self.doc.has(main, c) else "S"
            if c == "✓":
                k = "S"
            if out and out[-1][0] == k:
                out[-1][1] += c
            else:
                out.append([k, c])
        return out

    def width(self, text, bold, size):
        return sum(self.doc.width(k, t, size) for k, t in self.segs(text, bold))

    def wrap(self, runs, size, width, color=INK):
        """Lines of pieces (x, text, bold, url, color) that fit in width."""
        words = [(p, s, u) for t, s, u in runs for w in _split(t) for p in self._fit(w, s, size, width)]
        lines, cur, x = [], [], 0.0
        for part, bold, url in words:
            w = self.width(part, bold, size)
            if part == "\n":
                while cur and cur[-1][1] == " ":
                    cur.pop()
                lines.append(cur)
                cur, x = [], 0.0
                continue
            if part == " ":
                if cur:
                    cur.append((x, part, bold, url, color))
                    x += w
                continue
            if x + w > width and cur:
                while cur and cur[-1][1] == " ":
                    cur.pop()
                lines.append(cur)
                cur, x = [], 0.0
            cur.append((x, part, bold, url, TEAL if url else ORANGE if "o" in (bold or "") and color == INK else color))
            x += w
        while cur and cur[-1][1] == " ":
            cur.pop()
        if cur:
            lines.append(cur)
        return lines

    def _fit(self, word, style, size, width):
        """A word wider than the line (a long URL) in pieces that fit, cut after / - ? & where it can."""
        if word in " \n" or self.width(word, style, size) <= width:
            return [word]
        out, cur = [], ""
        for c in word:
            while cur and self.width(cur + c, style, size) > width:
                cut = max(cur.rfind(ch) for ch in "/-?&") + 1 or len(cur)
                out.append(cur[:cut])
                cur = cur[cut:]
            cur += c
        return out + [cur]

    def text_rows(self, runs, x, width, size=BODY, lead=LEAD, color=INK, marker=None, deco=None, after=0, keep=False,
                  anchor=None):
        lines = self.wrap(runs, size, width, color) or [[]]
        for n, line in enumerate(lines):
            items = [("t", x + px, lead * 0.74, t, b, u, c, size) for px, t, b, u, c in line]
            if n == 0 and marker:
                items.append(marker)
            row = {"h": lead, "items": items, "deco": deco, "keep": keep or n < len(lines) - 1}
            if n == 0 and anchor:
                row["anchor"] = anchor
            self.rows.append(row)
        if after:
            self.space(after, deco)

    def space(self, h, deco=None):
        self.rows.append({"h": h, "items": [], "deco": deco, "space": deco is None})

    def block(self, b, x0=ML, x1=W - MR, deco=None):
        """Sections flow on; a heading never ends a page and no other block is split unless taller than a page."""
        kind, start = b[0], len(self.rows)
        if deco is None:
            self._number(b, start)
        if kind == "h":
            level, size = b[1], SIZE[b[1]]
            anchor = None if deco else (level, b[2])
            if deco is None and self.rows:
                self.space(GAP.get(level, 12))
                self.rows[-1]["keep"] = True  # the gap goes with its heading, so heading under heading chains
            start = len(self.rows)
            if level <= 2 and deco is None:  # a part: small grey "ČÁST 2" above a big heading
                self.part += 1
                self.text_rows([("ČÁST %d" % self.part, "b", None)], x0, x1 - x0, 10, 18, MUTE, keep=True, anchor=anchor)
                anchor = None
            self.text_rows(b[2], x0, x1 - x0, size, size * 1.25, INK, deco=deco, keep=True, anchor=anchor)
            self.space(max(4, size * 0.4), deco)
            for r in self.rows[start:]:
                r["keep"] = r["head"] = True
        elif kind == "p":
            self.text_rows(b[1], x0, x1 - x0, deco=deco, after=10)
        elif kind == "lead":
            self.text_rows(b[1], x0, x1 - x0, 14.5, 22, MUTE, deco=deco, after=16)
        elif kind == "li":
            if deco is None and b[1] == 0 and self.prev == "li" and self.depth > 0:
                self.rows.append({"h": 14, "items": [("r", x0, 6.5, x1 - x0, 0.6, LINE)]})  # ends a group of sub-points
            if deco is None:
                self.depth = b[1]
            indent, lab = x0 + 4 + b[1] * 15, b[2]
            marker = ("t", indent, LEAD * 0.74, lab, "b" if lab != "•" else "", None, INK, BODY)
            pad = 11 if lab == "•" else 6 + self.width(lab, True, BODY)
            self.text_rows(b[3], indent + pad, x1 - indent - pad, marker=marker, deco=deco, after=6 if b[1] == 0 else 3.5)
        elif kind == "hr":
            self.rows.append({"h": 34, "items": [("r", x0, 17, x1 - x0, 0.8, LINE)], "deco": deco, "space": deco is None})
        elif kind in ("quote", "callout"):
            inner = b[1] if kind == "quote" else b[2]
            self.callout(b[1] if kind == "callout" else _quote_icon(inner), inner, x0, x1)
        elif kind == "table":
            table(self, b[1], b[2], x0, x1)
        elif kind == "img":
            self.picture(b[1:4], *(b[4:6] if len(b) > 4 else ("", 470)), x0=x0, x1=x1)
        if kind in ("p", "lead", "li", "quote", "callout"):
            for r in self.rows[start:-1]:
                r["keep"] = True
            runs = b[-1] if kind in ("p", "lead", "li") else []
            if runs and "".join(t for t, _, _ in runs).rstrip().endswith(":"):
                self.rows[-1]["keep"] = True  # "Jak získáš zákazníky:" stays with what it introduces
        if deco is None:
            self.prev = kind

    def _number(self, b, start):
        """Numbered points stay together when there are at most 5 of them."""
        if b[0] != "li" or b[1] == 0 and not b[2][:1].isdigit():
            self.nums, self.tied = [], []
        elif b[1] == 0:
            if 0 < len(self.nums) < 5:
                for r in self.rows[self.nums[-1]:start]:
                    if not r.get("keep"):
                        r["keep"] = True
                        self.tied.append(r)
            elif len(self.nums) == 5:
                for r in self.tied:
                    r["keep"] = False
                self.tied = []
            self.nums.append(start)

    def callout(self, name, blocks, x0, x1):
        """1 tinted rounded box with a line icon; draw() merges its rows into 1 shape per page."""
        d = {"bg": TINT, "x0": x0, "x1": x1, "r": 8}
        self.space(14, d)
        self.rows[-1].update(top=True, head=True, items=[("icon", x0 + 16, 15, 16, name, TEAL)])
        for sub in blocks:
            self.block(sub, x0 + 44, x1 - 18, d)
        self.space(6, d)
        self.rows[-1]["end"] = True
        self.space(14)

    def picture(self, pic, caption, max_h, x0, x1):
        """Picture in a light rounded frame, the caption small and grey under it."""
        k = min((x1 - x0) / pic[1], max_h / pic[2])
        w, h = pic[1] * k, pic[2] * k
        x = x0 + (x1 - x0 - w) / 2
        self.rows.append({"h": h + (12 if caption else 18), "items": [("img", x, 4, w, h, tuple(pic), 8)],
                          "keep": bool(caption)})
        if caption:
            self.text_rows([(caption, "", None)], x, w, 10, 14, MUTE, after=16)

def _quote_icon(blocks):
    """An offer card (bold labels) gets a target, any other quote a calm chevron."""
    runs = [r for b in blocks if b[0] in ("p", "li") for r in b[-1]]
    return "target" if any("b" in s for _, s, _ in runs) else "chevron-right"


def _split(text):
    return [p for p in re.split(r"([ \n])", text) if p]


def _chain(rows, i):
    """Last index and height of the "keep" chain that starts at row i."""
    j, need = i, rows[i]["h"]
    while rows[j].get("keep") and j + 1 < len(rows):
        j += 1
        need += rows[j]["h"]
    return j, need


def _head_end(rows, i):
    """Last index of a heading chain starting at row i (its gap first) and the first 2 content lines under it; None if
    no heading starts here. The callout's top row counts as a heading: it never ends a page alone."""
    j, lines = i, 0
    while j < len(rows) and rows[j].get("space") and rows[j].get("keep") and not rows[j].get("head"):
        j += 1
    if j == len(rows) or not rows[j].get("head"):
        return None
    while j + 1 < len(rows):
        lines += bool(not rows[j].get("head") and rows[j]["items"])
        if lines == 2:
            break
        j += 1
    return j


def paginate(rows):
    """Pages of (y, row). A "keep" chain moves to the next page whole; a heading takes the whole block holding its 2nd
    content line, or at least those 2 lines; a chain taller than a page is marked once and flows row by row to its end.
    A table's header row repeats on the next page."""
    pages, cur, y, room, flow = [], [], MT, H - MB - MT, -1
    total = lambda a, b: sum(r["h"] for r in rows[a:b + 1])  # noqa: E731
    for i, row in enumerate(rows):
        if row.get("space") and not cur:
            continue
        end, need = _chain(rows, i) if i > flow else (i, row["h"])
        if need > room:
            flow, end, need = end, i, row["h"]
        k = _head_end(rows, i)
        if k is not None:
            tail = _chain(rows, k)[0] if k > flow else k
            for e in (max(end, tail), k):
                if total(i, e) <= room:
                    end, need = e, total(i, e)
                    break
            if end < tail:
                flow = tail
        if y + need > H - MB and cur:
            pages.append(cur)
            cur, y = [], MT
            if row.get("repeat"):
                cur.append((y, row["repeat"]))
                y += row["repeat"]["h"]
            if row.get("space"):
                continue
        cur.append((y, row))
        y += row["h"]
    if cur:
        pages.append(cur)
    return pages
