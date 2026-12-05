"""The first screen of the short page: title, the map of the ways in 4 fields, the community button.

html(k, t) -> section#titulka. The whole map fits the first screen for every split of the ways: `rozlozeni` counts the
pin rows into classes d-N (laptop) and f-N (phone), kratce-mapa.css turns them into a pin height, and kratce-mapa.part
then shows as much of each name as fits. `kusy` cuts the names for it: pieces rejoin to the plan's name exactly, so
nothing is written twice and the number trace reads the real name. Pictures come later (kratce-mapa.part copies the
card's picture), so the page holds each file once. Without a map the section keeps its title and button.
"""
import re

from .html import esc, inl
from .kratce_ikony import skool
from .kratce_karty import castky
from .kratce_slova import pocet

POLE = ("odlozit", "velky", "maly", "zacni")  # grid order: harder fields on top, the better-paid ones on the right
KRATCE, STREDNE = 18, 36  # chars of the always-shown piece and of the piece shown when 2-3 lines fit
MALA = set("a i k o s u v z na do od po za ze ke ve se si pro při pod nad bez mezi nebo aby jako podle že zo so vo ku "
           "pre cez pri medzi alebo ako podľa sa".split())
PRIDAVNE = re.compile(r"(?:ící|ých|ích|ého|ému|ými|ové|ová|ový|ovou|cká|cké|cký|ckou|ské|ská|ský|skou|ního|nímu|ných|ným)$")


def _visi(slovo):
    """A word that must not end a piece: it belongs to the next one (a preposition, an adjective, a number)."""
    s = slovo.strip(",;:()").lower()
    return s in MALA or PRIDAVNE.search(s) or re.fullmatch(r"\d+\.?", s)


def _rez(w, limit):
    """How many leading words make a phrase of at most `limit` chars, ending before a preposition or after a comma when it can."""
    ok = []
    for i in range(1, len(w) + 1):
        if i > 1 and len(" ".join(w[:i])) > limit:
            break
        if i == len(w) or not _visi(w[i - 1]):
            ok.append((i == len(w) or w[i].lower() in MALA or w[i - 1][-1] in ",;:)", i))
    strong = [i for good, i in ok if good and len(" ".join(w[:i])) >= 8]
    return strong[-1] if strong else ok[-1][1] if ok else 1


def _casti(w):
    a = _rez(w, KRATCE)
    b = max(a, _rez(w, STREDNE))
    p = [" ".join(w[:a]), " ".join(w[a:b]), " ".join(w[b:])]
    for i in (0, 1):  # a comma at a cut belongs to the hidden part
        rest = i + 1 if p[i + 1] else 2
        if p[i] and p[i][-1] in ",;:" and p[rest]:
            p[rest], p[i] = p[i][-1] + " " + p[rest], p[i][:-1]
    return p


def kusy(nazvy):
    """Per name [(piece, level)]: level 1 always shows, 2 and 3 when there is room. 2 names with the same short form get
    their first difference, so no 2 pins read the same."""
    words = [re.sub(r"\s+", " ", x).strip().split(" ") for x in nazvy]
    parts, out = [_casti(w) for w in words], []
    for i, w in enumerate(words):
        twins = [v for j, v in enumerate(words) if v != w and parts[j][0].lower() == parts[i][0].lower()]
        if not twins:
            out.append([(x, k) for k, x in enumerate(parts[i], 1) if x])
            continue
        same = lambda v: next((x for x, (a, b) in enumerate(zip(w, v))  # noqa: E731
                               if a.strip(",;:").lower() != b.strip(",;:").lower()), min(len(w), len(v)))
        d = max(map(same, twins))
        if d >= len(w):  # the shorter of 2 names where 1 starts the other
            out.append([(" ".join(w), 1)])
            continue
        while d > 1 and _visi(w[d - 1]):
            d -= 1
        e = d + 1
        while e < len(w) and _visi(w[e - 1]):
            e += 1
        out.append([(x, k) for x, k in ((w[0], 1), (" ".join(w[1:d]), 2), (" ".join(w[d:e]), 1), (" ".join(w[e:]), 3)) if x])
    return out


def rozlozeni(pole):
    """{field: [n]} -> the classes of .map: an empty side column narrows, d-N / f-N = pin rows on a laptop / a phone."""
    o, v, m, z = (len(pole.get(key) or []) for key in POLE)
    side = "c-l" if o + m and not v + z else "c-r" if v + z and not o + m else "c-e"
    rows = lambda n: -(-n // (2 if side == "c-e" else 3))  # noqa: E731
    wide, phone = max(rows(o), rows(v)) + max(rows(m), rows(z)), max(o, v) + max(m, z)
    return "map %s d-%d f-%d" % (side, min(max(wide, 2), 6), min(max(phone, 2), 12))


def _zkratka(pieces, i):
    """The „…“ mark before hidden piece i: .u1 shows it on a .n1 pin, .u2 on a .n2 pin; 1 per hidden run, "" for none."""
    level, before = pieces[i][1], pieces[i - 1][1] if i else 1
    cls = ["u1"] * (level > 1 and before == 1) + ["u2"] * (level == 3 and before < 3)
    return '<span class="u %s" aria-hidden="true"></span>' % " ".join(cls) if cls else ""


def _pin(r, pieces, main, t):
    name = ""
    for i, (x, level) in enumerate(pieces):
        x = ("" if not i or x[0] in ",;:" else " ") + esc(x)
        name += x if level == 1 else _zkratka(pieces, i) + '<span class="z%d">%s</span>' % (level, x)
    plus = ""
    for i, (a, label) in enumerate(castky(r)):  # the upkeep and a setup fee, each with its door label
        a = re.sub(r"^(\+ \D*?)( z .+)$", r'\1<span class="pz">\2</span>', esc(a.replace("asi ", "")))  # the card says „asi“
        plus += '<span class="pl%s">%s%s</span>' % (" ps" if i else "", a, '<span class="pd"> %s</span>' % esc(label) if label else "")
    return ('<li class="pt%s"><a class="pin n1 nt xs" href="#moznost-%d"><span class="n pn">%d</span><span class="px">'
            '<span class="pt-n">%s</span>%s</span></a></li>'
            % (" me" if main else "", r["n"], r["n"], name, plus))  # the main way: the gold star and frame come from .me


def mapa(k, t):
    """The map and its tooltip, '' when the plan has no 4 fields."""
    m, by = k.get("mapa"), {r["n"]: r for r in (k.get("zpusoby") or {}).get("radky") or []}
    pole = {key: [n for n in (m or {}).get("pole", {}).get(key) or [] if n in by] for key in POLE}
    order = [n for key in POLE for n in pole[key]]
    if not order:
        return ""
    pieces = dict(zip(order, kusy([by[n]["nazev"] for n in order])))
    fields = ""
    for key in POLE:
        name, means = t["pole"][key]
        pins = "".join(_pin(by[n], pieces[n], n == m.get("hlavni"), t) for n in pole[key])
        fields += '<div class="qd q-%s"><h2 class="qh">%s</h2><p>%s</p>%s</div>' % (
            key, name, means, '<ol class="pins">%s</ol>' % pins if pins else "")
    return ('<div class="%s"><p class="ay"><span><span class="emo">🤓</span> %s</span></p><div class="pl4">%s</div><p class="ax">'
            '<span>%s <span class="emo">💰</span></span></p></div>%s' % (rozlozeni(pole), t["osa_y"], fields, t["osa_x"], _okenko(order[0], t)))


def _okenko(first, t):
    """The empty tooltip: the page's fixed words in both languages, kratce-mapa.part fills the rest from the way's card."""
    return ('<div class="tip" id="okenko" hidden><div class="tip-p"></div><div><p class="tt"></p><p class="tc"></p><p class="tp"><b>%s</b> <span></span></p>'
            '<p class="tf"><span class="ta"></span><span class="te">%s</span><span class="te pod">%s</span><span class="ts"></span><span class="tk">%s</span></p>'
            '<a class="tgo" href="#moznost-%d">%s</a></div></div>'
            % (t["resi"], t["plati_tip"], t["plati_tip_podil"], t["prvni"] % "<span></span>", first, t["cela"].replace("%d", '<span class="n">%d</span>' % first)))


def html(k, t):
    chart = mapa(k, t)
    n = len((k.get("zpusoby") or {}).get("radky") or [])
    lead = t["uvod"] % (n, pocet(n, t["moznosti"])) if n else inl(k.get("souhrn") or "")
    lead = " ".join(x for x in (lead, t["uvod_mapa"] if chart else "") if x)
    return ('<section class="hero" id="titulka"><div class="wrap"><h1>%s</h1>%s%s%s<div class="ln"><p>%s</p>%s</div></div></section>'
            % (t["nadpis"], '<p class="lead">%s</p>' % lead if lead else "", '<p class="hint">%s</p>' % t["navod"] if chart else "",
               chart, t["hero_cta"], skool(t["cta"])))
