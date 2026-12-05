"""Rychlý (plan 2026-12-02 G5): the 3 ad briefs of 1 offer complete without the model. `dopln(b, text, letter)` writes
every ✍ field obrazky_zplanu left, from the plan's own words (offer sentence, problem, guarantee, parts); the first
candidate the image rules pass wins, the last one is a fixed sentence with no fact in it. A field the model wrote stays,
except a style with a report colour. The style fits the obor (obrazky_logo.styl), its colour „Barva produktu“.
"""
import copy
import re

import znacka

from obrazky_brief import validate
from kresleni.barvy import ok_style
from obrazky_logo import styl
from obrazky_motivy import CASTI, motivy
from obrazky_nabidka import GUARANTEE
from obrazky_pokryti import jen_reklamy
from obrazky_texty import CS_BRANDS, EMOJI, check, names, norm, tokens
from obrazky_zplanu import MARK, _offer_heads, _price_heads, marked, plan_language, plan_letters
from obrazky_zplanu_format import hint, offer_kind

SITE = re.compile(r"\b(na|pro|pre|z|ze|zo)\s+(?:(?:Facebook|Instagram|TikTok|LinkedIn|YouTube)\w*(?:\s*(?:,|a|i|nebo|alebo)\s+(?=[FITLY]))?)+",
                  re.I)
SITE_SLOVA = {"cs": ("na sociální sítě", "pro sociální sítě", "ze sociálních sítí"),
              "sk": ("na sociálne siete", "pre sociálne siete", "zo sociálnych sietí")}
VETA = re.compile(r"(?<=[.!?])\s+")
OCHRANA = re.compile(r"(?:^|[,.]?\s(?:a )?)((?:[Kk]dyž|[Kk]eď|[Pp]okud) [^.“]*?(?:zdarma|zadarmo|zaplatí|neplatí|platit)[^.“]*)")
JINAK = re.compile(r",?\s+(?:jinak|inak) ([^.“]+)")
NADPISY = {"cs": ("Uděláme to za vás", "Ušetřete si práci", "Všechno v 1 ceně"),
           "sk": ("Urobíme to za vás", "Ušetrite si prácu", "Všetko v 1 cene")}
HACKY = {"cs": ("Znáte tenhle problém?", "Co dostanete za %s?", "Chcete to mít bez práce navíc?"),
         "sk": ("Poznáte tento problém?", "Čo dostanete za %s?", "Chcete to mať bez práce navyše?")}
# 1 headline per obor A, B, C, so 3 obory never show the same ad (2026-12-02)
PREDEM = {"cs": ("Cenu i garanci znáte předem", "Garanci máte napsanou předem", "Víte předem, co dostanete"),
          "sk": ("Cenu aj garanciu poznáte vopred", "Garanciu máte napísanú vopred", "Viete vopred, čo dostanete")}
TELO = {"cs": "Všechno podstatné najdete níže.", "sk": "Všetko podstatné nájdete nižšie."}


def _cisty(s, lang="cs"):
    """On-image text without what a picture may never show (networks by name, dashes, scores), in the plan's language."""
    na, pro, ze = SITE_SLOVA["sk" if lang == "sk" else "cs"]
    s = SITE.sub(lambda m: {"na": na, "pro": pro, "pre": pro}.get(m.group(1).lower(), ze), norm(s))
    s = re.sub(r"\s*\(\d+ z 10\)", "", s.replace("**", ""))
    s = re.sub(r"\s+", " ", CS_BRANDS.sub("", re.sub(r"\s*[–—]\s*", ", ", s)).replace('"', ""))
    return re.sub(r"\s+([,.?!])", r"\1", s).strip(" *„“")


def _smi(s, o, lang, own=()):
    err = []
    check("x", s, lang, "cs", err)
    allowed = {t for t in tokens(" ".join(str(x) for x in _texty(o)))}
    return bool(s) and not err and MARK not in s and all(t in allowed for t in tokens(s)) and not names(s, own)


def _texty(o):
    for v in o.values():
        for x in v if isinstance(v, list) else [v]:
            yield from x.values() if isinstance(x, dict) else [x or ""]


def _prvni(kand, o, lang, own, slov=99):
    return next((k for k in kand if k and len(k.split()) <= slov and _smi(k, o, lang, own)), None)


_JEDNOTKA = r"\d[\d\u00a0 ]*(?:,\d+)? ?(?:(?:Kč|€|EUR)(?!\w)|(?:hodin|hodín|minut|minút|dn[íeů]|dní|týdn|týžd)\w*)"
_OBDOBI = r"(?: (?:měsíčně|mesačne|týdně|týždenne|ročně|ročne|denně|denne|každý (?:měsíc|mesiac|týden|týždeň|den|deň|rok)))?"
_ZTRATA = re.compile(r"„(?:Přicházíte|Prichádzate) o ([^“]+?)(?=, |[.“?!])")


def _ztrata(s, lang):
    """[loss question, „protože“ question] of the 🔥 row; "" where its words make no whole short question („5 hodin
    večerů před …“)."""
    m = _ZTRATA.search(s)
    co = norm(m.group(1)).strip() if m else ""
    cela = re.fullmatch(_JEDNOTKA + _OBDOBI, co) if re.search(r"\d", co) else len(co.split()) <= 5
    ztrata = "%s %s?" % ({"cs": "Přicházíte o", "sk": "Prichádzate o"}[lang], co) if co and cela else ""
    proc = re.search(r"(?:protože|pretože) ([^“.?!]+)", s[m.start():]) if m else None
    proc = norm(proc.group(1)).strip() if proc else ""
    cela = proc and len(proc.split()) <= 9 and not re.search(r"\d", proc)
    return [ztrata, proc[0].upper() + proc[1:] + "?" if cela else ""]


def _karta(text, letter, lang="cs"):
    """(promise, problem, loss question, guarantee text, obor) of the offer's 🏆 card, "" where the plan is silent."""
    m = re.search(r"^####[ \t]+🏆[ \t]+%s\d[^\n]*\n((?:>.*\n?|[ \t]*\n)+)" % letter, text, re.M)
    card = m.group(1) if m else ""
    row = lambda lab: next(iter(re.findall(r"\*\*%s[^*]*:\*\*[ \t]*(.+)" % lab, card)), "")  # noqa: E731
    proc = row("(?:Proč to kupující chce|Prečo to kupujúci chce)")
    obor = re.search(r"^###[ \t]+🏢[ \t]+(?:Obor|Odbor|Odvetvie) %s,[ \t]*(.+)$" % letter, text, re.M)
    return (row("(?:Nabídka|Ponuka)"), VETA.split(re.split(r"\w+ (?:řekneš|povieš)", proc)[0].strip())[0],
            _ztrata(proc, lang), row("(?:Když to nevyjde|Keď to nevyjde)"), obor.group(1).strip() if obor else "")


def _garance(slib, kdyz, body, lang):
    """Candidates of the 🛡️ line in the plan's own words, the closest promise first."""
    out = []
    for s in (kdyz, slib):  # the 🧯 sentence names the promised thing, the offer only points at it
        out += [m.group(1) for m in OCHRANA.finditer(s)]
        out += ["když to nevyjde, " + m.group(1) for m in JINAK.finditer(s)]
    out += [x for x in VETA.split(kdyz) if re.search("zdarma|zadarmo", x)] + [slib]
    cond = re.search(r"Platí, (?:když|keď)[^.]*\.", body)
    return ["%s %s" % (GUARANTEE[lang], x[:1].lower() + x[1:].rstrip(".") + ".") for x in (_cisty(y, lang) for y in out + [
        cond.group(0) if cond else ""]) if x]


def jazyk(text):
    """Rychlý labels stay Czech in a Slovak plan, so its letters decide: a Czech plan is full of ě, ř and ů."""
    sk, cs = (len(re.findall(r, text)) for r in (r"[äôľĺŕ]|\b(?:ktor|alebo|mesačn|keď|zadarmo)\w*", r"[ěřů]"))
    return "sk" if sk >= 20 and sk > cs / 2 else plan_language(text)


def _zkrat(s, slov=7):
    """At most `slov` words, cut where a part of the sentence ends, never after a small word („… na“)."""
    w = s.split()
    if len(w) <= slov:
        return s
    head = " ".join(w[:slov])
    head = head.rsplit(",", 1)[0] if head.count(",") and len(head.rsplit(",", 1)[0].split()) >= 2 else head
    return re.sub(r"(?:\s+(?:\w{1,2}|pro|pre|při|pri|nad|pod|před|pred|bez|nebo|alebo|když|keď|který|která|které|ktorý|aby|že|jak|ako|\d+))+$",
                  "", head).rstrip(" ,")


def _castka_slov(o):
    return o.get("price_monthly") or o["price"]


def _nabidka(o, text, letter, lang, slib, kdyz):
    body = _offer_heads(text).get(letter, (None, ""))[1] + _price_heads(text).get(letter, (None, ""))[1]
    for f in ("name", "scarcity"):
        if marked(o.get(f)):
            q = re.search(r"„(.+)“ přepiš:", o[f])
            s = _cisty(q.group(1), lang) if q else ""
            o[f] = s if _smi(s, dict(o, x=s), lang, s.split()) else None if f == "scarcity" else o[f]
    for x in o["items"] + o["bonuses"]:
        q = re.search(r"„(.+)“ přepiš:", x["label"])
        x["label"] = _cisty(q.group(1), lang) if q else x["label"]
        x["value"] = {"cs": "v ceně", "sk": "v cene"}[lang] if marked(x.get("value")) else x["value"]
        x["label"] = _zkrat(x["label"]) if MARK not in x["label"] else x["label"]
    rows = o["items"] + o["bonuses"]
    if marked(o.get("total")) or all(x["value"] in ("v ceně", "v cene") for x in rows):  # no provable sum: a picture without it
        o.update(total=None, multiplier=None)
        for x in rows:
            x["value"] = {"cs": "v ceně", "sk": "v cene"}[lang]
    if marked(o.get("guarantee")):
        o["guarantee"] = next((g for g in _garance(slib, kdyz, body, lang) if _smi(g, dict(o, x=g), lang)), o["guarantee"])


def _reklama(a, o, lang, own, texty, n, used, obor):
    slib, problem, ztrata = texty
    h, name = HACKY[lang], o["name"]
    dily = [x["label"] for x in o["items"]]
    nad = {"reklama-1": [name] + dily, "reklama-2": (ztrata, ztrata[::-1], [ztrata[1], h[0]])[obor] + [h[0], h[2]],
           "pribeh": [o.get("multiplier"), PREDEM[lang][obor]]}[a["slug"]]
    for r in a["areas"]:
        if marked(r) and r["role"] == "headline":
            r["text"] = _prvni([x for x in nad if x not in used], o, lang, own, 9) or NADPISY[lang][n]
        elif marked(r):
            r["text"] = _prvni([x for x in dily if x not in used], o, lang, own, 5) or NADPISY[lang][2]
        used.add(r["text"])
    pc = a["platform_copy"]
    if marked(pc.get("headline")):
        pc["headline"] = _prvni((name,), o, lang, own) or NADPISY[lang][0]
    if marked(pc["primary_text"]):
        hook = {"reklama-1": ztrata + [h[2]], "reklama-2": (h[0],), "pribeh": (h[1] % _castka_slov(o), h[2])}[a["slug"]]
        telo = {"reklama-1": (slib, problem), "reklama-2": (problem, slib), "pribeh": (slib,)}[a["slug"]]
        from obrazky_zplanu_brief import _blocks, _wrap
        keep = [b for b in _blocks(pc["primary_text"]) if b[:1] in EMOJI or b.startswith("🛡")]
        pc["primary_text"] = "\n\n".join([_wrap(_prvni(hook, o, lang, own) or h[2]), _wrap(
            _prvni([_cisty(x, lang) for x in telo], o, lang, own) or TELO[lang])] + keep)


def _vyber(text):
    """The motif of every ad of the plan: all offers at once, so no 2 obory look the same."""
    rows = []
    for x in plan_letters(text):
        name = _offer_heads(text).get(x, (None, ""))[0] or ""
        _, problem, _, _, obor = _karta(text, x)
        rows.append((x, obor or name, name, offer_kind(text, x), problem))
    return motivy(rows)


def dopln(b, text, letter, slozka=None):
    """The brief with its offer and 3 ads filled; validate(jen_reklamy(b)) names what is still wrong. `slozka` = the
    brief's folder: business_name is then the person's firm (znacka.inzerent), never an offer."""
    from obrazky_zplanu_brief import _copy
    b, letter = copy.deepcopy(b), letter.upper()
    lang, o = b["language"], b["offer"]
    kdo = znacka.inzerent(slozka, lang) if slozka else {}
    firma = kdo.get("name") if kdo.get("name") not in znacka.ZADNA.values() else None
    if firma:
        b["business_name"] = firma  # latest answer wins
    slib, problem, ztrata, kdyz, obor = _karta(text, letter, lang)
    _nabidka(o, text, letter, lang, slib, kdyz)
    obor = obor or o["name"]
    for f, v in (("business_name", firma or None), ("place", None), ("industry", "small local business: " + obor),
                 ("audience", "buyers in this field: " + obor)):
        if marked(b.get(f)):
            b[f] = v
    if marked(b.get("style")) or not ok_style(b.get("style")):
        b.pop("barva", None)
        b.update(styl(hint(text, letter), "%s|%s|%s" % (offer_kind(text, letter), letter, o["name"]), obor, b.get("brand")))
    own = {w.strip("„“,.") for x in [o["name"]] + [i["label"] for i in o["items"] + o["bonuses"]]
           for w in [x] + x.split()}
    texty = [_cisty(slib, lang), _cisty(problem, lang), [_cisty(x, lang) for x in ztrata]]
    texty[0] = texty[0] if not texty[0] or texty[0].endswith((".", "!", "?")) else texty[0] + "."
    mot, used = _vyber(text).get(letter, {}), set()
    for n, a in enumerate(x for x in b["assets"] if x.get("slug") in CASTI):
        a["platform_copy"]["primary_text"] = _copy(o, lang, "ad", a["platform_copy"]["primary_text"])
        if marked(a.get("scene")) and mot or a.get("scene") in {m["scena"] for m in mot.values()}:
            a["motiv"] = mot[a["slug"]]
            a["scene"] = a["motiv"]["scena"]
        _reklama(a, o, lang, own, texty, n, used, "ABC".find(letter) % 3)
    return b


def chyby(b, folder):
    """What still blocks the 3 ads: the same check the drawing runs."""
    return list(dict.fromkeys(validate(jen_reklamy(b), folder)))
