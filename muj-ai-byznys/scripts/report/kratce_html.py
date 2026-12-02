"""kratce.py's slots -> kratce.html: the V8 Časopis v3 layout (owner pick, ruling 19) inside the shared shell (ramec.py:
top bar, side menu, community band, zoom pictures, pinned style and script, CSP).

page(k, pics) -> the whole document; `pics` is ramec.Pics. Sections in V8 order: titulka · priklady · kolik (+ bridge) ·
start · moznosti (+ mapa) · obory · jak · komunita. A slot that is None leaves its section out (kratce.py warned);
the renderer reads no plan and counts nothing. Markup stays inside kontrakt.json's tag allowlist.
"""
import re

from . import pole
from .html import esc, inl, typeset
from .kratce_ikony import ICONS
from .ramec import KONTRAKT, band, bundle, document, side, top
from .vydelek import NE_GARANCE

SPEC = KONTRAKT["kratce"]
MAG = "Čím budeš vydělávat s AI"
SLOVA = {"Náročnost": ("snadné", "náročné"), "Potenciál": ("menší výdělek", "větší výdělek")}  # V8 v3 :684-685


def assets():
    """(style, script) of the short page, each matching its pinned hash (kontrakt.json kratce.style_sha256)."""
    return bundle(SPEC["css"], SPEC["style_sha256"], tuple(SPEC["fonts"].items()))


def _plural(n, forms):
    return forms[0 if n == 1 else 1 if 2 <= n <= 4 else 2]


def _folio(label):
    return '<p class="folio"><b>%s</b><span>%s</span></p>' % (MAG, label)


def _meter(label, high):
    """A criterion of the Náročnost/Potenciál axis as 3 bars (1 or 3 lit) plus its word: the word carries the meaning."""
    bars = "".join('<span class="bar%s"></span>' % (" b-on" if i < (3 if high else 1) else "") for i in range(3))
    return '<span class="meter"><span class="bars" aria-hidden="true">%s</span>%s</span>' % (bars, SLOVA[label][high])


def _value(label, v):
    return _meter(label, v) if label in SLOVA else v  # pole.kriteria gives Cena / První peníze as markup already


def cover(k, pics, items):
    t = k["titulka"]
    res = ""
    if t:
        big = '<p class="big">%s <span>měsíčně</span></p>' % esc(t["big"]) if t["big"] else ""
        goal = '<p class="goal">%s</p>' % esc(t["goal"]) if t["goal"] else ""
        res = ('<div class="c-result"><p class="when">%s</p>%s%s<p class="g5">%s</p></div>'
               % (esc(t["when"]), big, goal, esc(k["penize"]["g5"])))
    photo = '<div class="c-photo">%s</div>' % pics.img(k["cover"]) if k["cover"] else ""
    lines = "".join('<li><a href="#%s"><span class="t">%s</span></a></li>' % (i, esc(lab)) for i, lab in items[1:])
    summ = '<p class="c-sum">%s</p>' % esc(k["souhrn"]) if k["souhrn"] else ""
    return ('<section class="sheet cover-s" id="titulka"><div class="cover"><div class="c-txt"><h1>%s</h1><p class="c-sub">'
            'Tvoje strategie na míru</p>%s</div>%s%s<ol class="c-lines">%s</ol></div></section>'
            % (MAG, summ, res, photo, lines))


def galerie(k, pics):
    if not k["galerie"]:
        return ""
    figs = "".join('<div class="g g%d">%s<p class="cap">%s</p></div>' % (i, pics.img(p), inl(p["caption"]))
                   for i, p in enumerate(k["galerie"]))
    return ('<section class="sheet" id="priklady" aria-labelledby="priklady-h">%s<h2 id="priklady-h">Příklady reklam</h2>'
            '<p class="stand">Tyhle obrázky udělala AI pro tvůj start. Takové věci budeš dělat pro klienty. Klepni na '
            'obrázek a uvidíš ho celý.</p><div class="gal">%s</div></section>' % (_folio("Příklady reklam"), figs))


def kolik(k):
    m = k["penize"]
    if not m:
        return ""
    li = "".join('<li%s><b>%d. měsíc</b><span>%s</span></li>'
                 % (' class="hit"' if r["hit"] else ' class="dn"' if r["dn"] else "", r["n"], esc(r["text"]))
                 for r in m["mesice"])
    most = band(None, esc(k["most"]["text"]), k["most"]["cta"], adresy=True) if k["most"] else ""
    return ('<section class="sheet keep" id="kolik" aria-labelledby="kolik-h">%s<h2 id="kolik-h">Kolik a kdy</h2>'
            '<p class="stand">%s</p><div class="money">%s<div class="m-list"><ol class="months">%s</ol><p class="m-ne">%s'
            '</p></div></div>%s</section>' % (_folio("Kolik a kdy"), esc(m["kapsa"]), m["graf"].html, li, NE_GARANCE, most))


PRICE = re.compile(r"(\D*?\d[\d  ,.]*[  ]?\S+)(.*)")


def _price(p):
    """„11 000 Kč + 4 900 Kč měsíčně“ -> the first amount large, the rest small beside it (V8 v3 :679)."""
    m = PRICE.fullmatch(p)
    big, rest = (m[1], m[2].strip()) if m else (p, "")
    return '<p class="price"><span class="big">%s</span>%s</p>' % (inl(big), '<span class="per">%s</span>' % inl(rest) if rest else "")


def start(k):
    s = k["start"]
    o = s["offer"] or {}
    if not s["n"]:
        head = "Takhle nejlíp začneš."
    elif s["hned"]:
        head = "Nejlíp začneš možností %d. Je to „%s“." % (s["n"], inl(s["nazev"]))
    else:
        head = "Tvoje volba je možnost %d: „%s“." % (s["n"], inl(s["nazev"]))
    why = ('<p class="stand">Na mapě níž je ve skupině „%s“, protože %s</p>' % (s["pole"], inl(s["proc"].rstrip(".") + "."))
           if s["proc"] and s["pole"] else "")
    offer = ""
    if o:
        offer = ('<p class="f-label">Tvoje nabídka se jmenuje</p><p class="pull">„%s“</p>%s%s'
                 % (inl(o["name"]), _price(o["price"]) if o.get("price") else "",
                    '<p class="f-pay">%s</p>' % inl(o["slib"]) if o.get("slib") else ""))
    if s["plati"]:
        offer += '<p class="f-pay"><b>Jak ti budou platit:</b> %s</p>' % inl(s["plati"])
    crit = "".join('<li><span class="ck">%s</span><span class="cv">%s</span></li>' % (h, _value(h, v)) for h, v in s["crit"])
    makes = "".join('<li>%s<span class="mk"><b>%s</b><span>%s</span></span></li>' % (ICONS[h], h, inl(v)) for h, v in s["makes"])
    stats = []
    if s["cas"]:
        stats.append('<li>%s<span class="sk">Čas na byznys</span><b>%s</b></li>' % (ICONS["cas"], esc(s["cas"])))
    if s["vydaje"]:
        stats.append('<li>%s<span class="sk">Výdaje každý měsíc</span><b>%s</b>%s</li>' % (
            ICONS["vydaje"], esc(s["vydaje"]), '<span class="ss">včetně Claude Pro</span>' if s["claude"] else ""))
    ai = '<p class="f-ai">%s</p>' % esc(s["usetri"]) if s["usetri"] else ""
    make = ('<div class="f-make"><p class="f-h">Co ti AI vyrobí</p><ul class="makes">%s</ul>%s%s</div>'
            % (makes, '<ul class="stats">%s</ul>' % "".join(stats) if stats else "", ai)) if makes or stats or ai else ""
    return ('<section class="sheet" id="start" aria-labelledby="start-h">%s<h2 class="lede" id="start-h">%s</h2>%s'
            '<div class="f-grid"><div class="f-offer">%s%s</div>%s</div></section>'
            % (_folio("Tvůj start"), head, why, offer, '<ul class="crit">%s</ul>' % crit if crit else "", make))


def tabulka(z, kdy):
    """The ways as V8 v3's catalogue (:704-737): name and what AI makes, then the criteria a way has (pole.kriteria)."""
    rows = [(r, dict(pole.kriteria(r, kdy if r["n"] == z.get("hlavni") else None))) for r in pole.poradi(z)]
    cols = [h for h in ("Cena", "První peníze", "Náročnost", "Potenciál") if any(h in c for _, c in rows)]
    body = ""
    for r, c in rows:
        on = r["n"] == z.get("hlavni")
        what = r.get("ai") or r.get("hotova_vec")
        tds = "".join('<td>%s</td>' % ('<span class="ck">%s</span><span class="cv">%s</span>' % (h, _value(h, c[h]))
                                        if h in c else "") for h in cols)
        body += ('<tr%s><th scope="row" class="w"><span class="d">%d</span><span class="w-t"><span class="nm">%s</span>%s%s'
                 '</span></th>%s</tr>' % (' class="me"' if on else "", r["n"], inl(r.get("nazev") or ""),
                                         '<span class="dl">%s</span>' % inl(what) if what else "",
                                         '<span class="mine">%s</span>' % pole.VOLBA if on else "", tds))
    head = "".join('<th scope="col">%s</th>' % h for h in ["Možnost"] + cols)
    return ('<table class="cat"><caption class="sr">Tvoje možnosti výdělku</caption><thead><tr>%s</tr></thead><tbody>%s'
            '</tbody></table>' % (head, body))


def moznosti(k):
    z = k["zpusoby"]
    if not z:
        return ""
    n = sum(len(v or []) for v in z["pole"].values())
    word = _plural(n, ("možnost", "možnosti", "možností"))
    chart = pole.graf(z).removeprefix(pole.uvod(z))
    return ('<section class="sheet" id="moznosti" aria-labelledby="moznosti-h">%s<h2 id="moznosti-h">%d %s, jak s AI '
            'vydělávat</h2><p class="stand">Jsou seřazené od toho, s čím začneš hned, po větší výdělek později. U každé '
            'vidíš, co o ní plán ví: cenu, kdy přijdou první peníze, jak je to těžké a kolik se dá vydělat.</p>%s'
            '<section class="map-s" id="mapa" aria-labelledby="mapa-h"><h2 class="map-h" id="mapa-h">Mapa tvých %d %s</h2>'
            '<p class="stand">Čím víc vpravo, tím víc vyděláš. Čím víc nahoře, tím víc se musíš naučit.</p>%s</section>'
            '</section>' % (_folio("Možnosti"), n, word, tabulka(z, (k["penize"] or {}).get("prvni")), n,
                            _plural(n, ("možnosti", "možností", "možností")), chart))


def obory(k, pics):
    if not k["obory"]:
        return ""
    n = len(k["obory"])
    cards = "".join('<div class="other">%s<div class="o-t"><p class="who">%s</p><p class="nm">„%s“</p>%s</div></div>'
                    % (pics.img(o["pic"]) if o["pic"] else "", inl(o["obor"]), inl(o["name"]),
                       '<p class="pr">%s</p>' % inl(o["price"]) if o.get("price") else "") for o in k["obory"])
    return ('<section class="sheet keep" id="obory" aria-labelledby="obory-h">%s<h2 class="obory-h" id="obory-h">V plánu '
            'máš i %d %s</h2><div class="others">%s</div></section>'
            % (_folio("Další obory"), n, _plural(n, ("další obor", "další obory", "dalších oborů")), cards))


def jak(k):
    t = k["titulka"]
    tail = {2: k["ukazka"]}
    if t and t["big"]:
        tail[4] = "Pak můžeš mít %s měsíčně." % t["big"]  # no month here (ruling 7): the cover says when
    li = "".join('<li%s><span class="k">%d</span><p>%s</p>%s</li>'
                 % (' class="last"' if i == len(k["kroky"]) - 1 else "", i + 1, esc(s),
                    '<p class="road-d">%s</p>' % inl(tail[i]) if tail.get(i) else "") for i, s in enumerate(k["kroky"]))
    return ('<section class="sheet" id="jak" aria-labelledby="jak-h"><h2 id="jak-h">Jak začneš</h2><p class="stand">%d '
            'kroků od dneška k prvním penězům.</p><ol class="road">%s</ol></section>' % (len(k["kroky"]), li))


def komunita(k):
    c = k["komunita"]
    return band("komunita", re.sub(r"</?b>", "", inl(c["title_md"])), c["cta"], adresy=True) if c else ""


def items(k):
    """[(section id, menu label)] of the sections this plan fills, in page order."""
    out = [("titulka", "Začátek"), ("priklady", "Příklady reklam") if k["galerie"] else None,
           ("kolik", "Kolik a kdy") if k["penize"] else None, ("start", "Tvůj start"),
           ("moznosti", "Možnosti a mapa") if k["zpusoby"] else None, ("obory", "Další obory") if k["obory"] else None,
           ("jak", "Jak začneš"), ("komunita", "Komunita AI Tvůrci") if k["komunita"] else None]
    return [x for x in out if x]


def body(k, pics):
    it = items(k)
    main = "\n".join(x for x in (cover(k, pics, it), galerie(k, pics), kolik(k), start(k), moznosti(k), obory(k, pics),
                                 jak(k), komunita(k)) if x)
    return typeset('%s\n<div class="wrap k-wrap">\n%s\n<main id="obsah">\n%s\n</main>\n</div>\n'
                   % (top("titulka", MAG), side(it), main))


def page(k, pics):
    """The whole kratce.html of 1 plan."""
    css, js = assets()
    return document(SPEC["title"], css, js, SPEC["style_sha256"], body(k, pics))
