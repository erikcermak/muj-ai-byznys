"""Rule patterns from the data file: per-line rules (P-*) and message blocks (G4). The patterns live in data only.
`outside` (both kinds): places a rule skips, each a chunk id (`muj-start`) or a heading text (`Prvních 30 dní`)."""
import re

from cast import useky
from radky import QUOTE_RE, bez_vs, nadpis

SENTENCE_END = re.compile(r"[.!?…]+(?=\s|$|[“\"])")


def _plati(rule, plan, i, lessons):
    """`scope` is „plan“ or alternatives „K01-P20|Moje nabídky“: a lesson of this chunk or a section heading."""
    if rule["scope"] == "plan":
        return True
    for part in rule["scope"].split("|"):
        if part in lessons or (not re.match(r"K\d+-P\d+$", part) and plan.pod(i, part)):
            return True
    return False


def ukazka(s):
    s = " ".join(s.split())
    return s if len(s) <= 80 else s[:77] + "…"


def _vety(block):
    return len([s for s in SENTENCE_END.split(block) if re.search(r"[^\W\d_]", s)])


def _mimo(rule, plan, i, chunk_at):
    return any(name == chunk_at.get(i) or plan.pod(i, name) for name in rule.get("outside") or ())


def _zprava(rule, plan, i):
    """End line (0-based, exclusive) of the message block starting at line i, or None when it is no message."""
    j, lines = i, plan.lines
    while j < len(lines) and (j == i or not nadpis(lines[j])):
        if not lines[j].strip():
            # a greeting or subject line is often followed by 1 blank line before the body (CR-8)
            if not (rule["re"].match(lines[j - 1]) and j + 1 < len(lines) and lines[j + 1].strip()):
                break
        j += 1
    return j if _vety("\n".join(plan.lines[i:j])) >= rule["minSentences"] else None


ROW_RE = re.compile(r"^(\s*)(?:>\s*)?(?:[•◦▪*-]\s+|\d+\.\s+)?(?:\*\*)?\s*(?:[^\w\s„*]{1,8}\s*)?(?:\*\*)?\s*")
LINK_END_RE = re.compile(r"\]\([^)\s]*\)|https?://[^\s)\]]+")


def stitky_radku(lines, prefixes):
    """{line index: row prefix} for each line that is a card row starting with one of `prefixes`, and for the more
    indented lines under it (a row's sub-items belong to the row)."""
    out, open_ = {}, None
    for i, line in enumerate(lines):
        if not line.strip() or nadpis(line):
            open_ = None
            continue
        m = ROW_RE.match(bez_vs(line))
        indent, rest = len(m.group(1)), bez_vs(line)[m.end():]
        hit = next((p for p in prefixes if rest.startswith(p)), None)
        if hit:
            open_ = (indent, hit)
        elif open_ and indent <= open_[0]:
            open_ = None
        if open_:
            out[i] = open_[1]
    return out


def trh(lines, labels):
    """{line index: [(start, end)]} market-price text: a whole market row with its sub-items, and inside other lines
    the clause after a market label up to the end of its link (else to the sentence end)."""
    rows, out = stitky_radku(lines, labels), {}
    for i, line in enumerate(lines):
        if i in rows:
            out[i] = [(0, len(line))]
            continue
        for lab in labels:
            for m in re.finditer(re.escape(lab), line):
                link = LINK_END_RE.search(line, m.end())
                stop = re.compile(r"[.!?](?:\s|$)").search(line, m.end())
                end = link.end() if link else (stop.start() if stop else len(line))
                out.setdefault(i, []).append((m.start(), end))
    return out


def _bez_trhu(line, spans):
    for a, b in spans:
        line = line[:a] + " " * (b - a) + line[b:]
    return line


def zkontroluj_pravidla(plan, rules, lessons, nalez, trh=None):
    """Line rules and message blocks. `trh` = {line index: market-price spans}; a rule with `mimoTrh` never reads
    them, so a market range is no own-price range (P-CENA1)."""
    out, chunk_at = [], {i: cid for cid, a, b in useky(plan.lines) for i in range(a, b)}
    for i, line in enumerate(plan.lines):
        for r in rules:
            if not _plati(r, plan, i, lessons) or _mimo(r, plan, i, chunk_at):
                continue
            if r.get("allow") and r["allow"] in line:
                continue
            seen = QUOTE_RE.sub(lambda m: " " * len(m.group(0)), line) if r.get("skipQuoted") else line
            if r.get("mimoTrh") and trh and i in trh:
                seen = _bez_trhu(seen, trh[i])
            m = r["re"].search(seen)
            if not m:
                continue
            if r["where"] == "messageBlock" and _zprava(r, plan, i) is None:
                continue
            out.append(nalez(r["code"], r["level"], i + 1, ukazka(line[m.start():m.end()] or line), r["message_cs"]))
    return out
