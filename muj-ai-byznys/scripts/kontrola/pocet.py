"""The count behind penize.py (plan 2026-12-02 §7 I2–I6): the 1 default rate table, the word lists, the number
helpers, the input rows of „Z čeho počítám“ and the month-by-month count. penize.py is the door; import from it."""
import math
import re
from fractions import Fraction

from cteni import MENA, MONEY, NUM

BLOK = "Z čeho počítám"
HORIZONT = 36  # months counted before a goal counts as out of reach
RADKU = 12  # month rows the plan shows at most
KDY = "Kdy cíl vyjde"
PLATI = ("firmy", "lidé", "platforma")
MESICNE = ("služba měsíčně", "členství měsíčně")
ZA_CO = MESICNE + ("zakázka 1×", "produkt 1×", "provize za prodej", "sazba platformy za kus")
PRACE = ("služba měsíčně", "zakázka 1×")  # work per unit: the hours cap applies
KUDY = ("známí", "můj obsah", "tržiště", "veřejné poptávky")
# The 1 default rate table (odhad); klienti-nastroje.md §3 shows the same rows (test_kontrola_penize checks it).
SAZBY = {"1 platba z": {"známí": 30, "veřejné poptávky": 100, "můj obsah": 1000, "tržiště": 100},
         "Noví lidé za měsíc": {"známí": 20, "veřejné poptávky": 100, "tržiště": 100},
         "Lidé na startu": 20, "Zobrazení na 1 kus": 100, "Minuty na 1 oslovení": 10,
         "Zůstane průměrně": {"služba měsíčně": "6 měsíců", "členství měsíčně": "odchází 10 % měsíčně"}}
JEDNOTKA = {"známí": "lidí", "veřejné poptávky": "lidí", "můj obsah": "zobrazení", "tržiště": "návštěv"}
TVARY = {"služba měsíčně": ("klient", "klienti", "klientů"), "zakázka 1×": ("zakázka", "zakázky", "zakázek"),
         "produkt 1×": ("prodej", "prodeje", "prodejů"), "členství měsíčně": ("člen", "členové", "členů"),
         "provize za prodej": ("prodej", "prodeje", "prodejů"), "sazba platformy za kus": ("kus", "kusy", "kusů")}
MESICE = ("leden", "únor", "březen", "duben", "květen", "červen", "červenec", "srpen", "září", "říjen", "listopad",
          "prosinec")
MESICE_2 = ("ledna", "února", "března", "dubna", "května", "června", "července", "srpna", "září", "října", "listopadu",
            "prosince")
V_MESICI = ("lednu", "únoru", "březnu", "dubnu", "květnu", "červnu", "červenci", "srpnu", "září", "říjnu", "listopadu",
            "prosinci")  # after „v/ve“: „Cíl vyjde v únoru 2027“
MESICE_SK = ("január", "február", "marec", "apríl", "máj", "jún", "júl", "august", "september", "október", "november",
             "december")
ZNAK = {"EUR": "€", "GBP": "£", "USD": "$"}
LABEL = re.compile(r"Měsíc (\d+)(?:,? ([^\W\d_]+) (\d{4}))?$")
NUM_RE = re.compile(NUM)
VYSLEDEK = re.compile(r"(?:➜|=)\s*((?:%s) ?(?:%s))(?!\w)" % (NUM, MENA))  # a month's result: the amount after ➜ or =
CONTENT_WORK = re.compile(r"zveřejn|natoč|video|příspěv|článek|post", re.I)


def tabulka():
    """[(co, hodnota)]: the default rate rows as klienti-nastroje.md §3 shows them."""
    out = [("1 platba z, cesta %s" % k, "%s %s" % (_f(v), JEDNOTKA[k])) for k, v in SAZBY["1 platba z"].items()]
    out += [("Noví lidé za měsíc, cesta %s" % k, "%s %s" % (_f(v), JEDNOTKA[k]))
            for k, v in SAZBY["Noví lidé za měsíc"].items()]
    out += [("Lidé na startu, když počet chybí", "%d lidí" % SAZBY["Lidé na startu"]),
            ("Zobrazení na 1 kus, cesta můj obsah", "%d zobrazení" % SAZBY["Zobrazení na 1 kus"]),
            ("Minuty na 1 oslovení", "%d minut" % SAZBY["Minuty na 1 oslovení"])]
    out += [("Zůstane průměrně, %s" % k, v) for k, v in SAZBY["Zůstane průměrně"].items()]
    return out + [("Zůstane průměrně, %s" % ", ".join(k for k in ZA_CO if k not in MESICNE and "platformy" not in k),
                   "1×")]


def najdriv(mena):
    """The 1 cost-row rule (sekce-dokumentu.md Výdaje, vyzkum.md Měny): the total first, foreign prices after it."""
    return "nejdřív součet v %s, cizí ceny až za ním i s „(asi … %s)“" % (mena, mena)


def _cislo(s):
    m = NUM_RE.search(s or "")
    return Fraction(m.group(0).replace(" ", "").replace(",", ".")) if m else None


def _castka(s):
    m = MONEY.search(s or "")
    if not m:
        return None, None
    return Fraction(m.group(1).replace(" ", "").replace(",", ".")), ZNAK.get(m.group(2), m.group(2))


def cil_startu(lines):
    """The „Můj start“ row with the monthly goal, however its label ends („?**“, „?:**“), else the 90-day row; "" = none."""
    rx = (r"\*\*(?:Kolik chceš měsíčně vydělávat|Koľko chceš mesačne zarábať)", r"\*\*(?:Čeho|Čo) chceš")
    return next((x for r in rx for x in lines if re.search(r, x) and _castka(x)[0]), "")


def f(x):
    """A number as the plan writes it: thousands with a space, at most 2 decimals with a comma, no trailing zeros."""
    x = Fraction(repr(x)) if isinstance(x, float) else Fraction(x)
    whole, cents = divmod(math.floor(abs(x) * 100 + Fraction(1, 2)), 100)
    s = "{:,}".format(whole).replace(",", " ") + ("," + ("%02d" % cents).rstrip("0") if cents else "")
    return ("-" if x < 0 and (whole or cents) else "") + s


_f = f


def _json(x):
    return int(x) if Fraction(x).denominator == 1 else float(x)


def _tvar(n, tvary):
    return tvary[0] if n == 1 else tvary[1] if 2 <= n <= 4 else tvary[2]



def _vstupy(p, rows, at):
    """({inputs}, [(line index, oprava)]): every row read once, each wrong row named with what it should hold."""
    err, v = [], {}

    def need(lab, what):
        if lab not in rows:
            err.append((at, "Do bloku „%s“ přidej řádek „- **%s:** %s“." % (BLOK, lab, what)))
            return None, None
        return rows[lab]

    j, druh = need("Druh výdělku", "<kdo platí> · <za co> · <kudy přijdou>")
    if druh is not None:
        parts = [x.strip().rstrip(".") for x in druh.split("·")]
        if len(parts) != 3 or parts[0] not in PLATI or parts[1] not in ZA_CO or parts[2] not in KUDY:
            err.append((j, "„Druh výdělku“ piš jako „<kdo> · <za co> · <kudy>“: kdo z %s, za co z %s, kudy z %s."
                        % tuple(" | ".join(x) for x in (PLATI, ZA_CO, KUDY))))
        else:
            v["plati"], v["za_co"], v["kudy"] = parts
    j, cena = need("Cena po poplatcích", "<částka> <měna> za měsíc | za kus")
    if cena is not None:
        v["cena"], v["mena_ceny"] = _castka(cena)
        if not v["cena"] or v["cena"] <= 0:
            err.append((j, "Podíl bez známé částky za kus do cíle nepočítej: cíl nese placená část s cenou nad 0, "
                        "podíl zůstane v „Jak mi budou platit“ jako „navíc, do cíle nepočítám“."))
        elif v.get("za_co") in MESICNE and "za měsíc" not in cena:
            err.append((j, "„%s“ platí měsíčně: cenu piš „<částka> za měsíc“." % v["za_co"]))
    j, hod = need("Hodiny týdně", "<N>, měsíčně <4 × N>")
    if hod is not None:
        v["hodiny"] = _cislo(hod)
        if not v["hodiny"] or v["hodiny"] <= 0:
            err.append((j, "„Hodiny týdně“ potřebují číslo nad 0."))
    if v.get("kudy") == "můj obsah":
        j, x = need("Kusy obsahu týdně", "<N>")
        v["Kusy obsahu týdně"] = _cislo(x) if x is not None else None
        z = rows.get("Zobrazení na 1 kus")
        v["Zobrazení na 1 kus"] = _cislo(z[1]) if z else Fraction(SAZBY["Zobrazení na 1 kus"])
        for lab in ("Kusy obsahu týdně", "Zobrazení na 1 kus"):
            if lab in rows and not v[lab]:
                err.append((rows[lab][0], "Cesta „můj obsah“ potřebuje „%s“ nad 0, jinak zobrazení nikdo neuvidí: "
                            "dej číslo, nebo vyber jinou cestu." % lab))
    for lab in ("Nastavení", "Výdaje na start", "Výdaje měsíčně"):
        j, x = rows.get(lab, (at, ""))
        v[lab], m = _castka(x)
        cil = v.get("mena_ceny")  # penize holds the price in the goal's currency
        if v[lab] and cil and m != cil:
            raw = MONEY.search(x).group(0)
            err.append((j, "„%s“ začíná částkou %s, ale počítám v %s: piš %s, například „- **%s:** <součet> %s (<co> %s, "
                        "asi … %s)“." % (lab, raw, cil, najdriv(cil), lab, cil, raw, cil)))
        v[lab] = v[lab] or Fraction(0)
    for lab, default in (("Lidé na startu", SAZBY["Lidé na startu"]),
                         ("Noví lidé za měsíc", SAZBY["Noví lidé za měsíc"].get(v.get("kudy"), 0)),
                         ("1 platba z", SAZBY["1 platba z"].get(v.get("kudy"), 100))):
        x = _cislo(rows[lab][1]) if lab in rows else None
        v[lab] = x if x is not None else Fraction(default)
    if not v["1 platba z"]:
        err.append((rows["1 platba z"][0], "„1 platba z“ potřebuje číslo nad 0."))
    k = rows.get("Hodiny na 1 kus", (None, ""))[1]
    nast, mes = re.search(r"nastaven\w* (%s)" % NUM, k), re.search(r"měsíčně (%s)" % NUM, k)
    v["h_nastaveni"] = _cislo(nast.group(1)) if nast else Fraction(0)
    v["h_mesicne"] = _cislo(mes.group(1)) if mes else (_cislo(k) or Fraction(0)) if not nast else Fraction(0)
    z = rows.get("Zůstane průměrně", (None, SAZBY["Zůstane průměrně"].get(v.get("za_co"), "1×")))[1]
    pct = re.search(r"odchází (%s) ?%%" % NUM, z)
    v["odchazi"] = _cislo(pct.group(1)) if pct else None
    v["zustane"] = None if pct or v.get("za_co") not in MESICNE or "1×" in z else _cislo(z)
    if v.get("za_co") in MESICNE and not pct and not v["zustane"]:
        err.append((rows.get("Zůstane průměrně", (at,))[0], "„Zůstane průměrně“ piš „<N> měsíců (odhad)“ nebo "
                    "„odchází <N> % měsíčně“."))
    return v, err



def _pocet(v, start):
    """The count over HORIZONT months: [{n, mesic, rok, novi, aktivni, prijem, vydaje, lide, opakovane, ocekavano}].
    opakovane = the monthly amount a goal is judged by: the fees of a monthly way, the 3-month average of a 1× way.
    A monthly way with a setup fee books the setup in the sale month and the fee from the next month."""
    H, mesicne, pracne = v["hodiny"] * 4, v["za_co"] in MESICNE, v["za_co"] in PRACE
    setup = int(mesicne and v["Nastavení"] > 0)
    left, cum, stock, new_hist, out = v["Lidé na startu"], Fraction(0), 0, [], []
    for n in range(1, HORIZONT + 1):
        if not mesicne:
            carried = 0
        elif v["odchazi"] is not None:
            carried = math.floor(stock * (100 - v["odchazi"]) / 100)
        else:
            carried = sum(new_hist[max(0, n - int(v["zustane"]) - setup):])
        hunt = H / 2 if carried == 0 else H / 3
        if v["kudy"] == "tržiště":
            reach = int(v["Noví lidé za měsíc"])
        else:
            content = v["Kusy obsahu týdně"] * 4 if v["kudy"] == "můj obsah" else 0
            msgs = max(0, math.floor((hunt - content * v["h_mesicne"]) * 60 / SAZBY["Minuty na 1 oslovení"]))
            known = min(msgs, int(left + v["Noví lidé za měsíc"]))
            left -= min(known, left)
            reach = known + (int(content * v["Zobrazení na 1 kus"]) if content else 0)
        prev, cum = cum, cum + Fraction(reach) / v["1 platba z"]
        new = math.floor(cum) - math.floor(prev)
        per = v["h_nastaveni"] + v["h_mesicne"]
        if pracne and per > 0:  # capped buyers are lost; cum keeps them so they never come back
            new = min(new, max(0, math.floor((H - hunt - carried * (v["h_mesicne"] if mesicne else 0)) / per)))
        new_hist.append(new)
        stock = carried + new
        active = stock if mesicne else new
        regular = (carried if setup else active) * v["cena"]
        prijem = regular + (new * v["Nastavení"] if mesicne else 0)
        if not mesicne:
            regular = (prijem + sum(x["prijem"] for x in out[-2:])) / 3
            regular = Fraction(math.floor(regular)) if regular >= 100 else regular  # never „593,33 Kč“, rounded down
        y, m = divmod(start[1] - 1 + n - 1, 12)
        out.append({"n": n, "mesic": m + 1, "rok": start[0] + y, "novi": new, "aktivni": active,
                    "prijem": prijem, "opakovane": regular,
                    "vydaje": v["Výdaje měsíčně"] + (v["Výdaje na start"] if n == 1 else 0), "lide": reach,
                    "ocekavano": cum})
    return out
