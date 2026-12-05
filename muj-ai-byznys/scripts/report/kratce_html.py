"""kratce.py's slots -> kratce.html, the approved page (Kombi2) on the shared shell (ramec.py: pinned style and script, CSP,
picture door).

page(k, pics) -> the whole document; `pics` is ramec.Pics. Section order = kontrakt.json kratce.sections: titulka ·
moznosti (kratce_mapa, kratce_karty) · nabidky · reklamy · zakaznici · nastroje · start · dotazy · komunita. Every
section's module returns '' when the plan has nothing for it, and the menu lists only the sections that are there. The
renderer reads no plan and counts nothing; markup stays inside the tag allowlist (kontrakt.json tags + kratce.tags).
"""
import re

from . import kratce_dole, kratce_karty, kratce_mapa, kratce_nabidky, kratce_reklamy
from .html import typeset, unlink
from .kratce_ikony import skool
from .kratce_slova import pocet, slova
from .ramec import KONTRAKT, SCENES, bundle, document

SPEC = KONTRAKT["kratce"]
SPOJ = re.compile(r"(?<![\w-])[^\W\d_]+(?:-[^\W_]+)+(?![\w-])")
ROZSAH = re.compile(r"(\d)\saž\s(?=\d)")  # „3 až 6 měsíců“ is 1 amount
PENIZE = re.compile(r"(\d)\u00a0až\u00a0(?=\d[\d\u00a0]*\u00a0?(?:Kč|€|\$))")  # a money range may break after „až“
PLUS = re.compile(r"(?<!\S)\+ (?=\S)")  # „+ 190 Kč měsíčně“: the „+“ never ends a line on its own
OD = re.compile(r"(?<!\S)([Oo]d|[Dd]o) (?=\d[\d\u00a0]*\u00a0?(?:Kč|€|\$))")  # „od 7 499 Kč“ stays 1 amount


def titulek(jazyk):
    """The page's own <title> in its language."""
    return SPEC.get("title_" + str(jazyk), SPEC["title"])


def assets():
    """(style, script) of the short page, each matching its pinned hash (kontrakt.json kratce)."""
    return bundle(SPEC["css"], SPEC["style_sha256"], tuple(SPEC["fonts"].items()), SPEC["script"], SPEC["script_sha256"])


def sazba(body):
    """Line breaks of the whole page: html.typeset, a word with a hyphen („E-kniha“) stays on 1 line and a „+“ sticks
    to the amount after it, so does „od“ / „do“."""
    out, last = [], 0
    body = PENIZE.sub("\\1\u00a0až ", ROZSAH.sub("\\1\u00a0až\u00a0", typeset(body)))
    for m in re.finditer(r">([^<]+)<", body):
        text = SPOJ.sub(lambda w: '<span class="nw">%s</span>' % w[0] if len(w[0]) <= 20 else w[0], PLUS.sub("+\u00a0", OD.sub("\\1\u00a0", m[1])))
        out += [body[last:m.start(1)], text]
        last = m.end(1)
    return "".join(out) + body[last:]


def _menu(k, secs, t):
    n = len((k.get("zpusoby") or {}).get("radky") or [])
    links = ""
    for sid, label in t["nav"].items():
        if secs.get(sid):
            links += '<a href="#%s">%s</a>' % (sid, label % (n, pocet(n, t["moznosti"])) if "%" in label else label)
    return ('<header class="nav"><a class="brand" href="#titulka" aria-label="%s, %s">%s</a><nav class="nav-l" aria-label="%s">%s</nav>%s</header>'
            % (t["znacka"], t["domu"].lower(), t["znacka"], t["menu"], links, skool(t["cta"], "nb")))


def sekce(k, pics, t):
    """{section id: markup, '' when empty} in page order."""
    return {"titulka": kratce_mapa.html(k, t), "moznosti": kratce_karty.html(k, pics, t),
            "nabidky": kratce_nabidky.html(k, pics, t), "reklamy": kratce_reklamy.html(k, pics, t),
            "zakaznici": kratce_dole.mista(k, pics, t), "nastroje": kratce_dole.nastroje(k, pics, t),
            "start": kratce_dole.cesta(k, pics, t), "dotazy": kratce_dole.dotazy(k, pics, t),
            "komunita": kratce_dole.zaver(k, pics, t)}


def page(k, pics):
    """The whole kratce.html of 1 plan, in the plan's language (k["jazyk"]). SEC-1: the only links are ours, so a plan's
    own address is the text it would show."""
    k, _ = unlink(k, lambda url: False)
    t = slova(k.get("jazyk"))
    pics.zoom, pics.ai_label = t["zoom"], SCENES["gallery"][t["jazyk"]]["ai_label"]
    css, js = assets()
    secs = sekce(k, pics, t)
    body = sazba('%s\n<main id="obsah">\n%s\n</main>\n' % (_menu(k, secs, t), "\n".join(filter(None, secs.values()))))
    return document(titulek(t["jazyk"]), css, js, SPEC["style_sha256"], body, SPEC["script_sha256"], t["jazyk"])
