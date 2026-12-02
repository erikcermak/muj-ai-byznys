"""The short version's slots (kratce.html, owner-approved look V8 Časopis v3, plan 2026-12-02 kratka-verze rulings 1–20):
everything the short page shows, read from the full report's page model only.

build(model, obrazky) -> dict; `model` is prehled.build's page model of the same plan (hosted: already unlinked), so the
short page never reads the plan again (CR-5). The renderer (kratce_html.py) only lays the slots out. Invariants:
- every number comes from the plan text or the calculator: the steady amount is penize()'s `stala`, the money in the
  pocket per month is the chart's own (graf.popis), so the list, the chart and the cover say 1 thing; a slot without
  its data is None plus 1 warning, never a guess;
- no calendar date anywhere: months only as „N. měsíc“ (ruling 7), 1 roadmap of 5 fixed steps (rulings 7, 9).
"""
import re

from . import graf, pole
from .dlazdice import v_mesici, veta_cile
from .html import esc, pictures
from .verze import kontrola

kontrola()
from penize import f  # noqa: E402  the calculator's one number formatter
from pocet import MESICNE  # noqa: E402  who pays every month, the calculator list

GALERIE = 5  # the pictures of „Příklady reklam“ (V8 v3: 1 large + 4)
KROKY = ("Přidáš se do komunity AI Tvůrci.", "Naučíš se pracovat s Claudem.", "Vytvoříš s Claudem první ukázku pro klienty.",
         "Oslovíš prvního klienta pomocí AI.", "Začneš vydělávat.")
KAPSA = re.compile(r"Po (\d+)\. měsíci (?:jsi (.+?) v mínusu|máš v kapse (.+?)|jsi na nule)\.")


def _forma(n, tvary):
    return tvary[0 if n == 1 else 1 if 2 <= n <= 4 else 2]


def _budou(n):
    """„Bude ti platit 1 klient / 5 klientů“, „Budou ti platit 3 klienti“: the verb follows the Czech count."""
    return _forma(n, ("Bude", "Budou", "Bude"))


def _plati(n, tvary, mesicne):
    """„Budou ti platit 3 klienti.“ for monthly payers, „Budeš mít 2 zakázky.“ for the rest: a plan, never a fact yet."""
    if mesicne:
        return "%s ti platit %d %s." % (_budou(n), n, _forma(n, tvary))
    return "Budeš mít %d %s." % (n, _forma(n, tvary))


def _block(model, kind):
    return next((b for b in model.get("penize") or [] if b["kind"] == kind), None)


def penize(b):
    """(money slots or None, warnings) from the model's money block (vydelek.bloky): cover result, month list, costs."""
    if b is None:
        return None, ["kratce: plán nemá spočitatelný blok „Z čeho počítám“, takže krátká verze nemá „Kolik a kdy“"]
    d = b["d"]
    g = graf.graf(d)
    if g is None:
        return None, ["kratce: kalkulačka nedala žádný měsíc, takže krátká verze nemá „Kolik a kdy“"]
    mena, tvary, goal = d["mena"], d["kus_tvary"], d["mesic_cile"]
    monthly = d["druh"]["za_co"] in MESICNE
    pocket = {}
    for m in KAPSA.finditer(g.popis):  # the chart's own sentences: 1 number per month for the list and the chart
        pocket.setdefault(int(m[1]), (m[2], m[3]))
    mesice, minus = [], False
    for r in d["mesice"]:
        dn, up = pocket.get(r["n"], (None, None))
        text = _plati(r["aktivni"], tvary, monthly) if r["aktivni"] else "Ještě ti nikdo nebude platit."
        text += " Jsi %s v mínusu." % dn if dn else " V kapse máš %s." % up if up else " Jsi na nule."
        text += " Peníze se ti vrátí." if minus and not dn else ""
        hit = bool(goal) and r["n"] == goal["n"]
        mesice.append({"n": r["n"], "text": text + (" Tím splníš svůj cíl." if hit else ""), "hit": hit, "dn": bool(dn)})
        minus = bool(dn)
    s = d["stala"]
    row = next((r for r in d["mesice"] if s and r["n"] == s["n"]), None)
    vydaje = d["vstupy"].get("Výdaje měsíčně") or 0
    fee = row["aktivni"] - (row["novi"] if monthly and d["vstupy"].get("Nastavení") else 0) if row else None  # F1: a new client pays setup first
    warn = [] if vydaje else ["kratce: plán má měsíční výdaje 0, ale Claude Pro stojí každý měsíc (ruling 4), "
                              "takže krátká verze výdaje neukáže"]
    return {"kdy": v_mesici(s["n"]) if s else None, "stala": f(s["castka"]) if s else None, "mena": mena,
            "kolik": fee, "kus": _forma(fee, tvary) if row else None,
            "mesicne": monthly, "cil": veta_cile(d) or None, "mesice": mesice,
            "prvni": v_mesici(d["prvni_penize"]["n"]) if d["prvni_penize"] else None,
            "vydaje": "%s %s" % (f(vydaje), mena) if vydaje else None, "claude": "Claude Pro" in b["kapsa"],
            "g5": b["veta"], "kapsa": b["kapsa"], "graf": g}, warn


def _start(z, offer, money, d, ai):
    """The recommended start: the main way, the recommended offer, its criteria, what AI makes, hours, costs, AI time."""
    rows = {r["n"]: r for r in (z or {}).get("radky") or []}
    way = rows.get((z or {}).get("hlavni"))
    sk = (way or {}).get("skupina")
    crit = pole.kriteria(way, (money or {}).get("prvni")) if way else []
    if offer and offer.get("price"):  # the offer's own price wins over the way's example price
        crit = [("Cena", esc(offer["price"]))] + [c for c in crit if c[0] != "Cena"]
    makes = [(k, (way or {}).get(x)) for k, x in (("Hotová věc pro klienta", "hotova_vec"), ("Co udělá AI", "ai"),
                                                  ("Čím to uděláš", "cim"))]
    hodiny = d["hodiny_tydne"] if d else None
    usetri = "Za měsíc ti AI ušetří asi %s h." % f(ai["usetri"]) if ai and ai.get("usetri") else None
    return {"n": way["n"] if way else None, "nazev": way["nazev"] if way else None, "proc": (way or {}).get("proc"),
            "pole": pole.NAME.get(sk), "hned": sk == "zacni", "offer": offer, "crit": crit,
            "makes": [(k, v) for k, v in makes if v], "cas": "%s h týdně" % f(hodiny) if hodiny else None,
            "vydaje": (money or {}).get("vydaje"), "claude": (money or {}).get("claude"), "usetri": usetri}


def titulka(money, hlavni):
    """The cover's result box {when, big, goal}: the steady monthly amount and when; None without one."""
    if not money or not money["stala"]:
        return None
    start = "Když začneš možností %d" % hlavni if hlavni else "Když začneš doporučenou nabídkou"
    n = money["kolik"]
    plati = "Tehdy ti %s každý měsíc platit %d %s." % (_budou(n).lower(), n, money["kus"]) if money["mesicne"] and n else ""
    cil = money["cil"] or ""  # dlazdice's own sentence, so the private-data check knows it as code-written (CR-1)
    return {"when": "%s, můžeš mít %s" % (start, money["kdy"]), "big": "%s %s" % (money["stala"], money["mena"]),
            "goal": " ".join(x for x in (plati, cil) if x)}


def souhrn(z):
    """The cover sentence (V8 v3 :593, owner ruling 1): how many ways and their order, never the plan's dated sentence."""
    n = sum(len(v or []) for v in z["pole"].values())
    return "Máš %d %s, jak s AI vydělávat, %s od toho, s čím začneš hned, po větší výdělek později." % (
        n, _forma(n, ("možnost", "možnosti", "možností")), _forma(n, ("seřazenou", "seřazené", "seřazených")))


def build(model, obrazky):
    """The short page's slots of 1 plan, plus `varovani` (1 line per slot left out)."""
    warn = []
    offers = model["hero"].get("offers") or []
    rec = next((o for o in offers if o["rec"]), offers[0] if offers else None)
    letter = (model.get("rec") or (rec or {}).get("letter") or "").lower()
    pics = pictures(obrazky, letter) if obrazky and letter else []
    if not pics:
        warn.append("kratce: doporučená nabídka nemá obrázky, takže krátká verze nemá „Příklady reklam“")
    vb = _block(model, "vydelek")
    money, w = penize(vb)
    warn += w
    card = next((s for s in model["sections"] if s["id"] == "zpusoby"), {})
    z = next((b["z"] for b in card.get("body") or [] if b["kind"] == "pole"), None)
    if not z or not z.get("radky"):
        warn.append("kratce: plán nemá způsoby K01-P07, takže krátká verze nemá 10 možností, mapu ani větu na titulce")
        z = None
    others = []
    for o in offers:
        if o is not rec:
            p = pictures(obrazky, o["letter"].lower()) if obrazky else []
            others.append({**o, "pic": p[0] if p else None})
    cover = model["hero"].get("pic") or (pics[0] if pics else None)  # the full report's own cover picture first
    start = _start(z, rec, money, vb and vb["d"], _block(model, "ai"))
    start["plati"] = next((r["text"] for b in card.get("body") or [] if b["kind"] == "rows" for r in b["rows"]
                           if r["label"] == "Jak mi budou platit"), None)  # ARCH-14: how the money comes
    if not start["cas"]:
        warn.append("kratce: plán nemá hodiny týdně, takže „Tvůj start“ nemá čas na byznys")
    band = next((s for s in model["sections"] if s.get("kind") == "band"), None)
    if band is None:
        warn.append("kratce: plán nemá text komunity, takže pás komunity ukáže jen tlačítka")
    most = _block(model, "most")
    return {"souhrn": souhrn(z) if z else None, "hlavni": (z or {}).get("hlavni"),
            "titulka": titulka(money, (z or {}).get("hlavni")), "cover": cover,
            "galerie": [x for x in pics if not cover or x["file"] != cover["file"]][:GALERIE], "penize": money, "start": start,
            "zpusoby": z, "obory": others, "kroky": list(KROKY), "ukazka": dict(start["makes"]).get("Hotová věc pro klienta"),
            "most": {"text": most["text"], "cta": most["cta"]} if most else None,
            "komunita": {"title_md": band["title_md"], "cta": band["cta"]} if band else None, "varovani": warn}
