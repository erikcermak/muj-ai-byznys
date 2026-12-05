"""Where the buyers are, per obor (plan 2026-12-02 Wave 2 contract B): 1 reader for the Rychlý check and both pages.

mista(p) -> {rychly, line, obory: [{letter, obor, line, mista: [{nazev, typ, proc, co, line}], spatne: [line]}]} | None
(p = cteni._Plan). Rychlý: `### Kde najdu zákazníky` in chunk rychly-nabidky, `#### Obor A, <obor>` and rows
`- **<Název>** (<typ>): <proč> · <co udělat>`; `spatne` = list lines in that shape's place that do not parse.
Úplný: K01-P22's channel cards `Obor A: <obor>` › `N. <kanál>` (Co tam uděláš, the 1st „Proč se to k tobě hodí“
line); the type comes from the channel name (TYP_SLOVA), else „web“. None = neither block in the plan.
"""
import re

from radky import nadpis

TYPY = ("instagram", "linkedin", "facebook", "tiktok", "youtube", "portal", "adresar", "trziste", "skupina", "web", "akce")
HLAVA = "Kde najdu zákazníky"
RYCHLY = "rychly-nabidky"
P22 = "K01-P22"
OBOR_R = re.compile(r"^Obor[ \t]+([A-Z]),[ \t]*(.+)$")
OBOR_U = re.compile(r"^Obor[ \t]+([A-Z]):[ \t]*(.+)$")
KANAL = re.compile(r"^\d{1,2}\.[ \t]+(.+)$")
POLOZKA = re.compile(r"^[-•*][ \t]+(.*)$")
MISTO = re.compile(r"^\*\*(?P<nazev>[^*]+?)\*\*[ \t]*\((?P<typ>[^()]+)\):[ \t]*(?P<proc>.+?)[ \t]+·[ \t]+(?P<co>.+?)[ \t]*$")
ROW = re.compile(r"^([ \t]*)[-•◦*][ \t]+\*\*(.+?):\*\*[ \t]*(.*)$")
SUB = re.compile(r"^[ \t]+[-•◦*][ \t]+(.+)$")
# Channel name word -> type (Úplný names channels, never types); the first hit wins.
TYP_SLOVA = (("instagram", "instagram"), ("linkedin", "linkedin"), ("facebook", "facebook"), ("tiktok", "tiktok"),
             ("youtube", "youtube"), ("obsah", "youtube"), ("skupin", "skupina"), ("komunit", "skupina"),
             ("akce", "akce"), ("setkání", "akce"), ("veletrh", "akce"), ("tržiš", "trziste"), ("portál", "portal"),
             ("partne", "adresar"), ("adresář", "adresar"), ("katalog", "adresar"), ("známí", "skupina"))


def _typ(nazev):
    low = nazev.casefold()
    return next((t for word, t in TYP_SLOVA if word in low), "web")


def _konec(p, i, level, b):
    j = i + 1
    while j < b and not (nadpis(p.lines[j]) and nadpis(p.lines[j])[0] <= level):
        j += 1
    return j


def _rychly(p, a, b):
    head = next((i for i in range(a, b) if nadpis(p.lines[i]) and nadpis(p.lines[i])[1].strip() == HLAVA), None)
    if head is None:
        return None
    end = _konec(p, head, nadpis(p.lines[head])[0], b)
    obory = []
    for i in range(head + 1, end):
        h = nadpis(p.lines[i])
        m = OBOR_R.match(h[1].strip()) if h else None
        if m:
            obory.append({"letter": m.group(1), "obor": m.group(2).strip(), "line": i, "mista": [], "spatne": []})
            continue
        item = POLOZKA.match(p.lines[i])
        if item and obory:
            hit = MISTO.match(item.group(1))
            if hit:
                obory[-1]["mista"].append({"nazev": hit["nazev"].strip(), "typ": hit["typ"].strip().casefold(),
                                           "proc": hit["proc"], "co": hit["co"], "line": i})
            else:
                obory[-1]["spatne"].append(i)
    return {"rychly": True, "line": head, "obory": obory}


def _kanal(p, i, end):
    """{nazev, typ, proc, co, line} of 1 P22 channel card at heading i, or None without „Co tam uděláš“."""
    nazev = KANAL.match(nadpis(p.lines[i])[1].strip()).group(1).strip()
    co, proc, under = None, None, False
    for j in range(i + 1, end):
        r = ROW.match(p.lines[j])
        if r:
            under = not r.group(1) and r.group(2).strip() == "Proč se to k tobě hodí"
            if not r.group(1) and r.group(2).strip() == "Co tam uděláš":
                co = r.group(3).strip()
            if under and r.group(3).strip() and proc is None:
                proc = r.group(3).strip()
            continue
        s = SUB.match(p.lines[j])
        if under and s and proc is None:
            proc = s.group(1).strip()
    return {"nazev": nazev, "typ": _typ(nazev), "proc": proc, "co": co, "line": i} if co else None


def _uplny(p, a, b):
    obory = []
    for i in range(a, b):
        h = nadpis(p.lines[i])
        m = OBOR_U.match(h[1].strip()) if h else None
        if not m:
            continue
        end = _konec(p, i, h[0], b)
        cards = [j for j in range(i + 1, end) if nadpis(p.lines[j]) and KANAL.match(nadpis(p.lines[j])[1].strip())]
        mista = [x for x in (_kanal(p, j, _konec(p, j, nadpis(p.lines[j])[0], end)) for j in cards) if x]
        if mista:
            obory.append({"letter": m.group(1), "obor": m.group(2).strip(), "line": i, "mista": mista, "spatne": []})
    return {"rychly": False, "line": obory[0]["line"], "obory": obory} if obory else None


def mista(p):
    """The dict above: the Rychlý block wins over P22, None when the plan has neither."""
    span = p.chunk(RYCHLY)
    found = _rychly(p, *span) if span else None
    span = p.chunk(P22)
    return found or (_uplny(p, *span) if span else None)
