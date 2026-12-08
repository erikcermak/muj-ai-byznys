"""Rychlý rychly-nabidky: the repeats of the 3 offers written by code (plan 2026-12-02 G3). The model writes per obor
the 🏆 card, 1 short block `### 💰 A` (rows VSTUPY) and the places; `rozvin(rs, p)` makes the full 💰 block of it
(⭐ table, sums, guarantee, deposit, pitch) and the saved parts „Moje 3 obory“, „Moje nabídky“ and „Moje ceny“
from every short block. Texts are copied from the 🏆 card and the block, amounts are the model's or their sums. A 💰
block in the saved shape follows its own „Tvoje cena“ (rychly_cenik.srovnej), and so do its rows in „Moje ceny“. An
obor whose deadline the capacity code moved gets every repeat of its 💬 written again, also in a saved block sent back.
"""
import re

from cteni import SENTENCE_END
from pocet import _f
from radky import bez_vs, nadpis
from rychly_cena import cena
import rychly_kapacita_zapis
from rychly_cenik import _veta_kde, casti, cenik, pitch, srovnej, veta_cena, zkraceny
from rychly_karty import _tecka, _velke, hodnoty, sekce
from rychly_zapis import R
from tvary import KARTA

VSTUPY = ("Proč se hodí", "Jak ti zaplatí", "Za kolik to prodávají jiní", "Části", "Cena", "Omezení", "Hotová věc", "Dárek")
OBOR = re.compile(r"^(?:\S+[ \t]+)?Obor[ \t]+([A-Z]),[ \t]*(.+?)[ \t]*$")
CENIK = re.compile(r"^💰[ \t]+([A-Z])\b")
RADEK = re.compile(r"^>[ \t]*(?:[^\s*„\w]+[ \t]+)*\*\*(.+?):\*\*[ \t]*(.*)$")
ZDRAZENI = ("- **Zdražení:** Po 5 klientech s výsledky nejdřív přidám do nabídky víc a pak zvednu cenu jen novým klientům "
            "o 10 až 20 %.")
PLATBA = re.compile(r"plat|záloh|předem|polovin", re.I)


def _bez(s):
    """A sentence without its bold marks and outer quotes."""
    s = s.replace("**", "").strip()
    return s[1:-1].strip() if s.startswith("„") and s.endswith("“") and s.count("„") == 1 else s


def vyherci(rs):
    """{letter: {obor, nazev, src, rows: {label: (R, value)}, pitch}} of the first 🏆 card of each obor."""
    out, obor, cur = {}, None, None
    for r in rs:
        h = nadpis(r.line)
        if h:
            m, k = OBOR.match(h[1]), KARTA.match(r.line)
            obor, cur = (m.groups() if m and h[0] == 3 else obor), None
            if k and k["medaile"] == "🏆" and obor and k["pismeno"] not in out:
                cur = out[k["pismeno"]] = {"obor": obor[1], "nazev": k["nazev"], "src": r.src, "rows": {}}
            continue
        m = RADEK.match(r.line) if cur is not None else None
        if m:
            cur["rows"].setdefault(m.group(1).strip(), (r, m.group(2).strip()))
    return out


def _hodnota(v, label):
    return next((x for lab, (_, x) in v["rows"].items() if lab.startswith(label)), "")


def slova(v):
    """The card's texts the other parts repeat: veta (💬), problem and pitch (🔥), potrebuju (📌), platba (🧯)."""
    proc = _hodnota(v, "Proč to kupující chce")
    pitch = re.search(r"„(Přicházíte[^“]*)“", proc)
    problem = re.split(r"[^.]*řekneš:", proc)[0].strip()
    zbytek = SENTENCE_END.split(_hodnota(v, "Podmínka"))[1:]
    vety = SENTENCE_END.split(_hodnota(v, "Když to nevyjde"))
    return {"veta": _tecka(_bez(_hodnota(v, "Nabídka"))), "problem": _tecka(problem) if problem else "",
            "pitch": _tecka(pitch.group(1).strip()) if pitch else "", "potrebuju": " ".join(zbytek),
            "platba": next((x for x in vety[1:] if PLATBA.search(x)), "")}


def _vycet(x):
    return " a ".join([", ".join(x[:-1]), x[-1]] if len(x) > 1 else x)


def _ulozene(rs, vyh, bloky, p, hotove=()):
    """The 3 saved parts as R lines: (name, lines). An obor in `hotove` has only its saved 💰 block: the sample is its
    first part, and without a written gift the ladder starts with the offer."""
    _, mesto = p.row(p.part("Můj start"), "Odkud jsi")
    obory, nab, ceny = [R("- **Země a město:** %s" % mesto, 0)] if mesto else [], [], []
    for L, v in sorted(vyh.items()):
        s, src, b = slova(v), v["src"], bloky.get(L)
        rows = hodnoty(b) if b else {}
        get = lambda lab: rows[lab][1].strip() if lab in rows else ""  # noqa: E731
        at = lambda lab: b[rows[lab][0]].src if lab in rows else src  # noqa: E731
        obory += [R("- **%s:** %s" % (L, _velke(v["obor"])), src)] + [R("  - **%s:** %s" % (lab, x), q) for lab, x, q in (
            ("Co udělám", s["veta"], src), ("Proč se hodí", get("Proč se hodí"), at("Proč se hodí")),
            ("Problém", s["problem"], src)) if x]
        c, parts = cena(get("Cena")), [x for x in casti(b or []) if x]
        jm = ["„%s“" % x[0] for x in parts if not x[3]]
        bonus = next((x[0] for x in parts if x[3]), None)
        sluzba = " ".join(x for x in ("Kupující dostane tyto části: %s%s." % (_vycet(jm), ". Platí každý měsíc" if c and c["mesicne"]
                                                                  else "") if jm else "",
                                      "Bonus zdarma „%s“." % bonus if bonus else "", s["potrebuju"]) if x)
        vec, dar = get("Hotová věc"), re.sub(r"[ \t]*·[ \t]*zdarma\.?$", "", get("Dárek").rstrip("."))
        dar_n = dar.partition("·")[2].strip()
        vzor = vec.partition("·")[2].strip() or (jm[0].strip("„“") if L in hotove and jm else "")
        pak = ", spolupráce pak běží každý měsíc" if c and c["mesicne"] else ""
        nam = " ".join(x for lab, (_, x) in v["rows"].items() if lab.startswith("Námitk"))
        radky = (("Nabídka a garance", s["veta"], src), ("Problém číslo 1", s["problem"], src),
                 ("Služba", sluzba, at("Části")), ("Hotová věc", vec, at("Hotová věc")),
                 ("Ukázka hotové věci", "Vzor „%s“ udělám 1× pro celý obor." % vzor if vzor else "", at("Hotová věc")),
                 ("Obavy kupujících", nam, src),
                 ("Hodnocení 4 částí", _hodnota(v, "Proč vyhrála"), src),
                 ("Dárek", dar + " · zdarma" if dar_n else "", at("Dárek")),
                 ("Žebřík", "Nejdřív dám zdarma „%s“. Potom nabídnu „%s“%s." % (dar_n, v["nazev"], pak) if dar_n else
                  "Nabídnu „%s“%s." % (v["nazev"], pak) if L in hotove else "", at("Dárek")))
        nab += [R("#### Obor %s, %s: „%s“" % (L, v["obor"], v["nazev"]), src)]
        nab += [R("- **%s:** %s" % (lab, x), q) for lab, x, q in radky if x]
        zal = get("Záloha") or s["platba"] or _velke(get("Jak ti zaplatí"))
        head, kde = "- **%s, %s, " % (L, v["obor"]), _veta_kde(c)
        ceny += [R(x, at("Cena")) for x in (
            c and "%sceny:** %s" % (head, _ceny_text(c)),
            zal and "%száloha:** %s" % (head, zal), pitch(s, c) and "%s%s:** %s" % (head, kde[0].lower() + kde[1:],
                                                                                     pitch(s, c))) if x]
    return (("Moje 3 obory", obory), ("Moje nabídky", nab), ("Moje ceny", ceny + [R(ZDRAZENI, 0)]))


def _ceny_radku(rs, ceny):
    """„Moje ceny“ rows, and the monthly words of „Moje nabídky“, after the prices {letter: cena} of the 💰 blocks."""
    out, obor = [], None
    for r in rs:
        h = nadpis(r.line)
        m = OBOR.match(h[1]) if h else None
        obor = m.group(1) if m else None if h else obor
        row = re.match(r"^- \*\*([A-Z]), (.+), (ceny|věta na \w+(?: \w+)?):\*\* ", r.line)
        c, line = ceny.get(row.group(1) if row else obor), r.line
        if c and row and row.group(3) == "ceny":
            line = "- **%s, %s, ceny:** %s" % (row.group(1), row.group(2), _ceny_text(c))
        elif c and row:
            line = veta_cena(line, c)
        elif c and not c["mesicne"]:
            line = line.replace(" Platí každý měsíc.", "").replace(", spolupráce pak běží každý měsíc", "")
        out.append(R(line, r.src))
    return out


def _ceny_text(c):
    return "%s%s." % (c["text"], "" if c["kus"] else ", za 1. rok %s %s" % (_f(c["rok"]), c["mena"]))


def rozvin(rs, p, poznamky=None):
    """The R lines of rychly-nabidky as it is saved; see the module docblock. Capacity first (rychly_kapacita_zapis.prepis), so
    every repeat copies its „Omezení“ and deadline; its note lines go to `poznamky`."""
    rs, notes, moved = rychly_kapacita_zapis.prepis(rs, p)
    if poznamky is not None:
        poznamky.extend(notes)
    vyh = vyherci(rs)
    heads = [i for i, r in enumerate(rs) if nadpis(r.line) and nadpis(r.line)[0] <= 3]
    out, bloky, ceny, hotove = rs[:heads[0]] if heads else list(rs), {}, {}, {}
    for a, b in zip(heads, heads[1:] + [len(rs)]):
        m = CENIK.match(nadpis(rs[a].line)[1])
        L, block = m.group(1) if m else None, rs[a:b]
        if L in vyh and ("Části" in hodnoty(block) or "Cena" in hodnoty(block)):
            bloky[L], ceny[L] = block, cena(hodnoty(block).get("Cena", (0, ""))[1])
            block = cenik(L, vyh[L], block, slova(vyh[L]))
        elif L:
            block, ceny[L] = srovnej(block)
            hotove[L] = zkraceny(block)
        out += block
    if bloky or any(hotove.values()):
        hotove = {L: b for L, b in hotove.items() if b}
        out = _s_ulozenymi(out, _ulozene(rs, vyh, {**hotove, **bloky}, p, set(hotove) - set(bloky)), bool(bloky) and set(bloky) == set(vyh))
    out = _opakovani(out, {L: (slova(vyh[L]), ceny.get(L)) for L in moved if L in vyh})
    return _ceny_radku(out, {k: c for k, c in ceny.items() if c})


def _opakovani(rs, nove):
    """The repeats of 💬 code writes, again from the card of each obor in `nove` {letter: (slova, price)}: 🛡️ and 🗣️ of
    its 💰 block, „Co udělám“, „Nabídka a garance“ and its pitch row in „Moje ceny“. Only rows that exist are replaced."""
    out, L = [], None
    for r in rs:
        h, line = nadpis(r.line), r.line
        m = (CENIK.match(h[1]) or OBOR.match(h[1])) if h else re.match(r"^- \*\*([A-Z])(?::|, .+, (věta na \w+(?: \w+)?):)\*\* ",
                                                                            line)
        L = m.group(1) if m else None if h else L
        s, c = nove.get(L, ({}, None))
        veta, kde, b = s.get("veta"), pitch(s, c) if s else "", bez_vs(line)
        if veta and b.startswith(("🛡 **Nabídka a garance:**", "  - **Co udělám:**", "- **Nabídka a garance:**")):
            line = line.partition(":**")[0] + ":** " + veta
        elif kde and b.startswith("🗣 **Věta na "):
            line = line.partition("**")[0] + "**%s:** %s" % (_veta_kde(c), kde)
        elif kde and m and not h and m.group(2):
            line = line.partition(":**")[0] + ":** " + kde
        out.append(R(line, r.src))
    return out


def _s_ulozenymi(out, parts, vse):
    """The 3 saved parts in `out`: a missing one is added; an old copy is replaced when every obor has its short block."""
    new = []
    for name, lines in parts:
        kde = sekce(out, name)
        if kde and vse:
            out = out[:kde[0]] + out[kde[1]:]
        if vse or not kde:
            new += [R("### " + name, lines[0].src)] + lines + [R("", lines[-1].src)]
    kde = sekce(out, "Kde najdu zákazníky")
    at = kde[0] if kde else len(out)
    return out[:at] + new + out[at:]
