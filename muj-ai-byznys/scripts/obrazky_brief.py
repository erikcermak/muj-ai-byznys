"""Brief v2: the one validator (load: all errors at once, in Czech) and each asset's image text.

Invariant: money, percent and multiplier tokens on assets come verbatim from `offer`; a scene that
shows a device names every line on its screen (obrazky_obrazovka.py); no names of people or other firms.
"""
import json, re
from pathlib import Path

from obrazky_gif import check_gifs
from obrazky_nabidka import LOOKS, SCENES, STYLES, TEXT_FIELDS, check_brand, check_offer, missing_multiplier, package_areas
from obrazky_nabidka import check_gift
from obrazky_obrazovka import asset_areas, check_product, check_scene, check_screen, look_of  # noqa: F401 (asset_areas: public door)
from obrazky_texty import LETTERS, MONEY, Stop, check, image_type, names, norm, tokens, words
from obrazky_web import carousels, check_files, relative, asset_rules
from obrazky_zplanu import marked

MAX_ASSETS = 12
MAX_WORDS, MAX_WORDS_PACKAGE = 60, 75
VERBATIM = {SCENES["package"][f] for f in ("guarantee", "scarcity")}
RATIOS = ("1:1", "4:5", "2:3", "3:2", "16:9", "9:16", "3:4", "4:3")
FEED_KINDS = ("ad", "post", "package")
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
MAX_INSPIRATION = 20 * 1024 * 1024


def _str(v):
    return isinstance(v, str) and v.strip() != ""


def _areas_ok(areas):
    return isinstance(areas, list) and all(
        isinstance(r, dict) and _str(r.get("role")) and _str(r.get("text"))
        and r.get("speaker") in (None, "customer", "bot") for r in areas)


def _texts(areas):
    for ar in areas:
        t = ar.get("text")
        yield from (t if isinstance(t, list) else [t])


def _look(a, w, base, err):
    """look = a known layout whose ratios fit; inspiration = 1 image beside the brief."""
    look = a.get("look")
    if look is not None:
        lk = LOOKS["looks"].get(look)
        if not lk:
            err.append(w + ": „look“ je jeden z: " + ", ".join(LOOKS["looks"]))
        elif a.get("ratio") in RATIOS and a["ratio"] not in lk["ratios"]:
            err.append(w + ": look %s má „ratio“ %s" % (look, " nebo ".join(lk["ratios"])))
    p = a.get("inspiration")
    if p is None:
        return
    f = base / p if any(relative(p, x) for x in (".jpg", ".jpeg", ".png", ".webp")) else None
    if not f:
        err.append(w + ": „inspiration“ je relativní cesta k obrázku .jpg, .png nebo .webp vedle briefu")
    elif not f.is_file():
        err.append(w + ": „inspiration“: soubor %s neexistuje" % p)
    elif f.stat().st_size > MAX_INSPIRATION:
        err.append(w + ": „inspiration“ je větší než 20 MB")
    else:
        with f.open("rb") as h:
            if not image_type(h.read(16)):
                err.append(w + ": „inspiration“ není obrázek PNG, JPEG ani WEBP")


def _asset(b, a, w, ctx, err):
    lang, o, offer_ok = b["language"], ctx["offer"], ctx["offer_ok"]
    kind, viewer = a.get("kind"), a.get("viewer", "kupujici" if a.get("kind") == "package" else None)
    if not _str(kind):
        err.append(w + ": chybí „kind“")
    if viewer not in ("zakaznik", "kupujici"):
        err.append(w + ": „viewer“ je zakaznik nebo kupujici")
    if not _str(a.get("caption")):
        err.append(w + ": chybí „caption“")
    if a.get("ratio") not in RATIOS:
        err.append(w + ": „ratio“ je jedno z " + ", ".join(RATIOS))
    pc, later = a.get("platform_copy"), a.get("slug") in ctx["later"]
    if kind in FEED_KINDS and not later:
        if not (isinstance(pc, dict) and all(_str(pc.get(k)) for k in ("primary_text", "headline", "cta"))):
            err.append(w + ": „platform_copy“ má primary_text, headline a cta")
            pc = None
    elif pc is not None:
        err.append(w + (": text k příspěvku má jen 1. karta kolotoče" if later else ": „platform_copy“ mají jen ad, post, package"))
    pc = pc if isinstance(pc, dict) else {}
    _look(a, w, ctx["base"], err)
    if kind == "package":
        if a.get("areas") or a.get("scene") or a.get("screen_from"):
            err.append(w + ": package nemá „areas“, „scene“ ani „screen_from“, skript ho složí z „offer“")
        over = areas = package_areas(o, lang) if offer_ok else []
    else:
        if not _str(a.get("scene")):
            err.append(w + ": chybí „scene“ (anglický popis scény)")
        else:
            check_scene(a, w, err)
        if not _areas_ok(a.get("areas") or []):
            err.append(w + ": „areas“ je seznam {role, text, speaker?} se speaker customer nebo bot")
            return
        over, screen = check_screen(b, a, w, err)
        areas = over + screen
    cap, n = look_of(a).get("max_words"), words(_texts(over))
    if cap is not None and n > cap:
        err.append(w + ": %d slov %s, max %d" % (n, "mimo obrazovku" if look_of(a).get("overlay") else "na obrázku", cap))
    # guarantee and limit are copied word for word, so they cannot be cut; the drawing's fit check bounds them
    counted = [r for r in areas if r["role"] not in VERBATIM] if kind == "package" else areas
    if words(_texts(counted)) > (MAX_WORDS_PACKAGE if kind == "package" else MAX_WORDS):
        err.append(w + ": %d slov na obrázku%s, max %d" % (words(_texts(counted)), " bez garance a omezení" if kind == "package" else "",
                                                       MAX_WORDS_PACKAGE if kind == "package" else MAX_WORDS))
    bots = [r for r in areas if r.get("speaker") == "bot"]
    if bots and not re.search(r"\bAI\b", str(bots[0]["text"])):
        err.append(w + ": první zpráva bota říká, že je to AI")
    mine = [] if kind == "package" else (a.get("areas") or []) + (a.get("screen") if _areas_ok(a.get("screen")) else [])
    shown = [("caption", a.get("caption"), "cs"), ("scene", a.get("scene"), "en")]
    shown += [("areas.role", r.get("role"), "en") for r in mine] + [("areas", t, "cs") for t in _texts(mine)]
    shown += [("platform_copy." + k, v, "cs") for k, v in pc.items()]
    for f, s, mode in shown:
        check(w + " " + f, s, lang, mode, err, lines=f.endswith("primary_text"))
        if mode != "cs" or not isinstance(s, str):
            continue
        for t in tokens(s):
            if t not in ctx["allowed"]:
                err.append(w + " %s: „%s“ není doslova z nabídky" % (f, t))
            elif viewer == "zakaznik" and MONEY.fullmatch(t):
                err.append(w + " %s: ukázka pro zákazníka neukazuje cenu z nabídky („%s“)" % (f, t))
        if f != "caption":
            for nm in names(s, ctx["own"]):
                err.append(w + " %s: „%s“ vypadá jako jméno člověka nebo firmy. Jména na ukázce nejsou, "
                           "ukaž čas a počet osob; běžné slovo piš malým písmenem" % (f, nm))
    check_gift(a, _texts(areas), lang, w, err)
    if kind == "part":
        items = (o.get("items") if offer_ok else None) or []
        it = a.get("item")
        if viewer != "kupujici" or not (type(it) is int and 1 <= it <= len(items)):
            err.append(w + ": part má „viewer“ kupujici a „item“, číslo části z offer.items od 1")
        elif not any(norm(str(t)) == norm(str(items[it - 1].get("label"))) for t in _texts(areas)):
            err.append(w + ": part nese v „areas“ doslova název své části „%s“" % items[it - 1].get("label"))
    elif viewer == "kupujici" and not later and not a.get("format"):
        group = ctx["groups"].get(str(a.get("carousel"))) or [a]
        own = [areas if x is a else x.get("areas") or [] if _areas_ok(x.get("areas") or []) else [] for x in group]
        seen = [t for x in own for t in _texts(x)] + list(pc.values())
        blob = " ".join(norm(str(s)) for s in seen)
        if not any(re.search(r"(?<!\d)" + re.escape(h), blob) for h in ctx["hook"]):
            err.append(w + ": ukázka pro kupujícího nese doslova cenu, garanci nebo omezení z nabídky"
                       + (" (stačí na 1 kartě kolotoče)" if a.get("carousel") else ""))


def validate(b, base=Path(".")):
    """All problems of a v2 brief as Czech lines; [] = ready to draw."""
    if not isinstance(b, dict) or b.get("version") != 2:
        return ["Brief je ve staré podobě (chybí \"version\": 2). Napiš ho znovu podle "
                "references/obrazky-claude-code.md."]
    left = marked(b)
    if left:  # a brief from the plan: until every ✍ is written, those are the only lines worth reading
        return ["%s: %s" % (p, v) for p, v in left]
    err = []
    if b.get("language") not in LETTERS:
        err.append("„language“ je cs nebo sk")
    lang = b["language"] if b.get("language") in LETTERS else "cs"
    for f in ("industry", "audience"):
        if not _str(b.get(f)):
            err.append("chybí „%s“" % f)
    if b.get("business_name") is not None and not _str(b.get("business_name")):
        err.append("„business_name“ je název firmy, nebo ho vynech")  # optional: no picture needs it
    if b.get("style") not in STYLES:
        err.append("„style“ je id stylu ze scripts/obrazky-styly-*.json (doporučený směr)")
    err += check_brand(b, base)
    offer_err = check_offer(b.get("offer"), lang)
    err += offer_err or missing_multiplier(b["offer"])
    o = b.get("offer") if isinstance(b.get("offer"), dict) else {}
    texts = [("business_name", b.get("business_name"), "cs")] + [("offer." + f, o.get(f), "cs") for f in TEXT_FIELDS]
    for i in (o.get("items") or []) + (o.get("bonuses") or []):
        if isinstance(i, dict):
            texts += [("offer: " + str(i.get("label")), i.get(k), "cs") for k in ("label", "value")]
    texts += [(f, b.get(f), "about") for f in ("industry", "audience")]
    for f, s, mode in texts:
        check(f, s, lang, mode, err)
    assets = b.get("assets")
    if not isinstance(assets, list) or not 1 <= len(assets) <= MAX_ASSETS:
        err.append("„assets“ je seznam 1 až %d ukázek" % MAX_ASSETS)
        assets = []
    ctx = {"offer": o, "offer_ok": not offer_err, "lang": lang,
           "allowed": {t for f, s, _ in texts if f.startswith("offer") and isinstance(s, str) for t in tokens(s)},
           "hook": [norm(o[f]) for f in ("price", "guarantee", "scarcity") if _str(o.get(f))],
           "base": base, "own": {x.strip("„“,.") for s in (b.get("business_name"), o.get("name"), b.get("place")) if isinstance(s, str) for x in s.split()}
           | {i["label"].strip("„“ ") for i in (o.get("items") or []) + (o.get("bonuses") or [])
              if isinstance(i, dict) and _str(i.get("label"))},
           "by_slug": {a.get("slug"): a for a in assets if isinstance(a, dict) and isinstance(a.get("slug"), str)},
           "style": STYLES.get(b.get("style")) or {"colors": {}}, "ai_label": SCENES["gallery"][lang]["ai_label"]}
    ctx["groups"], ctx["later"] = carousels(assets, SLUG, err)
    seen, frames = set(), {}
    view = dict(b, language=lang)
    for n, a in enumerate(assets, 1):
        if not isinstance(a, dict):
            err.append("assets[%d] není objekt" % n)
            continue
        slug = a.get("slug")
        w = "assets[%d] (%s)" % (n, slug)
        if not (isinstance(slug, str) and re.fullmatch(SLUG, slug) and len(slug) <= 40):
            err.append(w + ": „slug“ jen a-z, 0-9 a -")
        elif slug in seen:
            err.append(w + ": „slug“ už je použitý")
        seen.add(slug)
        frames[slug] = (a.get("ratio"), a.get("scene"))
        _asset(view, a, w, ctx, err)
    asset_rules(assets, err, o)
    check_product(b, err)
    err += check_gifs(b.get("gifs"), frames, lambda f, s: check(f, s, lang, "cs", err))
    if b.get("style") in STYLES:
        check_files(b, base, ["%02d-%s" % (i, a.get("slug")) for i, a in enumerate(assets, 1) if isinstance(a, dict)], ctx, err)
    return err


def load(path):
    p = Path(path)
    try:
        b = json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Stop("Soubor s briefem " + str(path) + " neexistuje.")
    except ValueError as e:
        raise Stop("Brief není platný JSON: " + str(e))
    err = validate(b, p.resolve().parent)
    if err:
        raise Stop("Brief neprošel kontrolou:\n- " + "\n- ".join(dict.fromkeys(err)))
    return b

