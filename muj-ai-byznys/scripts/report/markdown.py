"""plan.md as a tree: chunks by `<!-- cast: id -->`, parts by heading, and the rows, items, paragraphs and tables inside.

Plan(text).part(chunk, title) -> Part | None: a heading `#{3,6} (icon )?title` in that chunk, at any depth; a `#`/`##`
heading titles the plan or a chunk (zpravy.md:14) and is never a part, so `## 🧰 Nástroje na start` above P23 cannot
stand in for its `### Nástroje na start` (sekce-dokumentu.md:6). A part ends at the next heading of the same or higher
level, or at the next chunk marker. Nothing here knows a line number.
Part.blocks: Row (`**Label:** value`, icons before or inside the bold as kontrola/karty reads it, a list item or a
plain bold line, with nested subs), Para (1 plain line),
Table, and nested Part. Labels and titles lose their leading icons; values keep theirs.
"""
import re

ICON = re.compile(r"^(?:[\U0001F000-\U0001FFFF⌀-⏿☀-➿️]+\s*)+")
HEAD = re.compile(r"^(#{1,6}) (.+?)\s*$")
TITLE_LEVEL = 2  # `#` and `##`: plan and chunk titles, walked through but never matched as a part
CAST = re.compile(r"^\s*<!-- cast: ([^\s>]+) -->\s*$")
ITEM = re.compile(r"^(\s*)(?:>\s?)?(\s*)(?:[-*•◦]|\d+\.)\s+(.*)$")
LABEL = re.compile(r"^(?:%s)?\*\*(.+?):\*\*\s?(.*)$" % ICON.pattern[1:])
BOLD_ICON = re.compile(r"^\*\*" + ICON.pattern[1:])
# Rychlý mode writes in fewer chunks (plan 2026-12-02 „Interface contract“): its parts are read under the Úplný chunk ids.
ALIAS = {"rychly-nabidky": ("K01-P12+P14", "K01-P20", "K01-P21"), "rychly-start": ("prvnich-30-dni",)}
SENT = re.compile(r"(?<=[.!?“])\s+(?=[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ„])")


def clean(s):
    """A label or heading without its leading icons."""
    return ICON.sub("", s or "").strip()


def sentences(text):
    return [s for s in SENT.split(text or "") if s.strip()]


class Row:
    """1 row: `label` is None for a plain item; `text` is the plan markdown of the value; `subs` are nested rows."""
    __slots__ = ("label", "text", "line", "subs", "indent")

    def __init__(self, label, text, line, indent=-1):
        self.label, self.text, self.line, self.subs, self.indent = label, text, line, [], indent

    def __repr__(self):
        return "Row(%r, %r, %d, %d subs)" % (self.label, self.text[:30], self.line, len(self.subs))


class Para:
    __slots__ = ("text", "line")

    def __init__(self, text, line):
        self.text, self.line = text, line


class Table:
    """head = header cells after the corner; rows = [(label, cells, line)]."""
    __slots__ = ("head", "rows", "line")

    def __init__(self, head, rows, line):
        self.head, self.rows, self.line = head, rows, line

    def row(self, label):
        return next((cells for lab, cells, _ in self.rows if clean(lab.strip("*")) == label), None)


class Part:
    __slots__ = ("level", "title", "raw", "line", "end", "chunk", "blocks")

    def __init__(self, level, raw, line, chunk):
        self.level, self.raw, self.title, self.line, self.chunk = level, raw, clean(raw), line, chunk
        self.end, self.blocks = line, []

    def rows(self):
        """Every row of this part and its sub-parts, any depth, in plan order."""
        out = []

        def walk(rs):
            for r in rs:
                out.append(r)
                walk(r.subs)
        for b in self.blocks:
            if isinstance(b, Row):
                walk([b])
            elif isinstance(b, Part):
                out += b.rows()
        return out

    def row(self, test):
        """The first row whose label passes `test` (a string = equal label, or a callable)."""
        f = test if callable(test) else (lambda lab: lab == test)
        return next((r for r in self.rows() if r.label is not None and f(r.label)), None)

    def parts(self):
        return [b for b in self.blocks if isinstance(b, Part)]

    def table(self):
        return next((b for b in self.blocks if isinstance(b, Table)), None)


def _row(content, n, indent):
    m = LABEL.match(content)
    if m:
        return Row(clean(m.group(1)), m.group(2).strip(), n, indent)
    return Row(None, BOLD_ICON.sub("**", content).strip(), n, indent)


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _body(lines, first, part):
    """Blocks of 1 part body; `lines` are (line number, text) pairs without sub-part headings."""
    stack, i = [], 0
    while i < len(lines):
        n, ln = lines[i]
        i += 1
        s = ln.strip()
        if not s or s == "---" or s.startswith("<!--"):
            continue
        if s.startswith("|"):
            rows = [(n, _cells(ln))]
            while i < len(lines) and lines[i][1].strip().startswith("|"):
                rows.append((lines[i][0], _cells(lines[i][1])))
                i += 1
            rows = [(k, c) for k, c in rows if not set("".join(c)) <= set("-: ")]
            part.blocks.append(Table(rows[0][1][1:], [(c[0], c[1:], k) for k, c in rows[1:]], rows[0][0]))
            stack = []
            continue
        ind = len(ln) - len(ln.lstrip(" "))
        quoted = s.startswith(">")
        inner = s[1:].strip() if quoted else s
        m = ITEM.match(ln)
        if m:
            content = m.group(3)
            ind += len(m.group(2))
            while stack and stack[-1].indent >= ind:
                stack.pop()
            r = _row(content, n, ind)
            (stack[-1].subs if stack else part.blocks).append(r)
            stack.append(r)
            continue
        if quoted and stack and ind > stack[-1].indent >= 0:
            if inner:  # a `>` block nested in a list item: each non-empty line is 1 sub row
                stack[-1].subs.append(_row(inner, n, ind))
            continue
        if not inner:
            continue
        if LABEL.match(inner):
            stack = []
            r = _row(inner, n, -1)
            part.blocks.append(r)
            continue
        stack = []
        part.blocks.append(Para(inner, n))


class Plan:
    """The plan file as chunks of parts; a plan without chunk markers is 1 chunk ""."""

    def __init__(self, text):
        self.lines = text.split("\n")
        self.chunks, self.order = {}, []
        chunk, stack, body = "", [], {}
        top = Part(0, "", 0, "")
        stack = [top]
        body[id(top)] = []
        self.chunks[""] = top
        for n, ln in enumerate(self.lines, 1):
            m = CAST.match(ln)
            if m:
                chunk = m.group(1)
                top = Part(0, "", n, chunk)
                stack = [top]
                body[id(top)] = []
                self.chunks[chunk] = top
                self.order.append(chunk)
                continue
            h = HEAD.match(ln)
            if h:
                lv = len(h.group(1))
                while stack[-1].level >= lv:
                    stack.pop()
                p = Part(lv, h.group(2), n, chunk)
                stack[-1].blocks.append(p)
                body[id(p)] = []
                stack.append(p)
                continue
            body[id(stack[-1])].append((n, ln))
            for p in stack:
                p.end = n
        self._fill(self.chunks.values(), body)

    def _fill(self, parts, body):
        for p in parts:
            subs = p.parts()
            p.blocks = [b for b in p.blocks if not isinstance(b, Part)]
            _body(body[id(p)], p.line, p)
            p.blocks = sorted(p.blocks + subs, key=lambda b: b.line)
            self._fill(subs, body)

    def has(self, chunk):
        return bool(self._roots(chunk))

    def _roots(self, chunk):
        """The chunk itself plus every Rychlý chunk that stands in for it (ALIAS)."""
        own = [self.chunks[chunk]] if chunk in self.chunks else []
        return own + [self.chunks[a] for a, ids in ALIAS.items() if chunk in ids and a in self.chunks]

    def part(self, chunk, title):
        """A part by its icon-free title (string or test) inside `chunk`; a plan without markers searches all of it."""
        return next(iter(self.parts(chunk, title)), None)

    def parts(self, chunk, title):
        f = title if callable(title) else (lambda t: t == title)
        roots = self._roots(chunk) if self.order else [self.chunks[""]]
        out = []

        def walk(p):
            for s in p.parts():
                if s.level > TITLE_LEVEL and f(s.title):
                    out.append(s)
                walk(s)
        for root in roots:
            walk(root)
        return out
