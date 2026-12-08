"""Month-row checks behind penize.kontrola (plan 2026-12-02 §7 I5): the written month rows, the 30-day tie, the
„Kdy cíl vyjde“ row and the money sentences (goal month, 30-day „Cíl“, „Kdy nejsem v minusu“) against the count `d`.
penize.py is the door; import from it."""
import math
import re
from fractions import Fraction

from cteni import CISLA, MENA, MONEY
from pocet import CONTENT_WORK, HORIZONT, JEDNOTKA, KDY, LABEL, MESICE, RADKU, V_MESICI, _castka, _cislo, _f, _tvar

CIL_VYJDE = re.compile(r"[Cc]íl\b[^.\n|]{0,60}?\bvyjde\b[^.\n|]{0,40}?\bve? (%s) (\d{4})" % "|".join(V_MESICI))
NULA = re.compile(r"(?<![\d,.])0 ?(?:%s)(?!\w)" % MENA)
MINUS = "Kdy nejsem v minusu"


def _kdo(d):
    """The reach unit as penize._radek words it: people are „oslovených“, visits and views keep their unit."""
    j = JEDNOTKA[d["druh"]["kudy"]]
    return "oslovených" if j == "lidí" else j


def _mesice(p, span):
    """{n: (line index, label month word, label year, value)} of the written month rows."""
    out = {}
    for i, _, lab, v in p.rows(span):
        m = LABEL.match(lab)
        if m:
            out.setdefault(int(m.group(1)), (i, m.group(2), m.group(3), v))
    return out


def _dny30(p):
    span, chunk = p.part("Prvních 30 dní"), p.chunk("prvnich-30-dni")
    return span, sorted(set(range(*span) if span else ()) | set(range(*chunk) if chunk else ()))


def _tie(p, d, out):
    """The 30-day tie (I5.4): „Do dne 30 … N plateb“ and „Klienti v měsíci 1“ equal the count."""
    span, lines = _dny30(p)
    for i in lines:
        line = p.lines[i]
        k = line.find("Do dne 30")
        m = re.search(r"(?<![\d,])(\d+) plat(?:ba|by|eb)\b", line[k:]) if k >= 0 else None
        if m and int(m.group(1)) != d["dny30"]["plateb"]:
            out.append(("F-CIL", i, "Do dne 30 vyjde %d plateb: %s %s ÷ %s = %d, jako měsíc 1 v části „%s“."
                        % (d["dny30"]["plateb"], _f(d["dny30"]["lide"]), _kdo(d), _f(d["vstupy"]["1 platba z"]),
                           d["dny30"]["plateb"], CISLA)))
    rows = [(i, v) for i, _, lab, v in p.rows((lines[0], lines[-1] + 1) if lines else None)
            if lab == "Klienti v měsíci 1"]
    i, v = rows[0] if rows else (None, None)
    n = _cislo(v) if v else None
    if n is not None and n != d["mesice"][0]["novi"]:
        out.append(("F-CIL", i, "Klienti v měsíci 1 jsou %d, opiš je z části „%s“ (Měsíc 1)." %
                    (d["mesice"][0]["novi"], CISLA)))
    weeks = p.pod(span, "Týden") if span else []
    if d["druh"]["kudy"] == "můj obsah" and span and not any(CONTENT_WORK.search(x) for _, b in weeks for x in b):
        kusy = d["vstupy"]["Kusy obsahu týdně"]
        out.append(("F-CIL", weeks[0][0] if weeks else span[0], "Cesta „můj obsah“ počítá zobrazení, tak do týdnů dej "
                    "zveřejnění obsahu (%s %s týdně), jinak měsíc 1 nemá z čeho." % (
                        _f(kusy), "kusu" if kusy != int(kusy) else _tvar(kusy, ("kus", "kusy", "kusů")))))  # 2,5 kusu


def _proc(d, m):
    if m["prijem"] == 0:
        return "%s %s ÷ %s = %s plateb dohromady" % (_f(m["lide"]), _kdo(d), _f(d["vstupy"]["1 platba z"]),
                                                     _f(math.floor(sum(x["lide"] for x in d["mesice"][:m["n"]])
                                                                   / Fraction(d["vstupy"]["1 platba z"]))))
    return "%d %s aktivních, %d nových" % (m["aktivni"], _tvar(m["aktivni"], d["kus_tvary"]), m["novi"])


def _kdy_check(p, span, d, want, anchor, out):
    if not d["cil"] or (d["mesic_cile"] and d["mesic_cile"]["n"] <= RADKU):
        return
    i, v = p.row(span, KDY)
    g = d["mesic_cile"]
    need = ["%s %d" % (MESICE[g["mesic"] - 1], g["rok"])] if g else \
        (["90 dní", _f(d["cil_90"])] if d["cil_90"] else ["90 dní"])
    if v is None or not all(x in v for x in need):
        out.append(("F-CIL", i if i is not None else anchor, "Napiš řádek „%s“." % want[-1].strip()[2:]))


def navrat(d):
    """The „Kdy nejsem v minusu“ sentence of the count (sekce-dokumentu.md, Čísla)."""
    b = d["navrat"]
    if b is None:
        return "Kdyby to šlo podle těchto čísel, vložené peníze se mi do %d měsíců nevrátí." % HORIZONT
    return "Kdyby to šlo podle těchto čísel, vložené peníze se mi vrátí asi v měsíci %d, %s %d." % (
        b["n"], MESICE[b["mesic"] - 1], b["rok"])


def _vety(p, span, d, out):
    """Written sentences that repeat a computed fact: „Cíl vyjde v <měsíc> <rok>“, the 30-day „Cíl“ amounts and
    „Kdy nejsem v minusu“ (fix round 2026-12-02 ARCH-1)."""
    g, mena = d["mesic_cile"], d["mena"]
    for i, line in enumerate(p.lines if d["cil"] else ()):
        for m in CIL_VYJDE.finditer(line):
            if not g or (V_MESICI.index(m.group(1)) + 1, int(m.group(2))) != (g["mesic"], g["rok"]):
                out.append(("F-CIL", i, "Plán píše „%s“, ale podle výpočtu %s." % (m.group(0), (
                    "cíl vyjde v měsíci %d, %s %d: napiš „v %s %d“" % (g["n"], MESICE[g["mesic"] - 1], g["rok"],
                                                                        V_MESICI[g["mesic"] - 1], g["rok"]))
                    if g else "cíl do %d měsíců nevyjde: tu větu smaž" % HORIZONT)))
    v, first = d["vstupy"], d["mesice"][0]["prijem"]
    ok = [first, v["cena"]] + ([v["Nastavení"]] if v.get("Nastavení") else [])
    _, lines = _dny30(p)
    for i, _, lab, text in p.rows((lines[0], lines[-1] + 1) if lines else None):
        for m in MONEY.finditer(text) if lab == "Cíl" else ():
            x, cur = _castka(m.group(0))
            if cur == mena and all(abs(x - Fraction(y)) > Fraction(1, 2) for y in ok):
                out.append(("F-CIL", i, "Částka %s %s v řádku „Cíl“ části „Prvních 30 dní“ není měsíc 1 z výpočtu: "
                            "měsíc 1 přinese %s %s. Napiš částku měsíce 1, nebo jen cenu %s %s%s." % (
                                _f(x), mena, _f(first), mena, _f(v["cena"]), mena,
                                " či nastavení %s %s" % (_f(v["Nastavení"]), mena) if v.get("Nastavení") else "")))
    i, text = p.row(span, MINUS)
    if i is None:
        return
    b, want = d["navrat"], navrat(d)
    if NULA.search(text):
        out.append(("F-CIL", i, "V řádku „%s“ nepiš 0 %s, protože Claude Pro platíš každý měsíc. Napiš: „%s“"
                    % (MINUS, mena, want)))
    elif not (("v měsíci %d," % b["n"] in text and "%s %d" % (MESICE[b["mesic"] - 1], b["rok"]) in text) if b
              else "nevrátí" in text):
        out.append(("F-CIL", i, "Řádek „%s“ opiš z výpočtu: „%s“" % (MINUS, want)))
