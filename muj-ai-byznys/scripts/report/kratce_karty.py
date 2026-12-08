"""The ways of the short page: the list, 1 real card per way (#moznost-N, the target of every map pin), the arrows under.

html(k, pics, t) -> section#moznosti, '' without ways. Everything is markup: without script the cards stand one under
another, open, and the slider box is left out. kratce-karty.part makes the row of cards a carousel, adds the pictures to
the list and lets the slider show its row from `ul.sums` (1 row per count, kratce_cisla.radek): no arithmetic, no
text of its own. A slot the plan lacks drops its block. `druh(r, t)` = the way's kind glyph + its surface word (obrazky_druh.label_of);
„Jak na tom vyděláš“ (`plati`) sits on the card's face, never in the fold. Every amount carries its door label (castky,
kratce_cisla.zpusob), in rychly_cena.karta order: „+ 2 990 € jednorázově za nastavení“ big, „+ 390 € měsíčně za údržbu“
small under it; the list too. A slider row is the same markup (cena), so it opens on the card's own price. Under the
price a note (kratce_pozn.pod_cenou) says whose the offers below are, never a 2nd amount.
"""
import re
from html import unescape

from .html import esc, inl
from .kratce_ikony import CHEV, DAL, ZPET, ikona, skool
from .kratce_pozn import pod_cenou
from .kratce_slova import pocet
from .verze import kontrola
import obrazky_druh  # scripts/ is on the path, as for kratce_vstup_reklam's obrazky_texty

kontrola()
import rychly_cena  # noqa: E402  the 1 card order of a price's parts

PROBLEM = ikona('<circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5M12 16.5v.01"/>')
OSLOVENI = ikona('<path d="M4 5h16v11H10l-5 4v-4H4z"/>')
SNADNE, VIC = ("zacni", "maly"), ("zacni", "velky")  # the 2 axes of the map, read from the way's field


def druh(r, t, cls="kd"):
    """The kind as 1 glyph + its word, or "" for a row without a kind."""
    k = r.get("kind")
    if not k:
        return ""
    p = obrazky_druh.platforma(r.get("nazev"), r.get("hotova_vec"), r.get("co_je"), r.get("plati"))  # same texts as the photo's
    return '<span class="%s">%s%s</span>' % (cls, ikona(obrazky_druh.glyph(k)), esc(obrazky_druh.label_of(k, p, t["jazyk"])))


def jak(r, t):
    """How the way earns, 1 line on the face: the plan's „Jak ti zaplatí“."""
    return '<p class="jak">💳 <b>%s</b> <span>%s</span></p>' % (t["jak"], inl(r["plati"])) if r.get("plati") else ""


def castky(r):
    """[(amount, door label | None)] of 1 way in card order (rychly_cena.karta): the setup fee first; [] unpaid."""
    return rychly_cena.karta([x for x in (r.get("nastaveni"), r.get("pay") or (r["plus"], None)) if x]) if r.get("plus") else []


def _seznam(rows, t, main=None):
    li = ""
    for i, r in enumerate(rows):
        kdo = (r.get("cena") or {}).get("kdo") or ""
        pay = ["<b>%s</b>%s" % (inl(a), " " + esc(label) if label else "") for a, label in castky(r)]
        if pay and kdo and r.get("cislo", True) and not r.get("podil") and not kdo.startswith("1 klient"):  # paid by views
            pay[0] = "%s %s" % (inl(kdo), pay[0])
        elif pay and (r.get("podil") or r.get("cislo", True) and not r.get("odhad")):  # never after „odhad“ or no number
            pay[0] += " " + (t["z_prodeje"] if r.get("podil") else t["od_klienta"])
        pay = ", ".join(pay)
        when = t["prvni"] % inl(r["kdy_text"]) if r.get("kdy_text") else ""
        small = ", ".join(x for x in (pay, when) if x)
        kg = '<span class="kg">%s</span>' % ikona(obrazky_druh.glyph(r["kind"])) if r.get("kind") else ""  # the phone tile's glyph
        li += ('<li><a class="it%s%s" href="#moznost-%d"><span class="n">%d</span>%s<span class="itx">%s%s%s</span></a></li>'
               % (" on" if not i else "", " me" if r["n"] == main else "", r["n"], r["n"], kg, inl(r["nazev"]), druh(r, t),
                  '<span class="its">%s</span>' % small if small else ""))
    return '<nav class="lst" aria-label="%s"><ol>%s</ol></nav>' % (t["seznam"], li)


def _cary(n):
    return '<span class="bars" aria-hidden="true">%s</span>' % "".join('<span class="%s"></span>' % ("on" if i < n else "off") for i in range(3))


def _fakta(r, t, hlavni, obory):
    out = []
    if r.get("plus"):
        goal = '<span class="sm">%s</span>' % inl(r["na_cil"]) if r.get("na_cil") else ""
        kdo = (r.get("cena") or {}).get("kdo")
        kdo = inl(kdo) if kdo else t["plati_podil"] if r.get("podil") else t["plati"]
        out.append('<div><dt>💰 %s</dt><dd>%s</dd></div>' % (kdo, cena(castky(r)) + goal + pod_cenou(r, hlavni, obory, t)))  # the goal counts the monthly payers
    if r.get("kdy_text"):
        out.append('<div><dt>⏱️ %s</dt><dd class="kdy">%s</dd></div>' % (t["kdy"], inl(r["kdy_text"])))
    if r.get("narocnost"):
        out.append('<div><dt>🧠 %s</dt><dd>%s%s</dd></div>' % (t["narocnost"], _cary(1 if r["skupina"] in SNADNE else 3), inl(r["narocnost"])))
    if r.get("potencial"):
        out.append('<div><dt>📈 %s</dt><dd>%s%s</dd></div>' % (t["potencial"], _cary(3 if r["skupina"] in VIC else 1), inl(r["potencial"])))
    return '<dl class="facts">%s</dl>' % "".join(out) if out else ""


def _duo(r, t):
    pitch = (r.get("osloveni") or "").strip().strip("„“”\"")
    out = ""
    if r.get("problem"):
        out += '<div class="d1"><h4>%s%s</h4><p class="prb">%s</p></div>' % (PROBLEM, t["problem"], inl(r["problem"]))
    if pitch:
        out += '<div class="d2"><h4>%s%s</h4><blockquote>„%s“</blockquote></div>' % (OSLOVENI, t["osloveni"], inl(pitch))
    return '<div class="duo%s">%s</div>' % ("" if r.get("problem") and pitch else " d0", out) if out else ""


def cena(parts, kolik=None):
    """The amounts as the card shows them: the 1st big with its label (`kolik`, a slider's count, before it), the rest
    small under it, each with its label."""
    (a, label), *rest = parts
    big = ('<span class="pu">%s</span> ' % esc(kolik) if kolik else "") + inl(a) + (' <span class="pu">%s</span>' % esc(label) if label else "")
    return '<span class="pay">%s</span>%s' % (big, "".join('<span class="sm st">%s%s</span>' % (inl(a), " " + esc(label) if label else "")
                                                            for a, label in rest))


def _jezdec(r, t):
    """The slider box: every row is in the hidden list in the card's markup, the script only shows the chosen one."""
    j = r.get("jezdec")
    if not j or not j.get("soucty"):
        return ""
    rows = [cena(x["castky"], x["kolik"]) for x in j["soucty"]]
    i = min(max(j["start"] - j["min"], 0), len(rows) - 1)
    sid = "kolik-%d" % r["n"]
    return ('<div class="calc" hidden><label for="%s">💰 %s</label><div class="cr"><input id="%s" type="range" min="%d" max="%d" '
            'value="%d"><span class="n cnt">%d×</span></div><p class="sum"><span class="cw">%s</span><span class="cs">%s</span></p>'
            '<p class="sm">%s</p><ul class="sums" hidden>%s</ul></div>'
            % (sid, esc(j.get("otazka") or t["jezdec"]), sid, j["min"], j["min"] + len(rows) - 1, j["min"] + i, j["min"] + i,
               t["soucet"], rows[i], t["jezdec_pozn"], "".join("<li>%s</li>" % x for x in rows)))


def _vic(r, t):
    """The folded part and its button: what the customer gets, who does what."""
    gain = "".join('<li><b>%s</b><span>%s</span></li>' % (inl(x["titul"]), inl(x["veta"])) for x in r.get("prinos") or [])
    who = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (inl(x["nazev"]), inl(x["text"])) for x in r.get("kdo") or [])
    inner = ('<div class="pb"><h4>%s</h4><ul class="prin">%s</ul></div>' % (t["prinos"], gain) if gain else "") + (
        '<dl class="kdo">%s</dl>' % who if who else "")
    if not inner:
        return ""
    return ('<div class="fold"><div><div class="dl%s">%s</div></div></div><button class="tgl" type="button" aria-expanded="false"><span class="t0">%s</span>'
            '<span class="t1">%s</span>%s</button>' % ("" if gain and who else " d0", inner, t["rozbal"], t["sbal"], CHEV))


def _karta(r, hlavni, pics, t, obory=None):
    main = r["n"] == hlavni
    pic = '<div class="pic">%s</div>' % pics.img({"letter": "m", **r["obr"]}) if r.get("obr") else ""
    field = t["pole"].get(r.get("skupina"))
    why = t["tvoje" if r.get("proc_druh") == "volba" else "nejlip"] % inl(r["proc"].rstrip(" .")) + "." if main and r.get("proc") else ""
    text = "".join((
        '<p class="fld">%s%s</p>' % (field[0] + " · " if field and r.get("kind") else field[0] if field else "", druh(r, t))
        if field or r.get("kind") else "",
        '<h3><span class="n no">%d</span><span class="nz">%s</span></h3>' % (r["n"], inl(r["nazev"])),
        '<p class="co">%s</p>' % inl(r["co_je"]) if r.get("co_je") else "", jak(r, t),
        '<p class="why">%s</p>' % why if why else "", _fakta(r, t, hlavni, obory)))
    unit = (r.get("cena") or {}).get("kdo")
    kz = " kz" if unit and unit != t["plati"] and r.get("plus") else ""  # the tooltip then shows the card's label
    return ('<article class="big%s%s%s" id="moznost-%d" tabindex="-1"><div class="top%s">%s<div class="tx">%s</div></div>%s%s%s<div class="ln"><p>%s</p>%s'
            '</div></article>' % (" me" if main else "", " pod" if r.get("podil") else "", kz, r["n"], "" if pic else " d0", pic, text,
                                  _duo(r, t), _jezdec(r, t), _vic(r, t), t["karta_cta"], skool(t["cta_karta"])))


def html(k, pics, t):
    z = k.get("zpusoby") or {}
    rows = sorted(z.get("radky") or [], key=lambda r: r["n"])
    if not rows:
        return ""
    n, main = len(rows), z.get("hlavni")
    head = t["h_moznosti"] % (n, pocet(n, t["moznosti"]))
    cards = "".join(_karta(r, main, pics, t, k.get("obory")) for r in rows)
    arrows = ('<div class="pnav" hidden><button class="pv-b" type="button">%s%s</button><p class="num"><span class="now">1</span> %s %d</p>'
              '<button class="nx-b" type="button">%s%s</button></div>' % (ZPET, t["zpet"], t["z"], n, t["dal"], DAL)) if n > 1 else ""
    return ('<section id="moznosti" aria-labelledby="moznosti-h"><div class="wrap"><h2 id="moznosti-h">%s 💸</h2><p class="lead">%s</p>'
            '<div class="md">%s<div class="pan"><div class="trk">%s</div>%s</div></div></div></section>'
            % (head, t["p_moznosti"], _seznam(rows, t, main), cards, arrows))


def cisty(x):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def otvira(doc, n, row):
    """True when slider row text `row` of way n says the 💰 price of its card on page `doc` (owner 2026-12-05): its whole
    text, or after a count („1 kus měsíčně:“) its amount and the card's unit."""
    a = doc.find('id="moznost-%d"' % n)
    m = re.search(r"<dt>💰.*?</dt><dd>(.*?)</dd>", doc[a:doc.find('<div class="calc"', a)], re.S)
    dd = re.sub(r'<span class="sm">.*?</span>', "", m[1] if a >= 0 and m else "", flags=re.S)  # minus the goal
    pu, k, card = re.findall(r'<span class="pu">(.*?)</span>', dd, re.S)[:1], re.fullmatch(r"1 [^:+]+: (.+)", row), cisty(dd)
    return bool(card) and (row == card or bool(k) and cisty(k[1] + " " + "".join(pu)) == card)
