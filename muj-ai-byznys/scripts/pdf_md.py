"""The plan's Markdown as blocks for plan_pdf.py: headings, paragraphs, lists, tables, quotes, lines.

Inline text becomes runs (text, style, url); style letters: b bold, i italic, h highlight, o money (orange), s struck.
A list item's or line's leading "Label:" turns bold, so the eye finds each point. Emoji are dropped, because no font on every
computer has them; ★ ☆ ➜ ✓ stay, the symbol font draws them.
"""
import re

KEEP = {0x2605, 0x2606, 0x279C, 0x2713}
LIST = re.compile(r"^(\s*)([-*•]|\d+[.)])\s+(.*)$")
TOKEN = re.compile(r"\*\*(.+?)\*\*|\[([^\]]+)\]\((https?://[^)\s]+)\)|`([^`]+)`|(https?://[^\s)<>]+[^\s)<>.,;:!?“”])"
                   r"|==(.+?)==|(?<![\w*])[*_](?=\S)(.+?)(?<=\S)[*_](?![\w*])|~~(?=\S)(.+?)(?<=\S)~~")
MONEY = re.compile(r"\d[\d\u00a0 ]*(?:,\d+)?\s?(?:Kč|€|EUR|USD|\$)(?!\w)|\$\s?\d[\d,.]*\d")
LABEL = re.compile(r"^(?!\*\*)([^:*\[\]`\n]{2,45}?:)(?=\s|$)")


def _emoji(c):
    o = ord(c)
    if o in KEEP:
        return False
    return (0x1F000 <= o <= 0x1FAFF or 0x2300 <= o <= 0x23FF or 0x2600 <= o <= 0x27BF or 0x2B00 <= o <= 0x2BFF
            or o in (0xFE0F, 0x200D, 0x20E3) or 0x1F1E6 <= o <= 0x1F1FF or 0x2190 <= o <= 0x21FF and o != 0x2192)


def _check(text):
    return re.sub(r"(^|\n)\s*\u2705\ufe0f?\s*", "\\1\u2713 ", text)


def clean(text):
    text = "".join(c for c in text if not _emoji(c))
    return re.sub(r"[ \t]{2,}", " ", text).strip()


def label(text):
    """**Label:** for a point that starts "Label: …" without bold of its own."""
    m = LABEL.match(text)
    if not m or "http" in m.group(1) or len(m.group(1).split()) > 7:
        return text
    return "**%s**%s" % (m.group(1), text[m.end(1):])


def _money(text, style):
    out, pos = [], 0
    for m in MONEY.finditer(text):
        out += [(text[pos:m.start()], style, None), (m.group(0), style + "bo", None)]
        pos = m.end()
    return out + [(text[pos:], style, None)]


def inline(text, style=""):
    """Runs [(text, style, url)] of 1 line of Markdown."""
    style = "b" if style is True else style or ""
    text, runs, pos = _check(text), [], 0
    for m in TOKEN.finditer(text):
        if m.start() > pos:
            runs += _money(text[pos:m.start()], style)
        g = m.groups()
        if g[0] is not None:
            runs += inline(g[0], style + "b")
        elif g[1] is not None:
            runs.append((g[1], style, g[2]))
        elif g[3] is not None:
            runs.append((g[3], style, None))
        elif g[4] is not None:
            runs.append((g[4], style, g[4]))
        elif g[5] is not None:
            runs += inline(g[5], style + "h")
        elif g[7] is not None:
            runs += inline(g[7], style + "s")
        else:
            runs += inline(g[6], style + "i")
        pos = m.end()
    if pos < len(text):
        runs += _money(text[pos:], style)
    out = []
    for t, b, u in runs:
        t = re.sub(r" {2,}", " ", "".join(c for c in t if not _emoji(c)))
        if t:
            out.append((t, b, u))
    if out:
        out[0] = (out[0][0].lstrip(), out[0][1], out[0][2])
        out[-1] = (out[-1][0].rstrip(), out[-1][1], out[-1][2])
    return [r for r in out if r[0]]


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(md):
    """Blocks: ("h", level, runs) · ("p", runs) · ("li", depth, marker, runs) · ("table", head, rows)
    · ("quote", blocks) · ("hr",)."""
    lines = md.replace("\r\n", "\n").split("\n")
    blocks, i, para = [], 0, []

    def flush():
        if para:
            runs = inline("\n".join(label(x) for x in para))
            if runs:
                blocks.append(("p", runs))
            para.clear()

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            flush()
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("```"):
                j += 1
            body = "\n".join(lines[i + 1:j])
            if "<svg" in body:
                if blocks and blocks[-1][0] == "p" and _plain(blocks[-1][1]).endswith(":"):
                    blocks.pop()  # "Logo 1, monogram:" says nothing without the drawing
            elif body.strip():
                blocks += [("p", inline(x)) for x in body.split("\n") if x.strip()]
            i = j + 1
            continue
        if s.startswith(">"):
            flush()
            j = i
            inner = []
            while j < len(lines) and lines[j].strip().startswith(">"):
                inner.append(re.sub(r"^\s*>\s?", "", lines[j]))
                j += 1
            sub = parse("\n".join(inner))
            if sub:
                blocks.append(("quote", sub))
            i = j
            continue
        if not s:
            flush()
        elif re.fullmatch(r"(-{3,}|\*{3,}|_{3,}|─{3,})", s):
            flush()
            blocks.append(("hr",))
        elif re.match(r"^#{1,6}\s", s):
            flush()
            level = len(s) - len(s.lstrip("#"))
            runs = inline(s[level:].strip(), True)
            if runs:
                blocks.append(("h", level, runs))
        elif s.startswith("|") and i + 1 < len(lines) and re.fullmatch(r"\|?\s*:?-{2,}.*", lines[i + 1].strip()):
            flush()
            head = [inline(c, True) for c in _cells(s)]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append([inline(c) for c in _cells(lines[j])])
                j += 1
            blocks.append(("table", head, rows))
            i = j
            continue
        elif LIST.match(line):
            flush()
            m = LIST.match(line)
            depth = len(m.group(1).replace("\t", "  ")) // 2
            marker = m.group(2).rstrip(".)") + "." if m.group(2)[0].isdigit() else "•"
            text = m.group(3)
            while (i + 1 < len(lines) and lines[i + 1].startswith("  ") and lines[i + 1].strip()
                   and not LIST.match(lines[i + 1]) and not lines[i + 1].strip().startswith(("|", ">", "#"))):
                i += 1
                text += " " + lines[i].strip()
            blocks.append(("li", min(depth, 3), marker, inline(label(text))))
        else:
            para.append(s)
        i += 1
    flush()
    return _drop_saving(blocks)


def _plain(runs):
    return "".join(t for t, _, _ in runs).strip()


def _drop_saving(blocks):
    """Without the chat's copy-into-your-document steps, which mean nothing on paper."""
    out, skip = [], False
    for b in blocks:
        if b[0] == "p" and re.match(r"^(Takhle|Takto) si .* uložíš:$", _plain(b[1])):
            skip = True
            continue
        if skip and b[0] == "li":
            continue
        skip = False
        out.append(b)
    return out
