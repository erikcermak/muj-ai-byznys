"""TrueType font for plan_pdf.py: widths, glyph ids and a subset to embed (stdlib only).

Invariant: glyph ids never change in the subset (unused glyphs are emptied), so the PDF uses
CIDToGIDMap /Identity and the ToUnicode map stays a plain gid -> character table.
"""
import struct
from pathlib import Path

FONTS = Path(__file__).resolve().with_name("fonts")
KEEP = (b"head", b"hhea", b"maxp", b"hmtx", b"cvt ", b"fpgm", b"prep", b"OS/2")


class Font:
    def __init__(self, path):
        self.data = Path(path).read_bytes()
        n = struct.unpack(">H", self.data[4:6])[0]
        self.tables = {}
        for i in range(n):
            tag, _, off, ln = struct.unpack(">4sIII", self.data[12 + 16 * i:28 + 16 * i])
            self.tables[tag] = (off, ln)
        head = self.table(b"head")
        self.upm = struct.unpack(">H", head[18:20])[0]
        self.long_loca = struct.unpack(">h", head[50:52])[0] == 1
        self.bbox = struct.unpack(">hhhh", head[36:44])
        hhea = self.table(b"hhea")
        self.ascent, self.descent = struct.unpack(">hh", hhea[4:8])
        n_hm = struct.unpack(">H", hhea[34:36])[0]
        self.glyphs = struct.unpack(">H", self.table(b"maxp")[4:6])[0]
        hmtx = self.table(b"hmtx")
        adv = [struct.unpack(">H", hmtx[4 * i:4 * i + 2])[0] for i in range(n_hm)]
        self.adv = adv + [adv[-1]] * (self.glyphs - n_hm)
        self.cmap = self._cmap()
        self.used = {0}

    def table(self, tag):
        off, ln = self.tables[tag]
        return self.data[off:off + ln]

    def _cmap(self):
        t = self.table(b"cmap")
        best = None
        for i in range(struct.unpack(">H", t[2:4])[0]):
            pid, eid, off = struct.unpack(">HHI", t[4 + 8 * i:12 + 8 * i])
            fmt = struct.unpack(">H", t[off:off + 2])[0]
            if pid == 3 and eid == 10 and fmt == 12:
                best = (12, off)
            elif pid == 3 and eid == 1 and fmt == 4 and not best:
                best = (4, off)
        fmt, off = best
        out = {}
        if fmt == 12:
            for i in range(struct.unpack(">I", t[off + 12:off + 16])[0]):
                a, b, g = struct.unpack(">III", t[off + 16 + 12 * i:off + 28 + 12 * i])
                for c in range(a, b + 1):
                    out[c] = g + c - a
            return out
        seg = struct.unpack(">H", t[off + 6:off + 8])[0] // 2
        arr = lambda k: struct.unpack(">%dH" % seg, t[off + k:off + k + 2 * seg])
        ends, starts = arr(14), arr(16 + 2 * seg)
        deltas = struct.unpack(">%dh" % seg, t[off + 16 + 4 * seg:off + 16 + 6 * seg])
        ro_at = off + 16 + 6 * seg
        ranges = arr(16 + 6 * seg)
        for i in range(seg):
            for c in range(starts[i], ends[i] + 1):
                if c == 0xFFFF:
                    continue
                if ranges[i] == 0:
                    g = (c + deltas[i]) & 0xFFFF
                else:
                    p = ro_at + 2 * i + ranges[i] + 2 * (c - starts[i])
                    g = struct.unpack(">H", t[p:p + 2])[0]
                    g = (g + deltas[i]) & 0xFFFF if g else 0
                if g:
                    out[c] = g
        return out

    def has(self, ch):
        return ord(ch) in self.cmap

    def gid(self, ch):
        g = self.cmap.get(ord(ch), 0)
        self.used.add(g)
        return g

    def width(self, text, size):
        return sum(self.adv[self.cmap.get(ord(c), 0)] for c in text) * size / self.upm

    def _loca(self):
        t = self.table(b"loca")
        if self.long_loca:
            return struct.unpack(">%dI" % (self.glyphs + 1), t[:4 * (self.glyphs + 1)])
        return [2 * v for v in struct.unpack(">%dH" % (self.glyphs + 1), t[:2 * (self.glyphs + 1)])]

    def subset(self, extra=()):
        """Bytes of a TrueType file with only the used glyphs (and their components) filled."""
        loca, glyf = self._loca(), self.table(b"glyf")
        todo, keep = list(self.used), set()
        while todo:
            g = todo.pop()
            if g in keep or g >= self.glyphs:
                continue
            keep.add(g)
            d = glyf[loca[g]:loca[g + 1]]
            if len(d) >= 10 and struct.unpack(">h", d[:2])[0] < 0:
                p = 10
                while True:
                    flags, comp = struct.unpack(">HH", d[p:p + 4])
                    todo.append(comp)
                    p += 4 + (4 if flags & 1 else 2)
                    p += 2 if flags & 8 else 4 if flags & 0x40 else 8 if flags & 0x80 else 0
                    if not flags & 0x20:
                        break
        new_glyf, new_loca = bytearray(), []
        for g in range(self.glyphs):
            new_loca.append(len(new_glyf))
            if g in keep:
                new_glyf += glyf[loca[g]:loca[g + 1]]
                new_glyf += b"\0" * (-len(new_glyf) % 4)
        new_loca.append(len(new_glyf))
        head = bytearray(self.table(b"head"))
        head[8:12] = b"\0\0\0\0"
        head[50:52] = struct.pack(">h", 1)
        tabs = {t: self.table(t) for t in KEEP + tuple(extra) if t in self.tables}
        tabs[b"head"] = bytes(head)
        if b"post" in self.tables:  # format 3: no glyph names, strict viewers still want the table
            tabs[b"post"] = struct.pack(">I", 0x00030000) + self.table(b"post")[4:32]
        tabs[b"glyf"] = bytes(new_glyf)
        tabs[b"loca"] = struct.pack(">%dI" % len(new_loca), *new_loca)
        return _pack(tabs)


def _checksum(b):
    b += b"\0" * (-len(b) % 4)
    return sum(struct.unpack(">%dI" % (len(b) // 4), b)) & 0xFFFFFFFF


def _pack(tabs):
    tags = sorted(tabs)
    n = len(tags)
    es = max(i for i in range(n + 1) if 2 ** i <= n)
    out = bytearray(struct.pack(">IHHHH", 0x00010000, n, 16 * 2 ** es, es, 16 * n - 16 * 2 ** es))
    off = 12 + 16 * n
    body = bytearray()
    for t in tags:
        d = tabs[t]
        out += struct.pack(">4sIII", t, _checksum(d), off + len(body), len(d))
        body += d + b"\0" * (-len(d) % 4)
    return bytes(out + body)
