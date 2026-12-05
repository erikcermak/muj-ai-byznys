"""A price in prose rewritten to a new price (zaokrouhli, rychly_zaver): prepis(text, old, new); vzor(c) = the regex of
1 price (rychly_cena.cena) in every wording the grammar reads."""
import re

from cteni import MENA
from pocet import _castka, _f
from rychly_cena import JEDNOU, MESIC, MESICNE, NASTAVENI, UDRZBA


def vzor(c):
    """A regex of price `c` (from cena) in every wording the grammar reads, old („N nastavení a N měsíčně“) and new."""
    a = lambda x: re.escape("%s %s" % (_f(x), c["mena"]))  # noqa: E731
    if c["jednou"] and c["mesicne"]:
        return "%s %s a %s %s%s" % (a(c["jednou"]), NASTAVENI, a(c["mesicne"]), MESICNE, UDRZBA)
    if c["mesicne"]:
        return "%s %s%s" % (a(c["mesicne"]), MESICNE, UDRZBA)
    return a(c["jednou"]) + (r"(?: za (?:1 )?kus| %s)" % JEDNOU if c["kus"] else " " + JEDNOU)  # a bare amount is never it


_N = re.compile(r"(?<![\d,])(\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:,\d+)?|\d+(?:,\d+)?) ?(%s)(?!\w)" % MENA)
_KLAUZE = re.compile(r"(, (?!\d)|; | a (?:pak |potom )?| potom )")


def prepis(text, old, new):
    """`text` with the old price in the new one's words: its whole wording, else each old amount by the words beside
    it (nastav… = setup, a monthly word = upkeep); a setup the new price drops takes its clause along. A text naming
    another setup or monthly amount is another price and stays."""
    if not old or not new or old["text"] == new["text"]:
        return text
    whole = re.sub(r"(?<!\d)(?<!\d )%s(?!\w)" % vzor(old), lambda _: new["text"], text)
    if whole != text:
        return whole
    role = {}
    for k in ("jednou", "mesicne"):
        if old[k]:
            role.setdefault((old[k], old["mena"]), []).append(k)
    hlava, telo = re.match(r"^((?:[^\w*]*\*\*[^*]+:\*\*[ \t]*)?)(.*)$", text, re.S).groups()
    for k in _KLAUZE.split(telo)[::2]:
        for m, slovo in _slova(k):
            if slovo and _hodnota(m)[1] == old["mena"] and _hodnota(m) != (old[slovo], old["mena"]):
                return text
    vsechny = len([m for m in _N.finditer(text) if _hodnota(m) in role]) >= sum(map(len, role.values()))
    nove = _spoj(re.split(r"(?<=[.!?])( +)", telo), lambda v: _veta(v, role, new, vsechny))
    return hlava + nove if nove and nove.strip(" .") else text


def _hodnota(m):
    return _castka("%s %s" % (re.sub(r"\s", " ", m[1]), m[2]))


def _slova(k):
    """[(amount match, "mesicne" | "jednou" | None by the words between it and its neighbours)] of 1 clause."""
    ms = list(_N.finditer(k))
    okoli = [k[ms[i - 1].end() if i else 0:ms[i + 1].start() if i + 1 < len(ms) else len(k)] for i in range(len(ms))]
    return [(m, "mesicne" if re.search(MESIC, o) else "jednou" if re.search(r"(?i)nastav", o) else None)
            for m, o in zip(ms, okoli)]


def _spoj(kusy, fn):
    """[text, sep, text, …] with fn on each text; a None drops it with the separator before it (the 1st: after it)."""
    out = []
    for j in range(0, len(kusy), 2):
        x = fn(kusy[j])
        if x is not None:
            out += [kusy[j - 1]] if out else []
            out.append(x)
    return "".join(out) if out else None


def _veta(veta, role, new, vsechny):
    def klauze(k):
        for m, slovo in reversed(_slova(k)):
            ks = role.get(_hodnota(m)) or []
            r = slovo if slovo in ks else ks[0] if len(ks) == 1 and vsechny and not slovo else None
            if r and not new[r]:
                return None
            k = k[:m.start()] + "%s %s" % (_f(new[r]), m[2]) + k[m.end():] if r else k
        return k
    s = _spoj(_KLAUZE.split(veta), klauze)
    if s is None:
        return None
    s = s if veta[:1].islower() else s[:1].upper() + s[1:]
    return s + veta[-1] if veta[-1:] in ".!?" and s[-1:] not in ".!?" else s
