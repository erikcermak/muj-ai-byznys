#!/usr/bin/env python3
"""Plán z chatu jako PDF, bez instalace (jen Python).

  python3 plan_pdf.py muj-ai-byznys-plan.md --out "Můj AI byznys.pdf"
Writes also „Můj AI byznys v kostce.pdf“ (at most 10 pages) next to it.
"""
import argparse, json, re, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdf_font import FONTS  # noqa: E402
from pdf_layout import Layout, paginate  # noqa: E402
from pdf_images import hero, jpeg, load, place  # noqa: E402
from pdf_md import parse  # noqa: E402
from pdf_out import Doc  # noqa: E402
from pdf_kostka import build as kostka, norm  # noqa: E402
from report.odkazy import JOIN  # noqa: E402
from pdf_vzhled import FACES, H, INK, LINE, MB, ML, MR, MUTE, SIZE, TEAL, W, draw, rect  # noqa: E402


def _plain(runs):
    return "".join(t for t, _, _ in runs).strip()


URL = JOIN
MARKER = re.compile(r"^[ \t]*<!-- cast: prehled -->.*?(?=^[ \t]*<!-- cast: |\Z)|^[ \t]*<!-- cast: [^>]*-->[ \t]*\n?", re.M | re.S)  # C1 markers and the report-only prehled chunk, never printed
SKOOL = [("h", 3, [("Další krok: komunita AI Tvůrci na Skoolu", "b", None)]),
         ("lead", [("Tvůj plán je hotový. V komunitě ho krok za krokem proměníš v první zakázky.", "", None)]),
         ("li", 0, "•", [("Kurzy krok za krokem: ", "b", None), ("jak to, co nabízíš, udělat s AI a jak najít první klienty.", "", None)]),
         ("li", 0, "•", [("Společné hovory: ", "b", None), ("zeptáš se na to, na čem se zasekneš.", "", None)]),
         ("li", 0, "•", [("Lidé jako ty: ", "b", None), ("taky s AI začínají a sdílejí, co jim funguje.", "", None)]),
         ("callout", "arrow-right", [("p", [("Přidej se: ", "b", None), (URL, "", URL)])])]


def cover(lay, title, date):
    full = W - ML - MR
    lay.text_rows([("AI TVŮRCI · MŮJ AI BYZNYS", "b", None)], ML, full, 9, 13, TEAL)
    lay.text_rows([(title, "b", None)], ML, full, 34, 40)
    if date:
        lay.text_rows([(date, "", None)], ML, full, 11, 18, MUTE)
    lay.space(26)


def front_rows(doc, title, date, marks, top=None):
    """Cover, the hero picture (top) when the plan has one, and the table of contents: each line a link."""
    lay, full = Layout(doc), W - ML - MR
    cover(lay, title, date)
    if top:
        lay.block(top)
    lay.text_rows([("Obsah", "b", None)], ML, full, SIZE[2], SIZE[2] * 1.3, keep=True)
    lay.rows.append({"h": 16, "items": [("r", ML, 5, 46, 3, INK)], "keep": True})
    for i, (_, _, (level, runs)) in enumerate(marks):
        if level > 3:
            continue
        top = level <= 2
        if top:
            lay.space(10)
        x = ML if top else ML + 16
        start = len(lay.rows)
        lay.text_rows([(_plain(runs), "b" if top else "", None)], x, W - MR - 50 - x,
                      14 if top else 12, 22 if top else 18.5, INK, keep=top)
        for r in lay.rows[start:]:
            r["dest"] = i
        lay.rows[-1]["num"] = i
    return lay


def _laid(doc, blocks, head=None, whole=()):
    """whole: blocks after the rest that move to a page together (the Skool part)."""
    lay = Layout(doc)
    if head:
        cover(lay, *head)
    for b in blocks:
        lay.block(b)
    start = len(lay.rows)
    for b in whole:
        lay.block(b)
    for r in lay.rows[start:-1]:
        r["keep"] = True
    return lay, paginate(lay.rows)


def _doc():
    return Doc({**{k: FONTS / ("LiberationSans-%s.ttf" % v) for k, v in FACES.items()}, "S": FONTS / "symboly.ttf"})


def _pdf(doc, title, name, parts, marks, off):
    """parts: [(layout, pages)] in order; footer, page numbers and bookmarks for the whole file."""
    flat = [(lay, p) for lay, pages in parts for p in pages]
    for n, (lay, placed) in enumerate(flat, 1):
        links = []
        ops = draw(doc, lay, placed, links, marks, off)
        ops.append(rect(ML, H - MB + 20, W - ML - MR, 0.6, LINE))
        for txt, x, right in (("%s · aitvurci.cz/komunita" % name, ML, False), ("strana %d z %d" % (n, len(flat)), W - MR, True)):
            w = doc.width("R", txt, 9.5)
            ops.append("BT /FR 9.5 Tf %.3f %.3f %.3f rg %.2f %.2f Td %s Tj ET"
                       % (*MUTE, x - w if right else x, MB - 36, doc.hexed("R", txt)))
        doc.add_page(ops, links)
    depth = {1: 0, 2: 0, 3: 1}
    outline = [(depth.get(lvl, 2), _plain(runs), off + p, H - y + 6) for p, y, (lvl, runs) in marks]
    return doc.build(W, H, title, outline)


def _marks(pages):
    return [(p, y, row["anchor"]) for p, placed in enumerate(pages) for y, row in placed if row.get("anchor")]


def _drawn(folder, tmp):
    """The set folder itself, or (when its manifest names drawn .svg pictures) a copy in `tmp` with each .svg as a
    PNG, because the PDF takes raster images only."""
    d = Path(folder)
    d = d / "a" if not (d / "manifest.json").is_file() and (d / "a" / "manifest.json").is_file() else d
    try:
        m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return folder
    ims = [im for im in m.get("images") or [] if isinstance(im, dict) and str(im.get("file") or "").endswith(".svg")]
    if not ims:
        return folder
    from kresleni.rastr import png
    for im in ims:
        src, name = d / im["file"], Path(im["file"]).with_suffix(".png").name
        if src.is_file() and src.resolve().parent == d.resolve():
            try:
                png(src, Path(tmp) / name)
                im["file"] = name
            except (ValueError, OSError) as e:
                print("Obrázek %s se do PDF nevložil (%s)." % (im["file"], e), file=sys.stderr)
    for im in m.get("images") or []:
        f = isinstance(im, dict) and str(im.get("file") or "")
        if f and not f.endswith(".svg") and (d / f).is_file() and not (Path(tmp) / f).exists():
            (Path(tmp) / f).write_bytes((d / f).read_bytes())
    (Path(tmp) / "manifest.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
    return tmp


def render(md, title="Můj AI byznys", date="", images=None):
    """(full PDF, short „v kostce“ PDF); images: a muj-ai-byznys-obrazky set folder with manifest.json (.svg
    pictures are drawn to PNG first). C1 chunk markers in `md` are dropped."""
    with tempfile.TemporaryDirectory() as tmp:
        return _render(MARKER.sub("", md), title, date, images, tmp)


def _render(md, title, date, images, tmp):
    blocks, pictures, top = parse(md), [], None
    if images:
        try:
            pictures = load(_drawn(images, tmp))
            blocks, got = place(blocks, pictures), hero(pictures)
            if got:
                data, (w, h) = jpeg(got[1])
                top = ("img", data, w, h, str(got[0].get("caption") or ""), 300)
        except ImportError:
            pictures = []
            print("Obrázky se do PDF nevložily, chybí Pillow (pip install pillow).", file=sys.stderr)
    doc = _doc()
    body, pages = _laid(doc, blocks)
    marks = _marks(pages)
    front = front_rows(doc, title, date, marks, top)
    fpages = paginate(front.rows)
    off = len(fpages)
    skool = _laid(doc, (), None, SKOOL)
    full = _pdf(doc, title, "Můj AI byznys", [(front, fpages), (body, pages), skool], marks, off)
    at = {norm(_plain(runs)): off + p + 1 for p, _, (_, runs) in marks}
    try:
        head, sdoc = ("%s v kostce" % title, date), _doc()
        short = kostka(blocks, pictures, at, lambda bl: len(_laid(sdoc, bl, head, SKOOL)[1]))  # Skool follows the text: no near-empty page
        if short is None:  # nothing of the plan's known sections: no short PDF at all
            return full, None
        lay, spages = _laid(sdoc, short, head, SKOOL)
        return full, _pdf(sdoc, head[0], "Můj AI byznys v kostce", [(lay, spages)], _marks(spages), 0)
    except Exception as e:  # the full plan must never be lost because of the short one
        print("Plán v kostce se nepovedl (%s), celý plán je v PDF." % e, file=sys.stderr)
        return full, None


def main():
    ap = argparse.ArgumentParser(description="Plán z chatu jako PDF.")
    ap.add_argument("plan", help="soubor .md s celým plánem")
    ap.add_argument("--out", default="Můj AI byznys.pdf")
    ap.add_argument("--title", default="Můj AI byznys")
    ap.add_argument("--date", default="")
    ap.add_argument("--images", default="", help="složka obrázků s manifest.json, třeba muj-ai-byznys-obrazky/a")
    a = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    src = Path(a.plan)
    if not src.is_file():
        sys.exit("Soubor s plánem %s neexistuje." % src)
    out = Path(a.out)
    full, short = render(src.read_text(encoding="utf-8"), a.title, a.date, a.images or None)
    out.write_bytes(full)
    print("PDF je hotové: %s" % out.resolve())
    if short:
        kratke = out.with_name("%s v kostce%s" % (out.stem, out.suffix or ".pdf"))
        try:
            kratke.write_bytes(short)
        except OSError as e:
            print("Plán v kostce se nepodařilo uložit (%s), celý plán je v PDF." % e, file=sys.stderr)
            return
        print("Plán v kostce je hotový: %s" % kratke.resolve())


if __name__ == "__main__":
    main()
