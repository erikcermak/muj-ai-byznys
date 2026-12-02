"""The AI production line (plan 2026-12-02 §8 row contract): „Jak to vyrobím s AI“ in K01-P23, „Čas na 1 hotovou věc“,
the tools' „Cena:“ rows and the Čísla row „Co mi AI ušetří“. Plan text only, nothing recomputed into the dict.

vyroba(p) -> {kroky: [{krok, ai, nastroj, bez, s, radek}], bez, s, usetri} | None (no „Jak to vyrobím s AI“ row in
K01-P23). krok = the step's „<co>“, ai = True when AI shortens it (s < bez), radek = line index; bez/s = the sums
written in „Čas na 1 hotovou věc“, usetri = the monthly hours of „Co mi AI ušetří“; a missing row is None.
kontrola(p) -> [(kod, line index, oprava, also-involved chunk ids)]: F-CIL, each with the expected value.
"""
import re
from fractions import Fraction

from cteni import CISLA, MONEY, NUM
from pocet import _castka, _cislo, _f, _json, najdriv

P23 = "K01-P23"
RADA = "Jak to vyrobím s AI"
CAS = "Čas na 1 hotovou věc"
USETRI = "Co mi AI ušetří"
KROK = re.compile(r"^(.+?) · (.+?) · bez AI (%s) h, s AI (%s) h\.?$" % (NUM, NUM))
VYSL = re.compile(r"(%s) h\W*$" % NUM)
USETRI_RE = re.compile(r"^(?:(?:%s) − (?:%s) = )?(%s) h na 1 kus × (%s) [^\W\d_]+ měsíčně = (%s) h měsíčně"
                       % (NUM, NUM, NUM, NUM, NUM))
VZOR_U = "<S − T> h na 1 kus × <K> kusů měsíčně = <H> h měsíčně"


def _cas(v):
    """(bez, s) halves of „bez AI a + b = S h, s AI c + d = T h“, else (None, None)."""
    m = re.match(r"^bez AI (.+?), s AI (.+)$", v or "")
    return (m.group(1), m.group(2)) if m else (None, None)


def _soucet(half):
    m = VYSL.search(half or "")
    return _cislo(m.group(1)) if m else None


def _cteni(p):
    span = p.chunk(P23)
    i, _ = p.row(span, RADA) if span else (None, None)
    if i is None:
        return None
    kroky, base = [], next(ind for k, ind, _, _ in p.rows(span) if k == i)
    for j, ind, lab, v in p.rows((i + 1, span[1])):
        if ind <= base:  # only the 1st production line: a copy in „Nástroje na start“ would count every step twice
            break
        m = KROK.match(v) if re.match(r"Krok \d+$", lab) else None
        if m:
            bez, s = _cislo(m.group(3)), _cislo(m.group(4))
            kroky.append({"krok": m.group(1), "ai": s < bez, "nastroj": m.group(2), "bez": _json(bez), "s": _json(s),
                          "radek": j})
    ci, cv = p.row(span, CAS)
    halves = _cas(cv)
    ui, uv = p.row(p.part(CISLA), USETRI)
    u = USETRI_RE.match(uv or "")
    d = {"kroky": kroky, "bez": _soucet(halves[0]), "s": _soucet(halves[1]),
         "usetri": _cislo(u.group(3)) if u else None}
    return {k: (_json(x) if isinstance(x, Fraction) else x) for k, x in d.items()}, (ci, cv), (ui, uv, u)


def vyroba(p):
    """The dict above for 1 plan (cteni._Plan), or None without the production line."""
    found = _cteni(p)
    return found[0] if found else None


def _hned(p):
    """[(name, line index, „Cena:“ value)] of the K01-P23 tool cards listed in its „Hned“ row."""
    span = p.chunk(P23)
    if not span:
        return []
    _, now = p.row(span, "Hned")
    names = {t.strip() for t in (now or "").rstrip(".").split(",") if t.strip()}
    out, card = [], None
    for i in range(*span):
        m = re.match(r"^####[ \t]+\d+\.[ \t]+(.+?)[ \t]*$", p.lines[i])
        if m:
            card = m.group(1) if m.group(1) in names else None
            continue
        r = re.match(r"^- \*\*Cena:\*\*[ \t]*(.*)$", p.lines[i])
        if card and r:
            out.append((card, i, r.group(1)))
    return out


def _vydaje(p, out):
    import penize  # penize imports this module
    b = penize.blok(p)
    if b is None:
        return
    _, at, rows = b
    cil = _castka(rows.get("Cena po poplatcích", (at, ""))[1])[1] or "<měna cíle>"
    for name, _, cena in _hned(p):
        m = MONEY.search(cena)
        if not m or cena.lower().startswith("zdarma"):
            continue
        lab = "Výdaje měsíčně" if "měsíčně" in cena else "Výdaje na start"
        j, v = rows.get(lab, (at, ""))
        if _castka(m.group(0)) not in {_castka(x.group(0)) for x in MONEY.finditer(v)}:
            out.append(("F-CIL", j, "Nástroj „%s“ stojí %s (část %s): započítej „%s %s“ do řádku „- **%s:**“ v bloku "
                        "„%s“, %s." % (name, cena.rstrip("."), P23, name, m.group(0), lab, penize.BLOK, najdriv(cil)),
                        (P23,)))


def kontrola(p):
    """F-CIL findings of the production line, the tool prices and „Co mi AI ušetří“; [] without them."""
    from vazby import _bad_sum  # vazby imports penize, which imports this module
    out = []
    _vydaje(p, out)
    found = _cteni(p)
    if not found:
        return out
    d, (ci, cv), (ui, uv, u) = found
    halves = _cas(cv)
    if ci is not None and halves[0] is None:
        out.append(("F-CIL", ci, "Piš „- **%s:** bez AI <a + b + … = S> h, s AI <a + b + … = T> h“." % CAS, ()))
    for half, key, word in ((halves[0], "bez", "bez AI"), (halves[1], "s", "s AI")):
        if half is None:
            continue
        bad = _bad_sum(half)
        want = sum(Fraction(k[key]) for k in d["kroky"])
        if bad:
            out.append(("F-CIL", ci, "Výpočet nesedí: %s. Přepočítej ho." % bad, ()))
        elif d["kroky"] and _soucet(half) != want:
            out.append(("F-CIL", ci, "„%s“ %s je %s h: součet kroků „%s“." % (CAS, word, _f(want), RADA), ()))
    if ui is None:
        return out
    if not u:
        out.append(("F-CIL", ui, "Piš „- **%s:** %s“." % (USETRI, VZOR_U), (P23,)))
        return out
    diff, kusu, h = (_cislo(u.group(k)) for k in (1, 2, 3))
    if d["bez"] is not None and d["s"] is not None and diff != Fraction(d["bez"]) - Fraction(d["s"]):
        out.append(("F-CIL", ui, "Na 1 kus AI ušetří %s h: %s − %s z řádku „%s“." % (
            _f(Fraction(d["bez"]) - Fraction(d["s"])), _f(d["bez"]), _f(d["s"]), CAS), (P23,)))
    elif abs(diff * kusu - h) > Fraction(1, 100):
        out.append(("F-CIL", ui, "Výpočet nesedí: %s h × %s = %s h měsíčně." % (_f(diff), _f(kusu), _f(diff * kusu)),
                    (P23,)))
    return out

