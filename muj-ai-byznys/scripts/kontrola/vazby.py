"""Per-part fact rules (fakta.py): each `rule(p, out)` reads a cteni._Plan and appends (kod, line index, oprava,
also-involved chunk ids) for facts that tie 1 part to another: goal maths, the 1 first step, tools, trade licence,
the 🏆 guarantee name and dates, outreach caps, no problem score where people pay.
"""
import re
import sys
from pathlib import Path

import penize
from cast import PREHLED
from cteni import CISLA, FIRST_STEP, MENA, MONEY, NUM, ROW, _date, _first_step, _money, _num
from karty import karta
from radky import nadpis

START = "muj-start"  # sent first: a first step there is never fixed (CR-13)
TERM = r"(?:%s)(?: ?(?:%s))?(?: (?!a )[^\W\d_][\w-]*){0,3}" % (NUM, MENA)
EXPR_END = re.compile(r"(%s(?: ?(?:[×÷+−]|(?<= )-(?= )) ?%s)+)[ ,.]*$" % (TERM, TERM))
TOKEN = re.compile(r"%s|[×÷+−]|(?<= )-(?= )" % NUM)
GUARANTEE = "🧯 Když to nevyjde"
SCORE = re.compile(r"\((?:10|\d) z 10\b")
# Payer slot of the K01-P15 row „Co to firmu stojí“ (karty.VOLNE): another word = people pay (lekce-K01-P15.md).
PAYER = re.compile(r"(?:Co to|Kolik) ([^\W\d_]+) (?:problém )?stojí$")
SCORED = ("K01-P12+P14", "K01-P15", "K01-P20", "K01-P24")
# SK „Garancia“; someone else pays (a platform, a shop): no guarantee of ours (cena.md, hormozi-nabidka.md)
NAMED = re.compile(r"^(?:Garance|Garancia) „[^“\n]+“"
                   r"|^„?Netýk(?:á se|a sa), platí \S")


def _calc(expr):
    toks = [t.group(0) for t in TOKEN.finditer(expr)]
    if len(toks) < 3 or len(toks) % 2 == 0:
        return None
    vals = [_num(toks[0])]
    for op, t in zip(toks[1::2], toks[2::2]):
        x = _num(t)
        if op in "×÷":
            vals[-1] = vals[-1] * x if op == "×" else (vals[-1] / x if x else float("nan"))
        else:
            vals.append(x if op == "+" else -x)
    return sum(vals)


def _bad_sum(value):
    """The first `a × b … ➜/= c` step in value whose result is wrong (rounded to the shown decimals), else None."""
    segs = re.split(r"➜|=", value)
    for left, right in zip(segs, segs[1:]):
        e, r = EXPR_END.search(left.strip()), re.match(r"\s*(%s)" % NUM, right)
        if not e or not r:
            continue
        got, shown = _calc(e.group(1)), r.group(1)
        if got is None:
            continue
        tol = 0.5 * 10 ** -len(shown.split(",")[1]) + 1e-9 if "," in shown else 1 - 1e-9
        if not abs(got - _num(shown)) <= tol:
            return "%s = %s" % (e.group(1).strip(), shown)
    return None


def _cil(p, out):
    span = p.part(CISLA)
    gi, gv = p.row(span, "Cíl měsíčně")
    out += [(kod, i, oprava, ("cisla",)) for kod, i, oprava in penize.kontrola(p)]
    goal, shown = _money(gv or "")
    if not goal:
        return
    months = p.months(span)
    if not months and not penize.blok(p):
        out.append(("F-CIL", gi, "Rozepiš cíl po měsících „Měsíc 1, …“ až do měsíce, kdy vyjde.", ()))
    for i, v in months:
        bad = _bad_sum(v)
        if bad:
            out.append(("F-CIL", i, "Výpočet nesedí: %s. Přepočítej ho." % bad, ()))
    days = p.chunk("prvnich-30-dni")
    twice = re.compile(r"(?<!\d)(?<!\d )%s ?(?:%s)? ?÷" % (re.escape(shown), MENA))
    for i in range(*days) if days else ():
        if twice.search(p.lines[i]):
            out.append(("F-CIL", i, "Cíl počítá jen část „Čísla mého byznysu“: tady jen zopakuj její měsíc 1.",
                        ("cisla",)))
    ci, cv = p.row(p.part("Prvních 30 dní"), "Cíl")
    for m in MONEY.finditer(cv or ""):
        if m.group(0) not in p.text(span):
            out.append(("F-CIL", ci, "Částka %s v části „Čísla mého byznysu“ není: zopakuj její měsíc 1." % m.group(0),
                        ("cisla",)))


def _cena(p, out):
    """F-CENA: the ⭐ package of every offer costs more than 0, its setup never near its monthly amount
    (rychly_cena.blizko), read by the renderer's own sheet (report/nabidky.py); both modes: the sheet = „Tvoje cena“."""
    uplny = "K01-P21" in p.pos
    if not uplny and "rychly-nabidky" not in p.pos:
        return
    scripts = str(Path(__file__).resolve().parent.parent)
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from report.cenik import cena_sloupce, ceny_planu, neshoda
    from report.ulozeni import _Cteni
    from report.zaklad import Chybi
    import rychly_cena
    from rychly_poctive import BLIZKO
    text = "\n".join(p.raw)
    r, ceny = _Cteni(text), ceny_planu(text)
    for o in r.offers:
        L = o["letter"]
        try:
            sh = r.sheet(L)
        except Chybi:
            continue  # a missing table is V-STRANKA's finding
        part = r.p.part("K01-P21", lambda t, L=L: t.startswith(L + ", "))
        at, c = (part.line if part else o["part"].line) - 1, cena_sloupce(sh)
        for lab, chce, je in neshoda(ceny.get(L), sh):
            i = next((j for j in range(at, len(p.lines)) if re.match(r"\| ?\**%s\** \|" % lab, p.lines[j])), at)
            out.append(("F-CENA", i, "Nabídka %s: řádek „%s“ v ⭐ sloupci (%s) nesedí s „💰 Tvoje cena“ (%s). "
                        "Přepiš ten řádek na „%s“, nebo oprav „Tvoje cena“: obě stránky ukážou 1 cenu." % (L, lab, je, chce, chce), ()))
        if not uplny:
            continue
        if not any((_money(x or "")[0] or 0) > 0 for x in (sh["price"], sh["monthly"])):
            out.append(("F-CENA", at, "⭐ balíček nabídky %s stojí víc než 0 Kč: dej mu cenu (za kus, jednorázově za "
                        "nastavení nebo měsíčně za údržbu), zdarma je jen dárek nebo ukázka." % L, ()))
        elif c and c["once"] and c["monthly"] and rychly_cena.blizko(_num(c["once"]), _num(c["monthly"])):
            out.append(("F-CENA", at, "⭐ balíček nabídky %s: %s" % (L, BLIZKO % (c["once"], c["mena"], c["monthly"], c["mena"])), ()))


def _krok(p, out):
    src, step = _first_step(p)
    if not step:
        return
    want = step.rstrip(".")
    for i, line in enumerate(p.lines):
        if i != src and p.at.get(i) not in (PREHLED, START) and FIRST_STEP.search(line) and want not in line:
            out.append(("F-KROK", i, "Plán má jen 1 první krok, 1. úkol Týdne 1: „%s“. Tenhle smaž, nebo ho "
                        "zkopíruj slovo od slova." % step, (p.at.get(src),)))
    nxt = p.part("Další kroky")
    first = next((m for m in (re.match(r"1\.[ \t]+\*\*(.+?)\*\*", l) for l in p.lines[nxt[0]:nxt[1]]) if m), None) \
        if nxt else None
    if first and first.group(1).rstrip(".") != want:
        i = nxt[0] + next(k for k, l in enumerate(p.lines[nxt[0]:nxt[1]]) if l.startswith("1."))
        out.append(("F-KROK", i, "1. bod „Další kroky“ zkopíruj slovo od slova z 1. úkolu Týdne 1: „%s“" % step,
                    (p.at.get(src),)))


def _nastroj(p, out):
    rows = {}
    for i, _, lab, v in p.rows((0, len(p.lines))):
        if (lab in ("Hned", "Zatím ne") or lab.startswith("Až ")) and lab.split()[0] not in rows:
            rows[lab.split()[0]] = (i, [t.strip() for t in v.rstrip(".").split(",") if t.strip()])
    if "Hned" not in rows:
        return
    home = p.at.get(rows["Hned"][0])
    a, b = p.chunk(home) if home else (0, len(p.lines))
    card = re.compile(r"####[ \t]+\d+\.[ \t]+(.+)$")
    cards = {m.group(1).strip(): i for i in range(a, b) for m in [card.match(p.lines[i])] if m}
    used = rows["Hned"][1] + rows.get("Až", (0, []))[1]
    for t in used:
        if t not in cards:
            fix = "Nástroj „%s“ z přehledu nemá svou kartu „#### N. %s“." % (t, t)
            out.append(("F-NASTROJ", rows["Hned"][0], fix, ()))
    for t, i in cards.items():
        if t not in used:
            out.append(("F-NASTROJ", i, "Nástroj „%s“ má kartu, ale v přehledu Hned ani Až není." % t, ()))
    days = p.part("Prvních 30 dní")
    ni, nv = p.row(days, "Návod na ukázku")
    m = re.search(r"Nástroje jsou ([^.]+)", nv or "")
    for t in re.split(r", | a ", m.group(1)) if m else ():
        if t.strip() not in used:
            out.append(("F-NASTROJ", ni, "Nástroj „%s“ dej do přehledu Hned, nebo použij nástroj z něj." % t.strip(),
                        (home,)))
    for t in rows.get("Zatím", (0, []))[1]:
        for i in range(*days) if days else ():
            if t in p.lines[i]:
                out.append(("F-NASTROJ", i, "„%s“ je v přehledu „Zatím ne“: v prvních 30 dnech ho nepoužívej." % t,
                            (home,)))


def _zivnost(p, out):
    papiry = p.part("Moje firma a papíry")
    i, v = p.row(papiry, "Co založím a kdy")
    if v and re.search(r"(?<!\d)\d{1,2}\. ?\d{1,2}\.|[Tt]ýdn[ue] \d", v):
        out.append(("F-ZIVNOST", i, "Tady napiš jen podmínku (až test projde, před první platbou), datum je "
                    "v „Prvních 30 dní“.", ()))
    days = p.part("Prvních 30 dní")
    if not days or "živnos" not in p.text(days):
        return
    ti, tv = p.row(days, "Test poptávky")
    steps = (tv or "").split("➜")
    z = next((k for k, s in enumerate(steps) if "živnos" in s), None)
    pay = next((k for k, s in enumerate(steps) if "platb" in s), None)
    if len(steps) < 2 or z is None or pay is None or z > pay:
        out.append(("F-ZIVNOST", ti if ti is not None else days[0], "Napiš 1 pořadí šipkami: ohlásíš živnost ➜ "
                    "založíš platební nástroj ➜ … ➜ přijde první platba.", ()))


def _zachrany(p):
    """[(line index, value)] of the „🧯 Když to nevyjde“ row of each 🏆 card: the sentence the page's grid shows."""
    out = []
    for i, line in enumerate(p.lines):
        m = karta(line)
        if not m or m["medaile"] != "🏆":
            continue
        level, j = nadpis(line)[0], i + 1
        while j < len(p.lines) and not (nadpis(p.lines[j]) and nadpis(p.lines[j])[0] <= level):
            j += 1
        out += [(k, v) for k, _, lab, v in p.rows((i, j)) if lab == GUARANTEE][:1]
    return out


def _garance(p, out):
    for i, v in _zachrany(p):
        if not NAMED.match(v):
            out.append(("F-GARANCE", i, "1. věta řádku „%s“ u 🏆 nabídky pojmenuje garanci: „Garance „<název>“ …“."
                        % GUARANTEE, ()))
    span = p.part("Jak zakázku dodám")
    pi, pv = p.row(span, "Předání")
    if pi is None:
        return
    gi, gv = p.row(span, "Garance běží")
    if gi is None:
        out.append(("F-GARANCE", pi, "Přidej řádek „Garance běží: od <datum předání celé věci> do <datum>“.", ()))
        return
    start, handover = _date(gv), _date(pv)
    if start and handover and start < handover:
        out.append(("F-GARANCE", gi, "Garance začne až dnem předání celé věci (%d. %d. %d)."
                    % (handover.day, handover.month, handover.year),
                    ()))


def _osloveni(p, out):
    days = p.part("Prvních 30 dní")
    rows = p.sub_rows(days, "Týden ")
    if not rows:
        return
    a, b = p.chunk("prvnich-30-dni") or (0, 0)
    cap = next((re.search(r"\d+", v) for i, _, lab, v in p.rows((a, b)) if lab == "Kolik za blok"), None)
    need = re.compile(r"(?<!\d)%s (?:zpráv|správ)" % (cap.group(0) if cap else r"\d+"))
    for i, _, v in rows:
        if not need.search(v):
            out.append(("F-OSLOVENI", i, "Každý blok má oslovení: přidej „napíšeš nejvýš %s zpráv“ i do „Hotovo, "
                        "když“." % (cap.group(0) if cap else "N"), ()))


def _skore(p, out):
    """SKILL.md „Když platí lidé“: a people-pay obor measures its problem in hours or money, never „(N z 10)“."""
    payer = {}
    for i, x in p.lettered(p.chunk("K01-P15")):
        row = ROW.match(p.lines[i])
        slot = row and PAYER.match(row.group(2).strip())
        if slot:
            payer[x] = slot.group(1)
    people = {x for x, word in payer.items() if word != "firmu"}
    if not people:
        return
    for cid in SCORED:
        for i, x in p.lettered(p.chunk(cid)):
            if SCORE.search(p.lines[i]) and (x in people or (x is None and people == set(payer))):
                out.append(("F-SKORE", i, "Tady platí lidé, ne firma: místo skóre „(N z 10)“ napiš hodiny nebo "
                            "koruny za měsíc.", ("K01-P15",)))
