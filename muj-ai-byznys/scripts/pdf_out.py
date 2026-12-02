"""PDF file for plan_pdf.py: pages, links and embedded font subsets (stdlib only).

Text is drawn as 2-byte glyph ids (Identity-H); every font carries a ToUnicode map, so
text copied out of the PDF stays Czech.
"""
import zlib

from pdf_font import Font


class Doc:
    def __init__(self, fonts):
        self.fonts = {k: Font(p) for k, p in fonts.items()}
        self.chars = {k: {} for k in fonts}
        self.pages, self.images, self.names = [], [], {}

    def width(self, key, text, size):
        return self.fonts[key].width(text, size)

    def has(self, key, ch):
        return self.fonts[key].has(ch)

    def hexed(self, key, text):
        f, seen = self.fonts[key], self.chars[key]
        out = []
        for c in text:
            g = f.gid(c)
            seen.setdefault(g, c)
            out.append("%04X" % g)
        return "<" + "".join(out) + ">"

    def add_image(self, jpeg, w, h):
        """Name of the picture's XObject; the same picture twice is stored once."""
        if (jpeg, w, h) not in self.names:
            self.images.append((jpeg, w, h))
            self.names[(jpeg, w, h)] = "Im%d" % len(self.images)
        return self.names[(jpeg, w, h)]

    def add_page(self, ops, links):
        self.pages.append(("\n".join(ops).encode("latin-1"), links))

    def build(self, w, h, title, outline=()):
        """outline: [(depth, title, page, y)] for the bookmarks; a link goes to a URL or to (page, y)."""
        objs = []

        def add(body):
            objs.append(body)
            return len(objs)

        def stream(data, extra=""):
            z = zlib.compress(data, 9)
            return b"<< /Length %d /Filter /FlateDecode %s >>\nstream\n" % (len(z), extra.encode()) + z + b"\nendstream"

        font_refs = {}
        for i, (key, f) in enumerate(self.fonts.items()):
            sc = 1000 / f.upm
            name = "%s+F%s" % ("ABCDEF"[i % 6] * 6, key)
            sub = f.subset()
            ff = add(stream(sub, "/Length1 %d" % len(sub)))
            x0, y0, x1, y1 = (int(v * sc) for v in f.bbox)
            desc = add(("<< /Type /FontDescriptor /FontName /%s /Flags 32 /FontBBox [%d %d %d %d] /ItalicAngle 0 "
                        "/Ascent %d /Descent %d /CapHeight %d /StemV 80 /FontFile2 %d 0 R >>"
                        % (name, x0, y0, x1, y1, f.ascent * sc, f.descent * sc, f.ascent * sc * 0.7, ff)).encode())
            used = sorted(self.chars[key])
            ws = " ".join("%d [%d]" % (g, round(f.adv[g] * sc)) for g in used)
            cid = add(("<< /Type /Font /Subtype /CIDFontType2 /BaseFont /%s /CIDSystemInfo << /Registry (Adobe) "
                       "/Ordering (Identity) /Supplement 0 >> /FontDescriptor %d 0 R /W [%s] /CIDToGIDMap /Identity >>"
                       % (name, desc, ws)).encode())
            tu = add(stream(_tounicode(self.chars[key])))
            font_refs[key] = add(("<< /Type /Font /Subtype /Type0 /BaseFont /%s /Encoding /Identity-H "
                                  "/DescendantFonts [%d 0 R] /ToUnicode %d 0 R >>" % (name, cid, tu)).encode())
        fonts = " ".join("/F%s %d 0 R" % (k, r) for k, r in font_refs.items())
        xobj = " ".join("/Im%d %d 0 R" % (i, add(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace "
                        b"/DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length %d >>\nstream\n" % (w, h, len(d))
                        + d + b"\nendstream")) for i, (d, w, h) in enumerate(self.images, 1))
        pages_id = add(None)
        page_ids = [add(None) for _ in self.pages]

        def dest(p, y):
            return "[%d 0 R /XYZ null %.1f null]" % (page_ids[p], y)

        for pid, (content, links) in zip(page_ids, self.pages):
            c = add(stream(content))
            annots = []
            for (x0, y0, x1, y1), to in links:
                act = "/A << /S /URI /URI (%s) >>" % _pdfstr(to) if isinstance(to, str) else "/Dest " + dest(*to)
                annots.append(add(("<< /Type /Annot /Subtype /Link /Rect [%.1f %.1f %.1f %.1f] /Border [0 0 0] %s >>"
                                   % (x0, y0, x1, y1, act)).encode()))
            objs[pid - 1] = ("<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %.2f %.2f] /Contents %d 0 R "
                             "/Resources << /Font << %s >> /XObject << %s >> >> /Annots [%s] >>"
                             % (pages_id, w, h, c, fonts, xobj, " ".join("%d 0 R" % a for a in annots))).encode()
        objs[pages_id - 1] = ("<< /Type /Pages /Kids [%s] /Count %d >>"
                              % (" ".join("%d 0 R" % k for k in page_ids), len(page_ids))).encode()
        info = add(("<< /Title <%s> /Producer (muj-ai-byznys) >>" % _utf16(title)).encode())
        root = _outline(add, objs, outline, dest)
        more = " /Outlines %d 0 R /PageMode /UseOutlines" % root if root else ""
        cat = add(("<< /Type /Catalog /Pages %d 0 R /Lang (cs) /ViewerPreferences << /DisplayDocTitle true >>%s >>"
                   % (pages_id, more)).encode())
        out, offs = bytearray(b"%PDF-1.7\n%\xe2\xe3\xcf\xd3\n"), []
        for i, body in enumerate(objs, 1):
            offs.append(len(out))
            out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
        out += b"".join(b"%010d 00000 n \n" % o for o in offs)
        out += b"trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, cat, info, xref)
        return bytes(out)


def _outline(add, objs, items, dest):
    """Bookmarks: depth 0 parts open, deeper ones folded."""
    if not items:
        return None
    root = add(None)
    top, stack = [], []
    for depth, title, p, y in items:
        n = {"id": add(None), "title": title, "to": (p, y), "kids": [], "depth": depth}
        while stack and stack[-1]["depth"] >= depth:
            stack.pop()
        (stack[-1]["kids"] if stack else top).append(n)
        n["parent"] = stack[-1]["id"] if stack else root
        stack.append(n)

    def write(sibs):
        for k, n in enumerate(sibs):
            parts = ["/Title <%s> /Parent %d 0 R /Dest %s" % (_utf16(n["title"]), n["parent"], dest(*n["to"]))]
            if k:
                parts.append("/Prev %d 0 R" % sibs[k - 1]["id"])
            if k + 1 < len(sibs):
                parts.append("/Next %d 0 R" % sibs[k + 1]["id"])
            if n["kids"]:
                parts.append("/First %d 0 R /Last %d 0 R /Count %d" % (n["kids"][0]["id"], n["kids"][-1]["id"],
                             len(n["kids"]) * (1 if n["depth"] == 0 else -1)))
                write(n["kids"])
            objs[n["id"] - 1] = ("<< %s >>" % " ".join(parts)).encode()

    write(top)
    shown = len(top) + sum(len(n["kids"]) for n in top if n["depth"] == 0)
    objs[root - 1] = ("<< /Type /Outlines /First %d 0 R /Last %d 0 R /Count %d >>"
                      % (top[0]["id"], top[-1]["id"], shown)).encode()
    return root


def _utf16(text):
    return "FEFF" + text.encode("utf-16-be").hex().upper()


def _pdfstr(s):
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _tounicode(chars):
    items = sorted(chars.items())
    body = []
    for i in range(0, len(items), 100):
        chunk = items[i:i + 100]
        body.append("%d beginbfchar" % len(chunk))
        body += ["<%04X> <%s>" % (g, c.encode("utf-16-be").hex().upper()) for g, c in chunk]
        body.append("endbfchar")
    return ("/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CIDSystemInfo << /Registry (Adobe) "
            "/Ordering (UCS) /Supplement 0 >> def /CMapName /Adobe-Identity-UCS def /CMapType 2 def "
            "1 begincodespacerange <0000> <FFFF> endcodespacerange\n" + "\n".join(body)
            + "\nendcmap CMapName currentdict /CMap defineresource pop end end").encode()
