"""Plan ➜ offer of brief v2 (obrazky.py --z-planu): every name and amount read from the plan word for word,
a ✍ mark() wherever the plan is silent or its text breaks the image rules. Never raises on a broken plan.
"""
import math, re
from decimal import ROUND_HALF_UP, Decimal

from obrazky_nabidka import FREE, GUARANTEE
from obrazky_texty import MONEY, amount, check, norm

MARK = "✍ DOPLŇ"
WORDS = {"cs": {"year": "za 1. rok", "more": "Dostanete %s víc, než zaplatíte"},
         "sk": {"year": "za 1. rok", "more": "Dostanete %s viac, ako zaplatíte"}}
_HEAD = re.compile(r"^(#{2,4}) (.*)$", re.M)
_OFFER = re.compile(r"^(?:Obor|Odbor|Odvetvie) (\w)\b,? ?(.*)$")
_PRICE = re.compile(r"^💰 (\w)\b,? ?(.*)$")
_QUOTED = re.compile(r"„([^“]+)“")
_PAREN = re.compile(r"\([^()]*\)")
_TIMES_MORE = re.compile(r"(\d+(?:,\d+)?) ?(krát|×) (?:víc|více|viac)")


def mark(what):
    """A field the plan does not hold: the model writes it; the brief check refuses the brief until it is gone."""
    return "%s: %s" % (MARK, what)


def _shown(v, lang, what):
    """Plan text the image may show as is; text the image rules refuse (a brand, a dash) goes back to the model."""
    err = []
    check("x", v, lang, "cs", err)
    return v if not err or MARK in v else mark("%s „%s“ přepiš: %s" % (what, v, err[0].split(": ", 1)[1]))


def plan_language(text):
    """The plan's own labels decide; letters only when it has none (a Slovak quote must not flip a Czech plan)."""
    sk, cs = (len(re.findall(r, text)) for r in (r"Moje ponuky|Tvoja cena|Odbor [A-C]\b", r"Moje nabídky|Tvoje cena|Obor [A-C]\b"))
    return "sk" if sk > cs or (sk == cs and len(re.findall(r"[äôľĺŕ]", text)) > len(re.findall(r"[ěřů]", text))) else "cs"


def _sections(text):
    """[(level, title, body)] of every heading; body runs to the next heading of the same or a higher level."""
    hs = list(_HEAD.finditer(text))
    out = []
    for i, m in enumerate(hs):
        lvl = len(m.group(1))
        end = next((h.start() for h in hs[i + 1:] if len(h.group(1)) <= lvl), len(text))
        out.append((lvl, m.group(2).strip(), text[m.end():end]))
    return out


def _offer_heads(text):
    """{letter: (name, body)} of the „Moje nabídky“ headings, a later version of a letter winning."""
    found = {}
    for lvl, title, body in _sections(text):
        if not title.rstrip().endswith(("Moje nabídky", "Moje ponuky")):
            continue
        for _, sub, sbody in _sections(body):
            m = _OFFER.match(sub)
            if m:
                q = _QUOTED.findall(m.group(2))
                found[m.group(1).upper()] = (q[-1] if q else m.group(2).rpartition(": ")[2] or None, sbody)
    return found


def _price_heads(text):
    found = {}
    for _, title, body in _sections(text):
        m = _PRICE.match(title)
        if m:
            q = _QUOTED.findall(m.group(2))
            found[m.group(1).upper()] = (q[-1] if q else None, body)
    return found


def plan_letters(text):
    """Offer letters in plan order: its „Moje nabídky“ headings, else its 💰 price headings."""
    return list(_offer_heads(text)) or list(_price_heads(text))


def _table(body):
    """{row label: ⭐ cell} of the first table in body; {} when there is none or it has no ⭐ column."""
    block = re.search(r"(?:^[ \t]*\|.*\n?)+", body, re.M)
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in block.group(0).splitlines()] if block else []
    star = next((i for i, c in enumerate(rows[0]) if "⭐" in c), None) if rows else None
    if star is None:
        return {}
    return {re.sub(r"[*~]", "", r[0]).strip().lower(): re.sub(r"~~|\*\*", "", r[star]).strip()
            for r in rows[1:] if len(r) > star and not set(r[0]) <= set("-: ")}


def _cell(table, *stems):
    return next((v for k, v in table.items() if k.startswith(stems)), "")


def _door():
    from rychly_cena import SLOVA, casti  # lazy: kontrola/ pulls in socket, the free SVG run must not
    return SLOVA, casti


def labelled(once, month, lang, kus=False):
    """(price, price_monthly): the plan's amounts + rychly_cena.casti words, both parts named (owner 2026-12-04)."""
    _, casti = _door()
    words = [w for _, w in casti(1 if once else 0, 1 if month else 0, "", lang, kus)]
    parts = ["%s %s" % (t, w) for t, w in zip([t for t in (once, month) if t], words)]
    return parts[0], parts[1] if len(parts) > 1 else None


def price_lines(o, lang):
    """[„2 990 € jednorázově za nastavení“, „a 390 € měsíčně za údržbu“]: the badge and 💰 line."""
    return [o["price"]] + (["%s %s" % (_door()[0][lang]["a"], o["price_monthly"])] if o.get("price_monthly") else [])


def _first(s):
    t = MONEY.findall(norm(s or ""))
    return t[0] if t else None


def _service(body):
    """(part names, bonus names) quoted on the plan's „Služba“ line."""
    line = next((ln for ln in body.splitlines() if re.search(r"Služba:|Služba\*\*", ln)), "")
    bonus = re.findall(r"[Bb]onus\w*(?: zdarma)? „([^“]+)“", line)
    span = re.search(r"(?:části|časti)[^:]*:([^.]*)", line)
    method = set(re.findall(r"(?:způsobu|spôsobu) „([^“]+)“", line))
    parts = [q for q in _QUOTED.findall(span.group(1) if span else line) if q not in bonus and q not in method]
    return parts, bonus


_IN_PAREN = re.compile(r"(“)\s*\((%s)[,;:]?\s*" % MONEY.pattern, MONEY.flags)


def _parts(cell, service):
    """[[label, money, estimate, bonus]]: every amount outside brackets closes 1 part of the ⭐ „Co v něm je“ cell; its
    name is the quoted name before it, else the „Služba“ line's name at that place, else the words before it."""
    text, out, start = norm(cell), [], 0
    every = bool(re.search(r"\((?:všechno|všetko|vše)[^)]*odhad", text))
    spans = [m.span() for m in _PAREN.finditer(text)]
    hits = [m for m in MONEY.finditer(text) if not any(a <= m.start() < b for a, b in spans)]
    if not hits and (bare := _IN_PAREN.sub(r"\1 \2 (", text)) != text:  # „Část“ (600 Kč, odhad: …), K3 2026-12-02
        return _parts(bare, service)
    for n, m in enumerate(hits):
        seg = _PAREN.sub("", text[start:m.start()]).rsplit(". ", 1)[-1]
        tail = text[m.end():hits[n + 1].start() if n + 1 < len(hits) else len(text)]
        q = _QUOTED.findall(seg)
        label = q[-1] if q else re.sub(r"^[\s,;]*(?:a |🎁 ?)?|\b(?:bonus|hodnota|asi)\b|[\s,;:]+$", "", seg).strip(" ,;:")
        est = every or bool(re.search(r"\basi\s*$", seg)) or "odhad" in "".join(_PAREN.findall(tail.split("„")[0]))
        out.append([label, m.group(0), est, bool(re.search(r"\bbonus", seg, re.I)), bool(q)])
        start = m.end()
    items = [p for p in out if not p[3]]
    if len(items) == len(service[0]):
        for p, name in zip(items, service[0]):
            p[0] = p[0] if p[4] else name
    return [p[:4] for p in out]


def _times(q, said):
    """The plan's own „N krát“ when value ÷ price is ≥ 2× and N agrees with it (the check in _multiplier), else ✍."""
    if q < 2:
        return None
    m = _TIMES_MORE.search(norm(said or ""))
    n = Decimal(m.group(1).replace(",", ".")) if m else None
    if n is not None and (n in (Decimal(math.floor(q)), q.quantize(Decimal(1), ROUND_HALF_UP)) or abs(n - q) <= Decimal("0.05")):
        return m.group(1) + ("krát" if m.group(2) == "krát" else "×")
    return False


def offer_from_plan(text, letter, lang=None):
    """`offer` of brief v2 for 1 offer letter, from the plan text: name from „Moje nabídky“, parts, values, total, price
    and limit from its 💰 section (⭐ column), word for word. Never raises; a part the plan lacks is a ✍ mark()."""
    lang, letter = lang or plan_language(text), letter.upper()
    w, monthly_word = WORDS[lang], _door()[0][lang]["mesicne"]
    name, body = _offer_heads(text).get(letter, (None, ""))
    pname, pbody = _price_heads(text).get(letter, (None, ""))
    table, service = _table(pbody), _service(body)
    parts = _parts(_cell(table, "co v něm", "čo v ňom", "co v nem"), service)
    total = _first(_cell(table, "hodnota celk"))
    sums = [amount(p[1])[0] or 0 for p in parts]
    monthly = bool(total and parts and sum(sums) != amount(total)[0] and sum(sums) * 12 == amount(total)[0])
    if total and parts and sum(sums) * (12 if monthly else 1) != amount(total)[0]:
        total = mark("součet částí v ceníku nesedí s hodnotou celkem %s, oprav plán, nebo dej null a části „v ceně“" % total)
    row = lambda p: {"label": _shown(p[0], lang, "název části") if p[0] else mark("název části z ceníku"), "value": (
        p[1] + (" " + monthly_word if monthly else "") + (" (odhad)" if p[2] else "")) if total else "v ceně"}
    items = [row(p) for p in parts if not p[3]] or [{"label": n, "value": mark("hodnota z ceníku, nebo „v ceně“")}
                                                     for n in service[0]]
    bonuses = [row(p) for p in parts if p[3]] or [{"label": n, "value": mark("hodnota z ceníku, nebo „v ceně“")}
                                                  for n in service[1]]
    kus = _first(_cell(table, "cena za kus"))
    once = kus or _first(_cell(table, "nastaven", "jednoráz", "jednoraz")) or _first(_cell(table, "cena"))
    month, year = _first(_cell(table, "měsíčn", "mesačn", "údržb")), _first(_cell(table, "za 1. rok"))
    free = once is None or not amount(once)[0]
    price, price_monthly = labelled(None if free else once, month, lang, bool(kus)) if month or not free else (None, None)
    once = FREE[lang] if once and free and not month else once  # nothing to pay is said in words, never „0 Kč“
    o = {"name": _shown(name or pname, lang, "název nabídky") if name or pname else mark("název 🏆 nabídky z „Moje nabídky“"),
         "items": items or [{"label": mark("část nabídky celou frází"), "value": mark("hodnota z ceníku, nebo „v ceně“")}],
         "bonuses": bonuses, "total": total,
         "price": price or once or mark("cena ⭐ Doporučeného z ceníku"),
         "price_monthly": price_monthly,
         "first_year": ("%s %s" % (w["year"], year) if year else mark("cena za 1. rok z ceníku")) if month else None}
    base = _first(o["first_year"] or "") or _first(o["price"])
    said = next((ln for ln in pbody.splitlines() if re.search(r"Tvoj[ea] cena:", ln)), "")
    n = _times(amount(total)[0] / amount(base)[0], said) if total and MARK not in total and base and amount(base)[0] else None
    o["multiplier"] = w["more"] % n if n else None if n is None else mark(
        "plán neříká, kolikrát víc kupující dostane: hodnota ÷ cena za 1. rok, třeba „%s“" % (w["more"] % "3×"))
    say = re.search(r"V[ěe]ta na [^:]*:\**\s*„(.+)“", pbody)
    when = next((s for s in re.split(r"(?<=[.!?])\s+", say.group(1)) if s.startswith(("Když", "Keď"))), "") if say else ""
    promise = re.search(r"(?:Nabídka a garance|Ponuka a garancia):\**\s*„([^“]+)“", pbody + body)
    when = when or (promise.group(1) if promise else "")
    cond = re.search(r"Platí, (?:když|keď)[^.]*\.", body)
    o["guarantee"] = mark("garance, která oslovuje kupujícího, začni „%s“; slib a podmínka z plánu: %s"
                          % (GUARANTEE[lang], " ".join(x for x in (when, cond.group(0) if cond else "") if x) or "část „Nabídka a garance“"))
    lim = re.search(r"(?:Omezení|Obmedzenie):\**\s*(.+)$", pbody, re.M)
    lim = lim.group(1).strip().strip("*").strip() if lim else ""
    lim = lim[1:-1] if lim.startswith("„") and lim.endswith("“") else lim
    o["scarcity"] = _shown(lim, lang, "omezení") if lim else mark("omezení ⏳ z plánu slovo od slova")
    return o


def marked(x, path=""):
    """[(path, text)] of every ✍ field still waiting for the model."""
    if isinstance(x, dict):
        return [p for k, v in x.items() for p in marked(v, "%s.%s" % (path, k) if path else str(k))]
    if isinstance(x, list):
        return [p for i, v in enumerate(x) for p in marked(v, "%s[%d]" % (path, i))]
    return [(path, x)] if isinstance(x, str) and MARK in x else []


def done(v):
    return v is not None and not marked(v)
