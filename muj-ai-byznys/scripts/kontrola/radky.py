"""Plan lines with their heading context: which `#` sections each line sits in."""
import re

HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*$")
QUOTE_RE = re.compile(r"„[^“\n]*“")
ODHAD_PROC = re.compile(r"\bodhad,[ \t]*(?:protože|pretože)", re.I)  # Rychlý stand-in for a price link, CZ or SK


def bez_vs(s):
    """Drop U+FE0F so „🗣️“ and „🗣“ compare equal."""
    return s.replace("️", "")


def nadpis(line):
    m = HEADING_RE.match(line)
    return (len(m.group(1)), m.group(2)) if m else None


class Plan:
    """lines[i] is line i + 1; stack[i] lists the open headings (level, text, line_no) at that line."""

    def __init__(self, text):
        self.lines = text.splitlines()
        self.stack, open_, fence = [], [], False
        for i, line in enumerate(self.lines):
            if line.lstrip().startswith("```"):
                fence = not fence
            h = None if fence else nadpis(line)
            if h:
                open_ = [x for x in open_ if x[0] < h[0]] + [(h[0], h[1], i + 1)]
            self.stack.append(list(open_))

    def pod(self, i, text):
        """True when line i (0-based) sits under a heading containing `text`."""
        return any(text in h[1] for h in self.stack[i])

    def konec(self, i):
        """0-based index of the next heading after line i, or len(lines)."""
        for j in range(i + 1, len(self.lines)):
            if nadpis(self.lines[j]):
                return j
        return len(self.lines)
