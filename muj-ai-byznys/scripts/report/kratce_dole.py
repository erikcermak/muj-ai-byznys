"""Lower sections of the short page, each (k, pics, t) -> section markup or "" when its slot is empty:
mista (#zakaznici), nastroje (#nastroje), cesta (#start, the road), dotazy (#dotazy), zaver (#komunita).

The road's finished state is plain markup + css; kratce-okna.part animates it while it is on screen.
"""
from . import ramec
from .html import esc, inl
from .kratce_fakta import fakta
from .kratce_ikony import CHEV, PLATFORMY, skool, volat
from .kratce_nabidky import hlava
from .kratce_reklamy import logo
from .kratce_slova_dole import slova

KONEC = "</div></section>"


def _hvezdy(w):
    return '<div class="sk2"><span class="si" aria-hidden="true"></span>%s</div>' % ramec.rate(w["hvezdy"])


def _veta(s):
    """A row from the plan as a sentence: capital first letter, full stop."""
    s = (s or "").strip()
    return s[:1].upper() + s[1:] + ("" if not s or s[-1] in ".!?" else ".")


def _misto(m, w):
    proc = "<p>%s</p>" % inl(_veta(m["proc"])) if m.get("proc") else ""
    co = "<p><b>%s</b> %s</p>" % (esc(w["co"]), inl(m["co"].rstrip(".") + ".")) if m.get("co") else ""
    return ('<li><span class="mik" aria-hidden="true">%s</span><div><p class="mna">%s</p>%s%s</div></li>'
            % (PLATFORMY.get("web" if m.get("typ") == "portal" else m.get("typ"), PLATFORMY["web"]), inl(m["nazev"]), proc, co))


def mista(k, pics, t):
    obory = k.get("mista")
    if not obory:
        return ""
    w = slova(k)
    karty = "".join('<article class="mis"><h3><span class="pis">%s</span><span>%s</span></h3><ul>%s</ul></article>'
                    % (esc(o["letter"]), inl(o["obor"]), "".join(_misto(m, w) for m in o["mista"])) for o in obory)
    most = k.get("most")
    cta = ('<div class="cta"><div>%s<p>%s</p></div><div class="bt">%s<span class="mlc">%s</span></div></div>'
           % (_hvezdy(w), inl(most["text"]), skool(t["cta_zakaznici"]), esc(w["skool"])) if most else "")
    return '%s<div class="miw">%s</div>%s%s' % (
        hlava("zakaznici", w["mis_h"], w["mis_p" if len(obory) > 1 else "mis_p1"]), karty, cta, KONEC)


def nastroje(k, pics, t):
    if not k.get("nastroje"):
        return ""
    w = slova(k)
    li = "".join('<li><span class="apl" aria-hidden="true">%s</span><h3>%d. %s</h3>%s%s</li>' % (
        logo(x.get("logo")) or '<span class="pis">%s</span>' % esc(x["nazev"][:1]), i, inl(x["nazev"]),
        "<p>%s</p>" % inl(x["k_cemu"]) if x.get("k_cemu") else "",
        '<p class="akd">%s</p>' % inl(x["kdy_cena"]) if x.get("kdy_cena") else "") for i, x in enumerate(k["nastroje"], 1))
    return '%s<ul class="aps">%s</ul>%s' % (hlava("nastroje", w["nas_h"], w["nas_p"]), li, KONEC)


def _cara(n):
    """The road as path data through the middle of n equal columns (1136 wide), up and down in turn."""
    b = [(1136 * (i + .5) / n, 112 if i % 2 else 32) for i in range(n)]
    d = "M%g %d" % (round(b[0][0]), b[0][1])
    for (x0, y0), (x1, y1) in zip(b, b[1:]):
        m = (x0 + x1) / 2
        d += " C%d %d %d %d %d %d" % (m, y0, m, y1, x1, y1)
    return d


def cesta(k, pics, t):
    kroky = (k.get("cesta") or {}).get("kroky")
    if not kroky:
        return ""
    w, n = slova(k), len(kroky)
    li = ""
    for i, x in enumerate(kroky, 1):
        popis = "<p>%s</p>" % inl(x["popis"]) if x.get("popis") else ""
        telo = "<div><h3>%s</h3>%s</div>" % (inl(x["text"]), popis)
        if i < n:
            li += ('<li><span class="sg" aria-hidden="true"></span><span class="uz">%d</span><span class="bub" aria-hidden="true">%s</span>%s</li>'
                   % (i, esc(w["tady"]), telo))
        else:
            li += ('<li class="cil"><span class="uz" aria-hidden="true">💵</span><span class="coins" aria-hidden="true">%s</span>%s</li>'
                   % ("<span></span>" * 5, telo))
    d = _cara(n)
    svg_ = ('<svg class="way" viewBox="0 0 1136 144" fill="none" preserveAspectRatio="none" aria-hidden="true"><path class="r1" d="%s"/>'
            '<path class="r3" d="%s"/><path class="dot" d="M-9 0a9 9 0 1 0 18 0a9 9 0 1 0-18 0"/></svg>' % (d, d))
    tvar = w["kroku"][0 if n == 1 else 1 if n < 5 else 2]
    return '%s<div class="road kr-%d">%s<ol class="cesta">%s</ol></div>%s' % (
        hlava("start", w["ces_h"], w["ces_p"].format(n=n, kroku=tvar)), n, svg_, li, KONEC)


def dotazy(k, pics, t):
    if not k.get("dotazy"):
        return ""
    w = slova(k)
    q = "".join("<details><summary><span>%s</span>%s</summary><p>%s</p></details>" % (inl(x["otazka"]), CHEV, inl(x["odpoved"]))
                for x in k["dotazy"])
    return '%s<div class="faq">%s</div>%s' % (hlava("dotazy", w["dot_h"], w["dot_p"]), q, KONEC)


def zaver(k, pics, t):
    z = k.get("zaver")
    if not z:
        return ""
    w = slova(k)
    dnu = fakta("sk" if k.get("jazyk") == "sk" else "cs")["garance_dni"]
    zar = '<p class="kgar"><b>🛡️ %s</b> %s</p>' % (inl(z["garance"]), esc(w["zar"].format(dnu=dnu))) if z.get("garance") else ""
    return ('<section id="komunita" aria-labelledby="komunita-h"><div class="wrap"><div class="kend">%s<h2 id="komunita-h">%s</h2>'
            '<div class="kbt">%s%s</div><p class="mlc">%s</p>%s</div>%s'
            % (_hvezdy(w), inl(z["nadpis"]), skool(t["cta"]),
               volat(t["konzultace"]), esc(w["skool"]), zar, KONEC))
