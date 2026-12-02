"""Coverage of the ways card: the chart and table against the plan's own K01-P07 Přehled (pokryti.coverage calls it)."""
import re

from .precti import shown_text, squash

GROUPS = ("Začni hned", "Velký projekt", "Malý přivýdělek", "Odložit")
GROUP_KEY = {"Začni hned": "zacni", "Velký projekt": "velky", "Malý přivýdělek": "maly", "Odložit": "odlozit"}
WAY = re.compile(r"^(\d{1,2})\. (.+)$")


def pole(plan, pg):
    """The ways chart and table say what the plan's P07 says, read here without the page's reader: every way of a
    Přehled field is a chip in that field named as its `#### N.` heading, nothing else is charted, the table has a row
    per way, and at most 1 way, the one „Jak budu vydělávat · Způsob“ names, is marked as the student's choice."""
    ov = plan.part("K01-P07", "Přehled")
    want = {}
    for r in ov.rows() if ov else []:
        g = next((g for g in GROUPS if (r.label or "").startswith(g)), None)
        if g:
            want[GROUP_KEY[g]] = [int(n) for n in re.findall(r"\d+", r.text)]
    if not want:
        return []
    if pg.pole is None:
        return ["coverage: K01-P07 / Přehled: the ways chart is not on the page"]
    names = {}
    for p in plan.parts("K01-P07", lambda t: WAY.match(t) is not None):
        m = WAY.match(p.title)
        names.setdefault(int(m.group(1)), m.group(2))
    how = plan.part("K01-P07", "Jak budu vydělávat")
    way = how.row("Způsob") if how else None
    main = next((n for n, t in names.items() if way and squash(shown_text(t)) == squash(shown_text(way.text.rstrip(". ")))), None)
    err = []
    got = {k: [(w[0].strip(), w[1], w[2]) for w in v] for k, v in pg.pole.items()}
    for k, ns in want.items():
        here = [n for n, _, _ in got.get(k, [])]
        for n in ns:
            if str(n) not in here:
                where = next((f for f, ws in got.items() if str(n) in [x for x, _, _ in ws]), None)
                err.append("coverage: K01-P07 / Přehled: way %d is in field %s on the page, the plan has it in %s"
                           % (n, where, k) if where else "coverage: K01-P07 / Přehled: way %d is not in the chart" % n)
    planned = {str(n) for ns in want.values() for n in ns}
    err += ["coverage: K01-P07 / Přehled: the chart shows way %s, the plan's Přehled does not" % n
            for ws in got.values() for n, _, _ in ws if n not in planned]
    for label, ways in (("chart", [w for ws in got.values() for w in ws]),
                        ("table", [(w[0].strip(), w[1], w[2]) for w in pg.zpusoby])):
        shown = {n: t for n, t, _ in ways}
        for n in sorted(int(x) for x in planned):
            if label == "table" and str(n) not in shown:
                err.append("coverage: K01-P07: way %d has no row in the ways table" % n)
            elif n in names and str(n) in shown and squash(shown_text(names[n])) != squash(shown[str(n)]):
                err.append("coverage: K01-P07 / %d.: the %s calls it „%s“, the plan „%s“" % (n, label, shown[str(n)].strip()[:60], names[n][:60]))
        mains = [n for n, _, on in ways if on]
        if len(mains) > 1:
            err.append("coverage: K01-P07: the %s marks %d ways as „tvoje volba“" % (label, len(mains)))
        elif main is not None and mains != [str(main)]:
            err.append("coverage: K01-P07: the %s marks way %s as „tvoje volba“, the plan chose %d" % (label, mains[0] if mains else "none", main))
    return err
