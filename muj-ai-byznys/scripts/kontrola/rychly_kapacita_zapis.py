"""Rychlý capacity, the writer: prepis(rs, p) -> (rs, notes, letters) is rychly-nabidky as code writes it (count over k:
the code's „Omezení“; k = 0: a longer deadline in the 🏆 card, never the buyer's own); letters = the obory whose deadline
moved. The numbers come from rychly_kapacita.kapacita, the checker's own door.
"""
import re

import karta_a  # noqa: F401  (puts scripts/ on the path for obrazky_rychle)
from cteni import SENTENCE_END, _n, _Plan
from obrazky_rychle import jazyk
from pocet import _tvar
from rychly_kapacita import LHUTA, LIMIT, PODIL, _firmy, _fraze, _h, _obory, kapacita
from rychly_zapis import R

ZNACKA = "<!-- cast: rychly-nabidky -->"
DNI = {"d": 1, "t": 7, "m": 30}  # 1 týden = 7 dnů when deadlines are compared
KDO = re.compile(r"📦[ \t]*\*\*Co přesně (\S+) dostane:\*\*")
VETA_KONEC = re.compile(r"[,;.!?]|\s(?:když|pokud|až|keď|ak)\s", re.I)
TEXT = {
    "cs": {"veta": "Na zkušební spolupráci beru %s najednou, protože se každému věnuju osobně.",
           "klient": ("klienta", "klienty", "klientů"), "dny": ("dny", "dnů"),
           "k": "Skript dal do „Omezení“ oboru %s %s najednou, protože 1 klient zabere %s a %s máš na práci asi %s. V dalších "
                "krocích piš jen tenhle počet.",
           "l": "Skript prodloužil lhůtu v oboru %s z „%s“ na „%s“, protože 1 klient zabere %s. V dalších krocích piš jen "
                "tuhle lhůtu.",
           "1": " Skript dal do „Omezení“ 1 klienta najednou."},
    "sk": {"veta": "Na skúšobnú spoluprácu beriem %s naraz, lebo sa každému venujem osobne.",
           "klient": ("klienta", "klientov", "klientov"), "dny": ("dni", "dní"),
           "k": "Skript dal do „Omezení“ oboru %s %s naraz, lebo 1 klient zaberie %s a %s máš na prácu asi %s. V ďalších "
                "krokoch píš len tento počet.",
           "l": "Skript predĺžil lehotu v obore %s z „%s“ na „%s“, lebo 1 klient zaberie %s. V ďalších krokoch píš len túto "
                "lehotu.",
           "1": " Skript dal do „Omezení“ 1 klienta naraz."}}


def _dny(predlozka, n, lang):
    """„do 21 dnů“, „za 3 dny“; SK „do 21 dní“, „za 3 dni“."""
    return "%s %d %s" % (predlozka, n, TEXT[lang]["dny"][0 if predlozka.lower() == "za" and 2 <= n <= 4 else 1])


def _posun(lines, o, off, dni, nova):
    """The 🏆 card's deadlines as long as the 💬 one (`dni` days) -> `nova`, in place; True when a line changed. The card
    name stays (other parts quote it), and so does the buyer's own deadline: 📌 sentences 2+ and a clause that names the
    buyer as „Co přesně X dostane“ does."""
    kdo = next((m.group(1) for i in range(*o["karta"]) for m in [KDO.search(_n(lines[i - off]))] if m), None)
    jeho = re.compile(r"(?<!\w)%s(?!\w)" % re.escape(kdo), re.I) if kdo else None
    zmena = False
    for i in range(o["karta"][0] + 1, o["karta"][1]):
        old = _n(lines[i - off])
        cut = SENTENCE_END.search(old, old.find(":**")) if "📌" in old else None
        head, tail = (old[:cut.start()], old[cut.start():]) if cut else (old, "")
        first = [i == o["lhuta"]]  # the 💬 deadline itself always moves

        def sub(m, head=head, first=first):
            a = max((x.end() for x in VETA_KONEC.finditer(head, 0, m.start())), default=0)
            b = next((x.start() for x in VETA_KONEC.finditer(head, m.end())), len(head))
            own, first[0] = first[0], False
            same = int(m["n"]) * DNI[m["j"][0].lower()] == dni
            return nova if same and (own or not (jeho and jeho.search(head, a, b))) else m.group(0)
        new = LHUTA.sub(sub, head) + tail
        if new != old:
            lines[i - off], zmena = new, True
    return zmena


def prepis(rs, p):
    """(rs, notes, letters): `rs` = the R lines of rychly-nabidky, `p` = the plan without it. Only an obor whose H comes
    from the 💰 row is written: an old „Omezení“ that names H stays, so the next round can still read H."""
    raw = [x for i, x in enumerate(p.raw) if p.at.get(i) != "rychly-nabidky"]  # 1 chunk, so the line offset holds
    q, off = _Plan(raw + [ZNACKA] + [r.line for r in rs]), len(raw) + 1
    lines, notes, moved = [r.line for r in rs], [], set()
    lang = "sk" if jazyk("\n".join(q.raw)) == "sk" else "cs"
    t = TEXT[lang]
    for L, o in sorted(_obory(q).items()):
        x = kapacita(q, L) if o["z_radku"] else None
        if not x:
            continue
        k, n, m = x.k, _firmy(q, o), x.lhuta
        if k == 0 and x.dny and o["karta"]:
            nova = _dny(m["p"], x.dny, lang)
            if not _posun(lines, o, off, int(m["n"]) * DNI[m["j"][0].lower()], nova):
                continue
            moved.add(L)
            note, k = t["l"] % (L, m.group(0), nova, _h(x.hodiny, lang)) + (t["1"] if n and n > 1 else ""), 1
        elif k and n and n > k:
            note = t["k"] % (L, "%d %s" % (k, _tvar(k, t["klient"])), _h(x.hodiny, lang), _fraze(m),
                             _h(int(PODIL * x.tydne * x.tydnu), lang))
        else:
            continue
        for i in o["omezeni"] if n and n > k else ():
            lim = LIMIT.match(_n(lines[i - off]))
            lines[i - off] = lim.group(1) + t["veta"] % ("%d %s" % (k, _tvar(k, t["klient"]))) if lim else lines[i - off]
        notes.append(note)
    return [R(x, r.src) for x, r in zip(lines, rs)], notes, moved
