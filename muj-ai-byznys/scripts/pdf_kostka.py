"""„Můj AI byznys v kostce“: plan essentials on ≤ PAGES pages; main field, whole sentences, money never rewritten."""
import re
import sys

from pdf_kapitoly import CHAPTERS, DROP, FIELD, LEAD, OFFER, OFFERS

PAGES = 10
HERO, OFFER_H = (300, 190), 250
LETTER = re.compile(r"^(?:Obor\s+)?([A-Z])\s*[,:](?:\s|$)")
SHORTS = r"(?<!\w)(?:např|tzn|tj|cca|atd|apod|resp|tzv|popř|vč|č)$|(?:^|[:.]\s)\d\d?$"
NOTE = re.compile(r"^Zdroj:|Chybí, protože")  # notes for the writer, not essentials
OWN, NOT_OWN = re.compile(r"(?i)(?:doporučen|odporúčan)\w*:"), re.compile(r"(?i)ztráta|strata|chybí|jiní berou|iní berú")
NONE, SP = ([], []), [(" ", "", None)]


def norm(text):
    """„🗺️ Další kroky“ -> „další kroky“."""
    return " ".join("".join(c for c in str(text).lower() if c.isalnum() or c.isspace()).split())


KNOWN = {norm(n) for _, _, parts in CHAPTERS for names, _ in parts for n in names}


def _plain(runs):
    return "".join(t for t, _, _ in runs)


def _cut(runs, a, b):
    out, pos = [], 0
    for t, s, u in runs:
        lo, hi = max(a - pos, 0), min(b - pos, len(t))
        if lo < hi:
            out.append((t[lo:hi], s, u))
        pos += len(t)
    return out


def _spans(text):
    """Ends at „. “ + capital (? ! too); never inside „…“ or (…), after „např.“ or a list number."""
    spans, start, depth = [], 0, 0
    for i, c in enumerate(text):
        depth += (c in "„(") - (c in "“)" and depth > 0)
        end = c in ".?!" or (c == "“" and i and text[i - 1] in ".?!")
        if end and not depth and text[i + 1:i + 2] == " " and text[i + 2:i + 3].isupper() \
                and not (c == "." and re.search(SHORTS, text[:i], re.I)):
            spans.append((start, i + 1))
            start = i + 2
    return spans + [(start, len(text))] if start < len(text) else spans


def _money_at(runs):
    return [len(_plain(runs[:k])) for k, r in enumerate(runs) if "o" in (r[1] or "")]


def _body(runs, label=True):
    text = _plain(runs)
    a = text.find(":") + 1 if label else 0
    a += len(text[a:]) - len(text[a:].lstrip())
    return _cut(runs, a, len(text.rstrip()))


def _trim(runs, n, keep, seen):
    """Label + n sentences (0 = all) + prices if keep (1 = the 1st only); no notes or repeats."""
    text, money, out, paid = _plain(runs), _money_at(runs), [], False
    spans = _spans(text) or [(0, 0)]
    c = text.find(":") + 1
    c *= c <= spans[0][1]
    for k, (a, b) in enumerate([(c, spans[0][1])] + spans[1:]):
        s, has = _body(_cut(runs, a, b), False), any(a <= m < b for m in money)
        t = _plain(s)
        key = norm(re.sub(r"^[^:]{1,30}:", "", t))  # „Garance: x“ repeats „x“
        if ((has and not paid if money else not k) if keep == 1 else not n or k < n or keep and has) \
                and key and key not in seen and not NOTE.search(t):
            seen.add(key)
            out += SP * bool(out) + s
            paid |= has
    return out and _cut(runs, 0, c) + SP * bool(c) + out


def _sections(blocks):
    """{norm(name): ([(field letter, label, block)], [sub-headings])}; last copy wins."""
    found, end = {}, 0
    for i, b in enumerate(blocks):
        key = norm(_plain(b[2])) if b[0] == "h" and 2 <= b[1] <= 4 else None
        if i >= end and key in KNOWN:
            end = next((j for j in range(i + 1, len(blocks)) if blocks[j][0] == "h"
                        and (blocks[j][1] <= b[1] or norm(_plain(blocks[j][2])) in KNOWN)), len(blocks))
            found[key] = (_rows(blocks[i + 1:end]), [h for h in blocks[i + 1:end] if h[0] == "h"])
    return found


def _rows(blocks):
    rows, head, top = [], None, None
    for b in _flat(blocks):  # rows in „>“ cards too
        if b[0] == "h":
            m = LETTER.match(_plain(b[2]))
            head = top = m[1] if m else None
            continue
        text = _plain(b[-1])
        if b[0] == "p" and not (b[1] and "b" in b[1][0][1] and b[1][0][0].rstrip().endswith(":")):
            continue
        m = LETTER.match(text)
        if b[0] == "p" or b[1] == 0:
            top = m[1] if m else head
        colon = text.find(":")
        rows.append((top, norm(text[:colon]) if 0 < colon and "http" not in text[:colon] else "", b))
    return rows


def _flat(blocks):
    for b in blocks:
        yield from _flat(b[1]) if b[0] == "quote" else [b] if b[0] in "h p li" else []


def _hit(r, w, exact):
    if w == FIELD:
        return r[0] and r[2][0] == "li" and r[2][1] == 0 and (not exact or len(r[1]) == 1)
    return r[1] == w if exact else r[1].startswith(w + " ") or (r[0] and r[1].endswith(" " + w))


def _pick(rows, labels, main):
    """Main-field (or no-field) rows by label, exact before prefix, in document order."""
    rows = [r for r in rows if r[0] in (None, main)]
    if labels is None:  # numbered steps opening with a bold action, not a bold „Label:“
        return [("li", 0, b[2], b[3]) for _, _, b in rows if b[0] == "li" and b[2][0].isdigit() and b[3]
                and "b" in b[3][0][1] and not b[3][0][0].rstrip().endswith(":")]
    chosen = set()
    for w in map(norm, labels):
        for exact in (True, False):
            k = next((k for k, r in enumerate(rows) if k not in chosen and _hit(r, w, exact)), None)
            if k is not None:
                chosen.add(k)
                break
    return [rows[k][2] for k in sorted(chosen)]


def _unletter(b, labels):
    """„A, Kavárny, ceny: x“ -> „Ceny: x“, „A, Kavárny: x“ -> „X“."""
    t = _plain(b[-1])
    c = t.find(":")
    if not LETTER.match(t) or c < 0:
        return b
    a = t.rfind(",", 0, c) + 1
    runs = _body(_cut(b[-1], a if norm(t[a:c]) in map(norm, labels) else c + 1, len(t)), False)
    return b[:-1] + ([(runs[0][0][:1].upper() + runs[0][0][1:],) + runs[0][1:]] + runs[1:],) if runs else b


def _sentence(runs, test=lambda t, m: True):
    for a, b in _spans(_plain(runs)):
        if test(_plain(runs)[a:b], [m for m in _money_at(runs) if a <= m < b]):
            return _body(_cut(runs, a, b), False)


def _summary(found, main, stav):
    def row(names, label, test=None):
        got = [r[-1] for n in names.split("|") for r in _pick(found.get(n, NONE)[0], (label,), main)]
        return got and (_sentence(_body(got[0]), test) if test else _body(got[0]))
    price = _own_price(row("moje ceny", "ceny") or []) or _own_price(row("moje ceny", "Tvoje cena") or [])
    guard = row("moje nabídky", "Nabídka a garance", lambda t, m: re.search(r"zdarma|zadarmo|neplat|vrát", t))
    m = stav and re.search(r"Můj 1\. krok:\s*(.+?\.)(?=\s+Upraveno|\s*$)", _plain(stav))
    nxt = [r for k in ("další kroky", "ďalšie kroky") for r in _pick(found.get(k, NONE)[0], None, main)]
    step = m and _cut(stav, m.start(1), m.end(1)) or nxt and _sentence(nxt[0][-1]) or row("prvních 30 dní", "Pořadí", lambda *a: 1)
    way, field = row("jak budu vydělávat", "Způsob"), row("moje 3 obory", FIELD)
    pairs = (("Způsob", way), ("Komu", field), ("Nabídka", _offer_name(found, main)),
             ("Za kolik", price), ("Garance", guard), ("První krok", step))
    return [("li", 0, "•", [(lab + ": ", "b", None)] + val) for lab, val in pairs if val]


def _own_price(runs):
    """P21 „ceny“: its „Doporučený:“ sentence, else the first one with money unless that is a loss or rivals' price."""
    s = _sentence(runs, lambda t, m: m and OWN.match(t))
    if s:
        s = _body(s)
        return [(s[0][0][:1].upper() + s[0][0][1:],) + s[0][1:]] + s[1:]
    s = _sentence(runs, lambda t, m: m)
    return s and not NOT_OWN.match(_plain(s)) and s


def _offer_name(found, main):
    for key in map(norm, OFFERS):
        for b in found.get(key, NONE)[1]:
            q, m = re.search(r"„[^“]+“", _plain(b[2])), LETTER.match(_plain(b[2]))
            if q and (not m or m[1] == main):
                return [(q[0], "b", None)]


def _others(found, main):
    rows, out = found.get("moje 3 obory", NONE)[0], []
    for x in sorted({r[0] for r in rows if r[0] and r[0] != main}):
        field = _pick([r for r in rows if r[0] == x], (FIELD,), x)
        own = _pick([r for r in found.get("moje ceny", NONE)[0] if r[0] == x], ("ceny",), x)
        price = own and _own_price(_body(own[0][-1]))
        if field:
            runs = [(t, "b", u) for t, _, u in _unletter(field[0], ())[-1]]
            for extra in (_offer_name(found, x), price):
                runs += [(" · ", "", None)] + extra if extra else []
            out.append(("li", 0, "•", runs))
    return [("p", [("Další obory:", "b", None)])] + out if out else []


def _stav(blocks):
    runs = next((b[1] for b in blocks[::-1] if b[0] == "p" and _plain(b[1]).startswith("Stav:")), None)
    m = runs and re.search(r"Hlavní obor:\s*([A-Z]),", _plain(runs))
    return runs, m[1] if m else "A"


def _chapters(found, main):
    out = []
    for title, keep, parts in CHAPTERS:
        rows, used = [], None
        for names, labels in parts:
            key = next((norm(n) for n in names if norm(n) in found), None)
            if key:
                used = used or key
                rows += [r for r in (_unletter(b, labels or ()) for b in _pick(found[key][0], labels, main)) if r not in rows]
        if rows:
            out.append((title, keep, used, rows))
    return out


def _pictures(pictures):
    try:
        import pdf_images as pi
        out = {}
        for kind, pick in (("hero", pi.hero), ("offer", pi.offer)):
            got = pictures and pick(pictures)
            if got and all(got[1] != p[4] for p in out.values()):
                data, (w, h) = pi.jpeg(got[1])
                out[kind] = (data, w, h, str(got[0].get("caption") or ""), got[1])
        return out
    except (ImportError, OSError):  # no Pillow, bad file
        return {}


def _compose(summary, chapters, pics, pages, name, others, hero, offer, n, drop, one):
    out = [("lead", [(LEAD, "", None)])] + [("img",) + pics[k][:4] + (hero,) for k in pics if k == "hero"]
    if summary:
        out.append(("callout", "target", [("p", [("Co, komu a za kolik", "b", None)])] + summary))
    seen = set()
    for b in summary:  # page 1 counts as shown
        _trim(b[-1], 0, 0, seen)
    gone = [c[0] for c in chapters if c[1] == DROP][::-1][:drop]
    for title, keep, used, rows in sorted(chapters, key=lambda c: pages.get(c[2], 1e9)):  # drops keep CHAPTERS order
        rows = [b[:-1] + (r,) for b in rows if title not in gone for r in [_trim(b[-1], n, (2 - one) * (keep != DROP), seen)] if r]
        if rows or keep != DROP:
            out.append(("h", 3, [(title, "b", None)]))
            if pages.get(used):  # under the heading: never alone on a page
                out.append(("p", [("Víc v celém plánu, strana %d" % pages[used], "i", None)]))
            out += ([("p", name)] if keep == OFFER and name else []) + rows
            out += [("img",) + pics[k][:4] + (OFFER_H,) for k in pics if k == "offer" and offer and keep == OFFER]
            out += others if keep == OFFER else []
    return out


def build(blocks, pictures, pages, measure):
    """Blocks with measure(blocks) <= PAGES, else the shortest; never drops offer or price. None: no plan."""
    stav, main = _stav(blocks)
    found = _sections(blocks)
    fixed = (_summary(found, main, stav), _chapters(found, main), _pictures(pictures), pages, _offer_name(found, main), _others(found, main))
    if not fixed[0] and not fixed[1]:
        return None
    state = {"hero": HERO[0], "offer": True, "n": 0, "drop": 0, "one": False}
    steps = [{}, {"hero": HERO[1]}, {"offer": False}, {"n": 3}, {"n": 2}, {"n": 1}]
    out = got = None
    for step in steps + [{"drop": k + 1} for k, c in enumerate(c for c in fixed[1] if c[1] == DROP)] + [{"one": True}]:
        state.update(step)
        nxt = _compose(*fixed, **state)
        if nxt != out:
            out, got = nxt, measure(nxt)
            if got <= PAGES:
                return out
    print("Plán v kostce má %d stran, víc než %d." % (got, PAGES), file=sys.stderr)
    return out
