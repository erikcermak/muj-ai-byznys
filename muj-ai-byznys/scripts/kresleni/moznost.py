"""A free mock-up of each way's deliverable, 1 square SVG per way: `kresby(zpusoby, jazyk, slozka) -> [svg text]`.

zpusoby = [{n, nazev, ukazka, vzor?, texty?}] of the plan; ukazka = its „Ukázka hotové věci“ row, vzor/texty = its
passed record (obrazky_moznosti_texty.kresba). The kind comes from obrazky_druh.druh(nazev, ukazka), the drawing from
kresleni.vec.nakresli. `slozka` = the work or pictures folder: its web brand (znacka.nacti) colours every picture (a dark
brand keeps its dark scene), znacka.inzerent names it and gives the logo sign; without colours each way gets its own hue,
never a report colour, and 2 ways of 1 plan sit at least ODSTUP degrees apart as the eye sees hue (`_oko`) when
the circle allows it.
`rozbor(zp)` = (kind, the row without its format word, its own title or None) of 1 way.
`produkty(nabidky, jazyk, slozka)` draws each offer's product the same way (obrazky_produkt.py).
"""
import colorsys, re

import znacka
from obrazky_druh import druh, prefix
from obrazky_motivy import OBORY, _bez

from kresleni import barvy
from kresleni.platno import ICONS
from kresleni.vec import nakresli, titul

# topic stems -> Lucide icon; what obrazky_motivy.OBORY does not know as a thing
ZNAKY = (("drak|kouzl|carod|pohad|rozprav", "sparkles"), ("dest|dazd|prsi", "droplets"), ("les|zvir|zvier", "paw-print"),
         ("podzim|jesen|list[iy]|prirod", "leaf"), ("poklad|bytu|byt\\b|pronaj|prenaj|najem", "key"), ("advent|vanoc|darek|darc|oslav", "gift"),
         ("babic|prarod|rodin|star[ei] rod", "heart"), ("vynos|vydel|zisk|cen[auy]\\b", "trending-up"), ("recenz|poves", "star"),
         ("rekonstr|stavb", "hammer"), ("dabing|hlas|jazyk|preklad", "mic"), ("anglic|zahranic|svet", "globe"), ("reklam", "target"),
         ("audit|rozbor|analyz", "chart-line"), ("firem|firmy|agentur", "briefcase"), ("e-?shop|zboz|tovar|produkt", "shopping-bag"),
         ("her\\b|hry|hier|hram|hrani|kviz", "star"), ("e-?mail", "mail"), ("ceni[kc]|poptav|dopyt", "receipt"), ("tvur|tvor", "palette"))
DOPLNEK = ("star", "heart", "sun", "palette", "users", "calendar-check", "camera", "gift", "leaf", "message-circle")
PRACE = ("users", "calendar-check", "trending-up", "file-text", "clock", "message-circle", "target", "star", "search", "briefcase")
DETI = re.compile(r"det[ií]|rodi|skol|pohad|rozprav|her\b|hier\b|oslav|babic")
ODSTUP = 26


def rozbor(zp, jazyk="cs"):
    """(kind, the thing without its format word, its own title or None) of 1 way."""
    raw, nazev = zp.get("ukazka") or "", zp.get("nazev") or ""
    kind, vec = druh(nazev, raw), prefix(raw)[1]
    m = re.search(r"„([^“]+)“", vec)
    return kind, vec, titul(m.group(1) if m else "", jazyk)


def _ikony(text, druh, used):
    """4 different signs, the topic's own first; 2 pictures of 1 kind never lead with the same one. used = [(druh, sign)]."""
    t = _bez(text)
    found = [i for rx, i in ZNAKY if re.search(r"(?<![a-z])(?:%s)" % rx, t)]
    found += [r[1] for r in OBORY if re.search(r"(?<![a-z])(?:%s)" % r[0], t)]
    found = [i for i in dict.fromkeys(found) if i in ICONS]
    spare = DOPLNEK if DETI.search(t) else PRACE
    spare = spare[len(used) % len(spare):] + spare[:len(used) % len(spare)]
    vedli = [x for _, x in used]
    found.sort(key=lambda i: i in vedli)
    out = list(dict.fromkeys(found + [i for i in spare if i not in vedli] + list(spare)))
    out.sort(key=lambda i: (druh, i) in used)
    used.append((druh, out[0]))
    return out[:4]


def _oko(h):
    """Hue as the eye spaces it: 60–160° all read as green, so they count half."""
    return h if h < 60 else 60 + (h - 60) / 2 if h < 160 else h - 50


def _odstup(h, hues):
    return min((min(abs(_oko(h) - _oko(x)), 310 - abs(_oko(h) - _oko(x))) for x in hues), default=310)


def _barvy(nazev, hues):
    """The drawing palette of 1 way without a brand: its name's hue, re-seeded while it sits too close to an earlier way."""
    best = None
    for k in range(48):
        p = barvy.paleta({"offer": {"name": nazev if not k else "%s %d" % (nazev, k)}})
        h = colorsys.rgb_to_hls(*(int(p["fill"][i:i + 2], 16) / 255 for i in (1, 3, 5)))[0] * 360  # the hue as drawn
        if best is None or _odstup(h, hues) > best[0]:
            best = (_odstup(h, hues), h, p)
        if best[0] >= ODSTUP:
            break
    hues.append(best[1])
    return best[2]


def _znacka(slozka, jazyk="cs"):
    """(drawing palette or None, name or None, logo sign data URI or None) of the folder's answer to question 0."""
    if not slozka:
        return None, None, None
    br, kdo = znacka.nacti(slozka), znacka.inzerent(slozka, jazyk)
    pal = barvy.paleta({"brand": {"source": br["source"], "colors": br["colors"]}}, tma_ok=True) if br else None
    return pal, kdo["name"] if kdo["initial"] else None, (kdo["logo"] or {}).get("src")  # „Tvoje firma“ is never drawn


def _sada(veci, jazyk, slozka):
    """[svg] of [(kind, title, icon text, colour seed, alt, record)]: 1 brand, else hues spaced apart; signs never repeat.
    record = {vzor?, texty?} of the way, {} without one."""
    out, used, kolik, hues = [], [], {}, []
    zn, name, logo = _znacka(slozka, jazyk)
    for kind, title, text, seed, alt, rec in veci:
        n = kolik[kind] = kolik.get(kind, -1) + 1
        out.append(nakresli(dict({"kind": kind, "title": title, "name": name, "barvy": zn or _barvy(seed, hues),
                                  "ikona": _ikony(text, kind, used)[0], "n": n, "jazyk": jazyk, "logo": logo, "alt": alt}, **rec)))
    return out


def kresby(zpusoby, jazyk="cs", slozka=None):
    """The SVG text of every way, in order; a title that does not fit is left out, never cut."""
    veci = []
    for zp in zpusoby:
        kind, _, title = rozbor(zp, jazyk)
        nazev = zp.get("nazev") or ""
        rec = {k: zp[k] for k in ("vzor", "texty") if zp.get(k) is not None}
        veci.append((kind, title, "%s %s" % (zp.get("ukazka") or "", nazev), nazev, nazev or None, rec))
    return _sada(veci, jazyk, slozka)


def produkty(nabidky, jazyk="cs", slozka=None):
    """The SVG of each offer's product, in order. nabidky = [{name, kind}]: kind = the SOLD thing's
    (obrazky_zplanu_format.offer_kind), the name is the title when it passes titul(); never a price."""
    return _sada([(o["kind"], titul(o.get("name"), jazyk), o.get("name") or "", o.get("name") or "", o.get("name") or None,
                  {}) for o in nabidky], jazyk, slozka)
