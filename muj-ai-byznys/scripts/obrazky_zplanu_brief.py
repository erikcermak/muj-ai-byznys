"""Plan ➜ brief.json beside the plan: the offer (obrazky_zplanu) and the 8 fixed assets around it, ✍ only on what
the model writes; a re-run keeps what it wrote and refreshes what came from the plan. The kind of the SOLD thing
(„Hotová věc“, obrazky_druh) sets `product` and so the looks of both product samples; the brand door (znacka.json)
sets `brand` in both modes, a brief without a stored brand has none; a „Dárek“ row turns the promo post into the
gift in its own format, with „zdarma“ on it. `otisk` in the brief names the offer it was written for: for another offer
(a 2nd plan in the same folder) nothing is kept and the old pictures move to muj-ai-byznys-starsi-obrazky/ (SEC-5).
"""
import json, re
from pathlib import Path

from obrazky_brief import validate
import obrazky_logo
from obrazky_nabidka import FREE, LOOKS
from obrazky_obrazovka import PRODUCTS
from obrazky_pokryti import jen_reklamy
import obrazky_rychle
from obrazky_texty import EMOJI, LINE_MAX, MONEY, norm
from obrazky_zplanu import MARK, done, mark, marked, offer_from_plan, plan_language, plan_letters, price_lines
from obrazky_zplanu_format import formats_from_plan
from obrazky_zplanu_otisk import odloz, otisk, platny

FIXED = {"cs": {"nabidka-1": "Příspěvek s nabídkou", "nabidka-2": "Příspěvek s nabídkou a fotkou", "promo": "Promo příspěvek",
                "reklama-1": "Reklama do příspěvků", "reklama-2": "Druhá reklama do příspěvků", "pribeh": "Reklama do příběhů",
                "button": "Další informace", "bonus": "Bonus", "darek": "Příspěvek s dárkem zdarma"},
         "sk": {"nabidka-1": "Príspevok s ponukou", "nabidka-2": "Príspevok s ponukou a fotkou", "promo": "Promo príspevok",
                "reklama-1": "Reklama do príspevkov", "reklama-2": "Druhá reklama do príspevkov", "pribeh": "Reklama do príbehov",
                "button": "Ďalšie informácie", "bonus": "Bonus", "darek": "Príspevok s darčekom zadarmo"}}
SHAPE = (("nabidka-1", "package", "balicek-karta", "4:5"), ("nabidka-2", "package", "balicek-foto", "4:5"),
         ("promo", "post", "karusel-slide", "4:5"), ("reklama-1", "ad", "reklama-feed", "4:5"),
         ("reklama-2", "ad", "reklama-feed", "4:5"), ("pribeh", "ad", "reklama-pribeh", "9:16"))
CREATIVE = ("business_name", "place", "style", "industry", "audience", "product")


def _wrap(text, first=""):
    """Lines of at most LINE_MAX characters; an amount like 3 500 Kč never breaks."""
    protect = MONEY.sub(lambda m: m.group(0).replace(" ", " "), norm(first + text))
    lines, cur = [], ""
    for w in protect.split(" "):
        if cur and len(cur) + 1 + len(w) > LINE_MAX:
            lines.append(cur)
            cur = w
        else:
            cur = cur + " " + w if cur else w
    return "\n".join(lines + [cur]).replace(" ", " ")


def _blocks(text):
    return [b.strip("\n") for b in re.split(r"\n[ \t]*\n", text.strip())] if isinstance(text, str) else []


def _copy(o, lang, kind, old_text, gift=None):
    """primary_text: the model's hook and body blocks (kept from old_text once written) + ✅ 💰 🛡️ ⏳ from the offer."""
    mine = [b for b in _blocks(old_text) if b[:1] not in EMOJI and not b.startswith("🛡")]
    if not mine or marked(mine):
        tip = "1 až 2 věty o dárku „%s“ %s a co v něm kupující hned zjistí" % (gift["name"], FREE[lang]) if gift else (
            "tip, který si kupující hned vyzkouší" if kind == "post" else "1 až 2 krátké věty, proč to kupující chce")
        mine = [mark("háček, otevřená otázka, která končí „?“, jiná než u ostatních obrázků"), mark(tip)]
    w = FIXED[lang]
    parts = [i["label"] for i in o["items"]][:4 - min(1, len(o["bonuses"]))] + [w["bonus"] + " " + i["label"] for i in o["bonuses"]]
    ticks = [] if kind == "post" else ["\n".join(_wrap(p, "✅ ") for p in parts[:4])]
    money = "\n".join(_wrap(x, "💰 " if n == 0 else "") for n, x in enumerate(price_lines(o, lang)))
    tail = [money, _wrap(o["guarantee"], "🛡️ ")] + ([_wrap(o["scarcity"], "⏳ ")] if o.get("scarcity") else [])
    return "\n\n".join(mine + ticks + tail)


def _areas(slug, o, lang, old, gift=None):
    """Fixed texts (badge = price, or „zdarma“ on the gift, button) from the plan; headline and lines are the model's,
    kept once written."""
    head = {"role": "headline", "text": mark("krátký nadpis na obrázek, jiný u každé reklamy")}
    badge, button = {"role": "badge", "text": " ".join(price_lines(o, lang))}, {"role": "button", "text": FIXED[lang]["button"]}
    fresh = {"promo": [head] + ([{"role": "badge", "text": FREE[lang]}] if gift else []),
             "reklama-1": [head, {"role": "benefit row 1", "text": mark("1 přínos nejvýš 5 slovy")}, badge, button],
             "reklama-2": [head, badge, button], "pribeh": [head, badge]}[slug]
    old = [r for r in old or [] if isinstance(r, dict) and done(r)]
    got = {r.get("role"): r for r in old}
    out = [got.get(r["role"], r) if MARK in r["text"] else r for r in fresh]
    return out + [r for r in old if r.get("role") not in {x["role"] for x in fresh}]


def brief_from_plan(text, letter, old=None, lang=None):
    """Brief v2 for offer `letter` of the plan: offer word for word from the plan (obrazky_nabidka.offer_from_plan),
    the 8 fixed assets around it, ✍ mark() on what only the model writes; old = the brief to update, its written
    ✍ fields kept, so a re-run after an edited plan changes only what came from the plan."""
    old = platny(old, text, letter) or {}
    lang, o = lang or plan_language(text), offer_from_plan(text, letter, lang)
    product, gift = formats_from_plan(text, letter, lang)
    po = old.get("offer") if isinstance(old.get("offer"), dict) else {}
    for f, v in list(o.items()):
        if marked(v) and done(po.get(f)) and po.get(f) not in ("", []):
            o[f] = po[f]
    b = {"version": 2, "language": lang, "otisk": otisk(text, letter)}
    hints = {"business_name": "doporučený název firmy z „ano“", "place": "město nebo kraj z plánu",
             "style": "id doporučeného směru ze scripts/obrazky-styly-*.json",
             "industry": "English: main industry and city", "audience": "English: who the clients are",
             "product": None}
    for f in CREATIVE:
        b[f] = old[f] if done(old.get(f)) else mark(hints[f]) if hints[f] else product
    if done(product):
        b["product"] = product  # the plan's format word wins over an earlier pick
    b.update({k: v for k, v in old.items() if k not in b and k not in ("offer", "assets", "plan") and done(v)})
    b["plan"], b["offer"] = "plan.md", o
    fixed = {s for s, *_ in SHAPE}
    oa = {a.get("slug"): a for a in old.get("assets") or [] if isinstance(a, dict)}
    samples = [a for a in old.get("assets") or [] if isinstance(a, dict) and a.get("slug") not in fixed]
    looks = PRODUCTS[b["product"]]["preview"] if b["product"] in PRODUCTS else []
    samples = samples if samples and not marked(samples) else [
        {"slug": "produkt-%d" % n, "kind": mark("English: what the sample is"), "viewer": "zakaznik",
         "caption": mark("krátký popis česky"),
         "ratio": LOOKS["looks"][looks[n - 1]]["ratios"][0] if len(looks) >= n else mark("16:9, 4:5, …"),
         "look": looks[n - 1] if len(looks) >= n else mark("look typu product, styly-obrazku.md"),
         "scene": mark("English: the scene"), "areas": [{"role": "headline", "text": mark("texty ukázky pro zákazníky klienta")}]}
        for n in (1, 2)]
    b["assets"] = samples
    for slug, kind, look, ratio in SHAPE:
        g = gift if slug == "promo" else None
        a, prev = {"slug": slug, "kind": kind, "viewer": "kupujici", "caption": FIXED[lang]["darek" if g else slug], "ratio": ratio,
                   "look": look}, oa.get(slug) or {}
        if kind != "package":
            a["scene"] = prev["scene"] if done(prev.get("scene")) else mark(
                "English: the place around the product; a video or printed product shows itself, no device needed")
            a["areas"] = _areas(slug, o, lang, prev.get("areas"), g)
        if g:
            a["format"], a["screen"] = g["format"], [{"role": "title", "text": g["name"]}]
        pc = prev.get("platform_copy") if isinstance(prev.get("platform_copy"), dict) else {}
        a["platform_copy"] = {"primary_text": _copy(o, lang, kind, pc.get("primary_text"), g),
                              "headline": pc["headline"] if done(pc.get("headline")) else mark("nadpis pod obrázkem"),
                              "cta": FIXED[lang]["button"]}
        b["assets"].append(a)
    b.setdefault("gifs", [])
    return b


def write_from_plan(plan_path, rychly=False):
    """Writes muj-ai-byznys-obrazky/<a|b|c>/brief.json + plan.md beside the plan and says what is left for the model;
    rychly: code fills the 3 ads (obrazky_rychle) and draws them, the ✍ of the skipped pictures block nothing."""
    plan = Path(plan_path)
    try:
        text = plan.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        print("Plán %s nejde přečíst: %s" % (plan, e))
        return 1
    for letter in plan_letters(text) or list("ABC"):
        d = plan.parent / "muj-ai-byznys-obrazky" / letter.lower()
        d.mkdir(parents=True, exist_ok=True)
        try:
            old = json.loads((d / "brief.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            old = None
        if old is not None and platny(old, text, letter) is None:
            odloz(d)
        b = brief_from_plan(text, letter, old, obrazky_rychle.jazyk(text) if rychly else None)
        br = obrazky_logo.brand(plan.parent, d)
        if br:
            b["brand"] = br
        else:
            b.pop("brand", None)
        b = obrazky_rychle.dopln(b, text, letter, d) if rychly else b
        (d / "brief.json").write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (d / "plan.md").write_text(text, encoding="utf-8")
        left = marked(jen_reklamy(b) if rychly else b)
        err = [] if left else obrazky_rychle.chyby(b, d) if rychly else validate(b, d)
        print("%s: %s" % (d / "brief.json", "doplň %d polí s „%s“: %s" % (len(left), MARK, ", ".join(p for p, _ in left))
                          if left else "prošel kontrolou" if not err else "neprošel kontrolou:\n- " + "\n- ".join(dict.fromkeys(err))))
    from obrazky_moznosti import nakresli
    out, code = plan.parent / "muj-ai-byznys-obrazky", 0
    if rychly:
        from kresleni.obrazky_svg import main as kresli
        code = kresli([str(out), "--rychly"])
    nakresli(plan, out)  # its failure is 1 line: the ads and the page stand without it
    from obrazky_produkt import nakresli as produkt
    produkt(plan, out)  # after the gallery: obrazky_galerie rewrites manifest.json from the brief alone
    return code


def from_plan_cli(argv):
    """obrazky.py --z-planu <muj-ai-byznys-plan.md> [--rychly]"""
    i = argv.index("--z-planu")
    if i + 1 >= len(argv):
        print("Použití: obrazky.py --z-planu <cesta k muj-ai-byznys-plan.md>")
        return 2
    from obrazky_pokryti import rezim
    return write_from_plan(argv[i + 1], rezim(argv[i + 1], Path(argv[i + 1]).parent, "--rychly" in argv))
