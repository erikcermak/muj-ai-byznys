"""Rychlý price block (plan 2026-12-02 G3, H1, H2, H5): the full 💰 block of 1 short one, and 1 price for a saved one.

cenik(L, v, block, s) -> the R lines of the full block. A „Cena“ or „Části“ the grammar refuses (rychly_cena.py) stays
as the model wrote it and rychly_poctive.py names it; every other line is kept. srovnej(rs) -> a block in the saved shape
with every price row written again from its „💰 Tvoje cena“, the 1 source of a later price change.
"""
import re
from fractions import Fraction

from cteni import MENA, NUM
from pocet import _castka, _f
from radky import nadpis
from rychly_cena import cena
from rychly_kapacita import RADEK
from rychly_karty import ROW, _blok, _velke, hodnoty
from rychly_zapis import R

PLAN = ("Proč se hodí", "Části", "Cena", "Omezení", "Hotová věc", "Dárek", "Záloha")  # block rows that only feed the code
CAST = re.compile(r"^[ \t]+(?:[-•◦*][ \t]+)?(?P<b>🎁[ \t]*(?:[Bb]onus[ \t]+(?:zdarma[ \t]+)?)?)?\**„(?P<n>[^“]+)“\**[:,]?[ \t]*"
                  r"(?:hodnota[ \t]+)?(?P<c>(?:%s) ?(?:%s))(?!\w)[ \t]*(?P<z>\(.*\))?[ \t.]*$" % (NUM, MENA))
TVOJE = re.compile(r"^💰 \*\*Tvoje cena:\*\*[ \t]*(.+?)\.?(?:[ \t]+Kupující dostane .*)?$")
V_TABULCE = re.compile(r"(🎁 bonus )?„([^“]+)“, hodnota ((?:%s) ?(?:%s))(?!\w)(?: (\((?:[^()]|\([^()]*\))*\)))?" % (NUM, MENA))
KRAT = (2, 10)  # the value multiple people see: whole, rounded down, never above 10


def casti(block):
    """[(name, amount text, note, bonus)] of the „Části“ lines of 1 short block, None for a line that does not parse."""
    row = hodnoty(block).get("Části")
    if row is None:
        return []
    ms = [CAST.match(r.line) for r in block[row[0] + 1:_blok(block, row[0])]]
    return [(m["n"], m["c"], m["z"] or "", bool(m["b"])) if m and _castka(m["c"])[0] > 0 else None for m in ms]


def krat(total, rok):
    """The whole-number value multiple, None outside KRAT."""
    n = int(total // rok) if rok else 0
    return n if KRAT[0] <= n <= KRAT[1] else None


def tabulka(obor, c, parts):
    """[(label, value, the input row it comes from)] of the ⭐ table."""
    total = sum((_castka(x[1])[0] for x in parts), Fraction(0))
    k = lambda x: "%s %s" % (_f(x), c["mena"]) if x else "neplatí se"  # noqa: E731
    co = ", ".join("%s„%s“, hodnota %s%s" % ("🎁 bonus " if b else "", n, x, " " + z if z else "") for n, x, z, b in parts)
    rest = total - c["rok"]
    return [("Pro koho", obor, "Cena"), ("Co v něm je", co, "Části"), ("Nastavení jednorázově", k(c["jednou"]), "Cena"),
            ("Měsíčně", k(c["mesicne"]), "Cena"), ("Hodnota celkem", k(total), "Části"),
            ("Ušetříš", k(rest) if rest > 0 else "nic", "Části"), ("Za 1. rok", k(c["rok"]), "Cena")]


def tvoje(c, parts):
    total = sum((_castka(x[1])[0] for x in parts), Fraction(0))
    n = krat(total, c["rok"])
    return "💰 **Tvoje cena:** %s.%s" % (c["text"], " Kupující dostane asi %d× víc, než zaplatí: %s ÷ %s." % (
        n, _f(total), _f(c["rok"])) if n else "")


def poradi(c):
    return "🪜 **Pořadí nabídek:** dárek ➜ Doporučený" + (" ➜ každý měsíc" if c and c["mesicne"] else "")


def cenik(L, v, block, s):
    rows, m = hodnoty(block), nadpis(block[0].line)
    get = lambda lab: rows[lab][1] if lab in rows else ""  # noqa: E731
    at = lambda lab: block[rows[lab][0]].src if lab in rows else block[0].src  # noqa: E731
    c, parts = cena(get("Cena")), casti(block)
    ok = bool(c and parts and all(parts) and {_castka(x[1])[1] for x in parts} == {c["mena"]})
    out = [R("%s 💰 %s, %s: „%s“" % ("#" * m[0], L, v["obor"], v["nazev"]), block[0].src)]
    i = 1
    while i < len(block):  # an unknown line is kept, a row that only feeds the code goes once it was read
        row, end = ROW.match(block[i].line), _blok(block, i) if ROW.match(block[i].line) else i + 1
        lab = row.group(2) if row else None
        if lab not in PLAN or (lab in ("Cena", "Části") and not ok):
            out += [r for r in block[i:end] if r.line.strip()]
        i = end
    add = lambda lab, text, src: out.append(R("%s %s" % (lab, text), src)) if text else None  # noqa: E731
    if ok:
        out += [R(x, at("Části")) for x in ("", "| | ⭐ Doporučený |", "|---|---|")]
        out += [R("| **%s** | %s |" % (a, b), at(src)) for a, b, src in tabulka(_velke(v["obor"]), c, parts)]
        out += [R("", at("Cena")), R(tvoje(c, parts), at("Cena"))]
    add("🛡️ **Nabídka a garance:**", s["veta"], v["src"])
    add("💳 **Záloha:**", get("Záloha") or s["platba"] or _velke(get("Jak ti zaplatí")), v["src"])
    add("⏳ **Omezení:**", get("Omezení"), at("Omezení"))
    bonus = next((x[0] for x in parts if x and x[3]), None)
    add("🎁 **Místo slevy:**", "Bonus „%s“." % bonus if bonus else "", at("Části"))
    out.append(R(poradi(c), at("Cena")))
    add("🗣️ **%s:**" % _veta_kde(c), pitch(s, c), at("Cena"))
    return out + [R("", out[-1].src)]


def _veta_kde(c):
    return "Věta na prodejní stránku" if c and c["kus"] else "Věta na hovor"


def pitch(s, c):
    """The 1 sentence to the buyer: the loss from 🔥, the price, the promise with its guarantee, the closing question."""
    return "„%s“" % " ".join(x for x in (s["pitch"], "Moje cena je %s." % c["text"], s["veta"],
                                         "Šlo by to takhle?") if x) if c and s["pitch"] else ""


def zkraceny(rs):
    """The short block a saved 💰 block came from, rows „Hotová věc“, „Dárek“ and the hours row only when it has them; None
    for a block written by hand."""
    _, c = srovnej(rs)
    if not c:
        return None
    co = next(r for r in rs if r.line.startswith("| **Co v něm je** |"))
    zal, om = (next((r for r in rs if r.line.startswith(x)), None) for x in ("💳 ", "⏳ "))
    out = [rs[0], R("- **Cena:** " + c["text"], rs[0].src), R("- **Části:**", co.src)]
    out += [R("  - %s„%s“ %s" % ("🎁 " if b else "", n, x), co.src) for b, n, x, _ in V_TABULCE.findall(co.line)]
    return out + [R("- " + r.line.partition(" ")[2], r.src) for r in (zal, om) if r] + [
        r for r in rs if ROW.match(r.line) and ROW.match(r.line).group(2) in PLAN + (RADEK,)]


def srovnej(rs):
    """(R lines, price | None) of a saved 💰 block: table, multiple, order and pitch follow „Tvoje cena“. A block whose
    parts do not read back exactly was written by hand and stays."""
    m = next((x for x in (TVOJE.match(r.line) for r in rs) if x), None)
    c = cena(m.group(1)) if m else None
    cells = {k.strip("* "): v for k, v in (re.findall(r"^\| ?(\*\*[^*|]+\*\*) \| (.*) \|$", r.line)[0] for r in rs if re.match(
        r"^\| ?\*\*[^*|]+\*\* \| .* \|$", r.line))}
    parts = [(n, x, z, bool(b)) for b, n, x, z in V_TABULCE.findall(cells.get("Co v něm je", ""))]
    if not c or not parts or tabulka("", c, parts)[1][1] != cells["Co v něm je"] or "Za 1. rok" not in cells:
        return rs, None
    new = {a: b for a, b, _ in tabulka(cells.get("Pro koho", ""), c, parts)}
    out = []
    for r in rs:
        cell = re.match(r"^\| ?\*\*([^*|]+)\*\* \| ", r.line)
        line = "| **%s** | %s |" % (cell.group(1), new[cell.group(1)]) if cell and cell.group(1) in new else r.line
        line = tvoje(c, parts) if TVOJE.match(line) else poradi(c) if line.startswith("🪜 ") else veta_cena(line, c)
        out.append(R(line, r.src))
    return out, c


def veta_cena(line, c):
    """The „Moje cena je …“ sentence with price `c`."""
    return re.sub(r"Moje cena je [^.“]+\.", lambda _: "Moje cena je %s." % c["text"], line)
