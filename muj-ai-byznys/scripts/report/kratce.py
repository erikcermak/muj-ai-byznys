"""The short page's slots (kratce.html, approved design Kombi2, contract: plan 2026-12-03, spec-ui §2).

build(model, obrazky, md=None) -> dict; `model` is prehled.build's page model of the same plan (hosted: already unlinked)
and every shown text comes from it. `md` (report.py) only answers what the model cannot: the plan's language and whether
an ad's number is in the plan; without it the model's own texts answer. The renderer only lays the slots out. Invariants:
- every number comes from the plan, the calculator or kratce_cisla/kratce_fakta, which the number trace runs again; a
  slot without its data is None, a lost main block adds 1 warning, never a guess;
- an old card's „Popis“ is never the line for the buyer, its old benefits are never the new ones (kratce_text);
- no calendar date anywhere, also from an old plan (kratce_text, ruling 7); 1 roadmap in 1 voice: the plan's own „Kroky“
  (Rychlý, ARCH-10), else the same 5 fixed steps (rulings 7, 9);
- `obory[].reklamy` are the ads of every obor, all run by znacka.inzerent (never an offer name); a way's picture is
  matched by its `n`;
- each picture file of an offer sits in 1 slot by its manifest role (`sloty`), never by order: `produkt` on the card,
  `reklama` in „Příklady reklam“; no product picture → the card has none, never an ad; no `reklama` of the recommended
  offer → 1 warning, its product never counts as an ad.
"""
from . import kratce_fakta
from .html import pictures
from .fotky import manifest, role
from .kratce_cisla import spocti, zpusoby_modelu
from .kratce_text import SLOVA, cesta, cisto, kroky, kroky_sk, osloveni, prinosy, texty
from .kratce_vstup_reklam import reklamy
from .verze import kontrola

kontrola()
from karta_a import bez_formatu  # noqa: E402
import rychly_zaver  # noqa: E402  the 1 source of the 5 steps (ARCH-7)
import obrazky_druh  # noqa: E402  the 1 source of a deliverable's kind
import znacka  # noqa: E402  the 1 advertiser door (inzerent)

KROKY = kroky(rychly_zaver.KROKY)
MISTA_MOST = ("Chceš se naučit, jak na těchto místech najít kontakty a s AI oslovit ideální zákazníky s touhle nabídkou? "
              "Přidej se do komunity AI Tvůrci.")


def _forma(n, tvary):
    return tvary[0 if n == 1 else 1 if 2 <= n <= 4 else 2]


def souhrn(z, lang="cs"):
    """The cover sentence (V8 v3 :593, owner ruling 1): how many ways and their order, never the plan's dated sentence."""
    n = sum(len(v or []) for v in z["pole"].values())
    w = SLOVA[lang]
    return w["souhrn"] % (n, _forma(n, w["moznost"]), _forma(n, w["razena"]))


def _radky(z, cisla, obrazky, lang):
    """The ways with the computed slots, the card texts in the new form and the picture of their own number."""
    w, pics = SLOVA[lang], {p["n"]: p for p in pictures(obrazky, "m") if p.get("n")} if obrazky else {}
    out = []
    for r in z["radky"]:
        vec, obr = bez_formatu(r.get("hotova_vec")), pics.get(r["n"])
        kind = r.get("kind") or obrazky_druh.druh(r["nazev"], r.get("hotova_vec") or "")
        druh = "nejlip" if r["n"] == z.get("hlavni") and r.get("skupina") == "zacni" else "volba"  # a group reason of a later way is its weakness
        texts = (r.get("pro_koho"), vec, r.get("ai"), r.get("ty"))  # „plati“ is on the card's face
        out.append({**r, **cisla[r["n"]], "hotova_vec": vec, "osloveni": osloveni(r.get("osloveni")), "kind": kind,
                    "proc_druh": druh,
                    "proc": z.get("volba") or r.get("proc") if druh == "volba" and r["n"] == z.get("hlavni") else r.get("proc"),
                    "prinos": prinosy(r.get("prinos")),
                    "obr": {**obr, "caption": obr["caption"] or w["obr"] % r["nazev"]} if obr else None,
                    "kdo": [{"typ": t, "nazev": n, "text": x}
                            for t, n, x in zip(("pro", "ukazka", "ai", "ty"), w["kdo"], texts) if x]})
    return {**z, "radky": out}


def sloty(obrazky, letter):
    """{file: role} of 1 offer folder: every picture file in exactly 1 slot (fotky.role)."""
    ims = manifest(obrazky, letter).get("images") if obrazky else None
    return {str(x.get("file")): role(x) for x in ims if isinstance(x, dict)} if isinstance(ims, list) else {}


def _v_slotu(obrazky, letter, want):
    """The pictures of 1 offer folder whose slot is `want`, in manifest order."""
    slot = sloty(obrazky, letter)
    return [p for p in (pictures(obrazky, letter) if obrazky else []) if slot.get(_soubor(p)) == want]


def _soubor(p):
    return p["file"].replace("\\", "/").rsplit("/", 1)[-1]


def _obory(model, obrazky, cisla, md, lang, warn):
    out, kdo = [], znacka.inzerent(obrazky, lang)  # 1 advertiser for every ad: the person's firm, never an offer
    for o in model.get("cenik") or []:
        L = o["letter"].lower()
        slot = sloty(obrazky, L)
        ads, w = reklamy(obrazky, L, o["name"], md, lang, kdo)
        warn += w
        out.append({**o, "pics": _v_slotu(obrazky, L, "produkt"), **cisla[o["letter"]],  # the page shows pics[0]
                    "reklamy": [r for r in ads if slot.get(_soubor(r["pic"])) == "reklama"]})
    return out


def build(model, obrazky, md=None):
    """The short page's slots of 1 plan, plus `varovani` (1 line per main block left out)."""
    warn = []
    md = md if md is not None else texty(model)
    lang = kratce_fakta.jazyk(md)
    cisla = spocti(model, lang)
    offers = model["hero"].get("offers") or []
    rec = next((o for o in offers if o["rec"]), offers[0] if offers else None)
    letter = (model.get("rec") or (rec or {}).get("letter") or "").lower()
    if not (letter and _v_slotu(obrazky, letter, "reklama")):  # the drawn product is never an ad
        warn.append("kratce: doporučená nabídka nemá obrázky reklam, takže krátká verze nemá „Příklady reklam“")
    z = zpusoby_modelu(model)
    if not z:
        warn.append("kratce: plán nemá způsoby K01-P07, takže krátká verze nemá 10 možností, mapu ani větu na titulce")
    else:
        z = _radky(z, cisla["zpusoby"], obrazky, lang)
    hlavni = (z or {}).get("hlavni")
    way = next((r for r in (z or {}).get("radky") or [] if r["n"] == hlavni), {})
    obory = _obory(model, obrazky, cisla["nabidky"], md, lang, warn)
    cover = next((o["pics"][0] for o in obory if o.get("rec") and o["pics"]), None)  # the recommended offer's product
    if not obory:
        warn.append("kratce: plán nemá nabídky s cenou, takže krátká verze nemá „Nabídka a ceník“")
    mista = [o for o in (model.get("mista") or {}).get("obory") or [] if o["mista"]]
    if not mista:
        warn.append("kratce: plán nemá místa, kde najdeš zákazníky, takže krátká verze nemá „Kde najdeš své zákazníky“")
    most = SLOVA[lang].get("mista", MISTA_MOST) if mista else next((b["text"] for b in model.get("penize") or [] if b["kind"] == "most"), None)
    steps = list(kroky(model["kroky"]) if model.get("kroky") else KROKY)
    steps = kroky_sk(steps) if lang == "sk" else steps
    return cisto({"jazyk": lang, "souhrn": souhrn(z, lang) if z else None,
                  "mapa": {"pole": z["pole"], "hlavni": hlavni} if z else None, "cover": cover,
                  "zpusoby": z, "obory": obory, "cesta": cesta(steps, way),
                  "nastroje": kratce_fakta.nastroje(model, lang, way),
                  "dotazy": kratce_fakta.faq(model, lang, way), "zaver": kratce_fakta.zaver(lang),
                  "mista": mista, "most": {"text": most} if most else None, "varovani": warn})
