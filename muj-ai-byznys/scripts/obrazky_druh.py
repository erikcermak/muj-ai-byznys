"""The deliverable kind of a way, offer or ad: the ONE place that says what a thing is (video, reklama, ebook …).

druh(name, row="") -> kind id. Order: a `<kind> · ` prefix of the row (a non-legacy word) → a narrow legacy prefix
(„uzke“: email, tabulka…) unless the NAME's kind is in its bucket → the first kind word in the NAME → a legacy prefix (the 10 old format words are buckets: „posts · 3 reklamy“ was an ad), refined by the row's first kind word
only inside its bucket („slabe“) → the first kind word in the row → the old moznost regexes → „report“. Titles in „…“
never decide. spec/label/glyph/foto/ui read obrazky-druhy*.json (merged per kind, loaded once). Unknown kind → KeyError.
platforma(*texts) names the platform; plocha(kind, platform) = the FALLBACK way screenshot's look and text slots
(`plochy`) for a way whose place Claude left open; VZORY = the screenshot presets Claude may name (look id → Czech line);
ZNACKY = the known real platforms {label: alias regexes}, only for spelling and labels: znama(name) -> label, znacka(text)
= the first one a text names, bez(text, label) = text without it, tvrzeni(text) = a platform claimed as partner or endorser.
Do not import picture modules here: they import this. Offer/ad pictures pass the offer's „Hotová věc“ row as `row`.
"""
import copy
import json
import re
import unicodedata
from pathlib import Path

_DIR = Path(__file__).resolve().parent


def _bez(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _nacti():
    druhy, slabe, rest = {}, {}, {}
    for p in sorted(_DIR.glob("obrazky-druhy*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        slabe.update(d.get("slabe", ()))
        for k, v in d.get("druhy", {}).items():
            druhy.setdefault(k, {}).update(v)
        rest.update({k: d[k] for k in ("uzke", "platformy", "plochy", "vzory", "znacky", "vyrobci", "tvrzeni") if k in d})
    return druhy, slabe, rest


DRUHY, _SLABE, _PLOCHY = _nacti()
_UZKE = frozenset(_PLOCHY["uzke"])
VZORY = _PLOCHY["vzory"]
ZNACKY = _PLOCHY["znacky"]
_VSE = "|".join(a for v in ZNACKY.values() for a in v)
_ZNACKY = re.compile(r"(?<![a-z])(?:%s)" % _VSE)
_JEDNA = {k: re.compile(r"(?<![a-z])(?:%s)\w*(?:\.[a-z]{2,3}\b)?" % "|".join(v)) for k, v in ZNACKY.items()}
_VYROBCI = re.compile(r"(?<![a-z])(?:%s)" % "|".join(_PLOCHY["vyrobci"]))
_TVRZENI = re.compile(r"(?<![a-z])(?:{t})\W+(?:\w+\W+){{0,3}}?(?:{z})|(?<![a-z])(?:{z})\w*\W+(?:\w+\W+){{0,3}}?(?:{t})".format(
    t=_PLOCHY["tvrzeni"], z=_VSE))
_PLATFORMY = tuple((re.compile(r"(?<![a-z])(?:%s)" % "|".join(v)), k) for k, v in _PLOCHY["platformy"].items())
_ALIAS = {a: k for k, v in DRUHY.items() for a in [k] + v["aliases"]}
# (stem regex, kind) in file order; the earliest hit in a text wins, then the longest
_KMENY = tuple((re.compile(r"(?<![a-z])(?:%s)" % s), k) for k, v in DRUHY.items() for s in dict.fromkeys(v["cs"] + v["sk"]))
_PREDPONA = re.compile(r"[*„\s]*([^·\n]{1,40}?)\s*·\s*(.*)", re.S)
_TITUL = re.compile(r"„[^“]*“")
# Czech/Slovak „chata“ (cottage) is no chatbot: its own forms, and chat/chatu/chaty only beside „chalupy“ or after „pronájem“
_CHATA = re.compile(r"(?<![a-z])chat(?:a|e|ou|ach|am|ami|k\w*|ar\w*)\b|(?<![a-z])chat[uy]?(?=\s+(?:a|i|nebo)\s+chalup)"
                    r"|(?<=chalup)\w*\s+(?:a|i|nebo)\s+chat[uy]?\b|(?<=pronajem |pronajmu |prenajom )chat[uy]?\b")

# the old moznost.rozbor regexes, so plans written before the kind list still map
_JE_PAPIR = re.compile(r"\W*(?:pdf|e-?kni|knih|dokument|clan[eo]k|rozbor|brozur)")
_SLOVA = (("video", r"video|klip|reels|dabing"), ("tabulka", r"tabul|excel|kalkulac"), ("chat", r"chat|odpove"),
          ("email", r"e-?mail|newsletter|sablon\w* odpove"), ("posts", r"prispev|reklam|karusel"),
          ("web", r"web(?!inar)|e-?shop|jednostran|popis"), ("agent", r"agent(?!ur)|automatiz"), ("web", r"aplikac|appk"),
          ("obraz", r"prohlidk|prehliadk|fotk|obraz|ilustrac|plakat|log[oa]\b|grafik"))
_PAPIRY = (("planovac", r"kalend"), ("ebook", r"knih|knizk|pohadk|rozpravk|pribeh|vypravi|pruvodc|sprievodc|navod|recept"),
           ("tisk", r"kart|hrami|hramy"), ("tisk", r"her\b|hier\b|ukol|uloh|pracovn|cviceni|zapis"),
           ("tisk", r"kviz|otazk|dotazn"),
           ("planovac", r"tyden|tydn|tyzd|plan|rozvrh|mesic|mesac|sada"), ("report", r"clan[eo]k|text|preklad|blog"),
           ("report", r"rozbor|audit|report|analyz|prehled|prehlad|dokument|nabidk|ponuk"))


def _prvni(tab, t):
    hit = [(m.start(), i) for i, (_, rx) in enumerate(tab) for m in [re.search(r"(?<![a-z])(?:%s)" % rx, t)] if m]
    return tab[min(hit)[1]][0] if hit else None


def _stary(rest, name):
    raw, nm = _CHATA.sub(" ", _bez(rest)), _CHATA.sub(" ", _bez(name))
    f = None if _JE_PAPIR.match(raw) else _prvni(_SLOVA, raw) or (None if _prvni(_PAPIRY, raw) else _prvni(_SLOVA, nm))
    if f:
        return f
    return "ebook" if re.match(r"\W*(?:e-?kni|knih)", raw) else _prvni(_PAPIRY, raw) or _prvni(_PAPIRY, nm) or "report"


def _slovo(text):
    t = _CHATA.sub(" ", _bez(_TITUL.sub(" ", text or "")))
    hit = min(((m.start(), -len(m.group()), i, k) for i, (rx, k) in enumerate(_KMENY) for m in [rx.search(t)] if m), default=None)
    return hit[3] if hit else None


def _predpona(row):
    m = _PREDPONA.match(row or "")
    key = " ".join(_bez(m.group(1)).split()) if m else ""
    return (key, _ALIAS[key], m.group(2)) if key in _ALIAS else (None, None, row or "")


def prefix(row):
    """(kind, the row without its `<format> · `) or (None, row) when the row starts with no known format word."""
    _, k, rest = _predpona(row)
    return k, rest


def druh(name, row=""):
    """Kind id of 1 deliverable from its way/offer NAME and its „Ukázka hotové věci“ / „Hotová věc“ row."""
    key, k, rest = _predpona(row)
    if k and key not in _SLABE:
        return k
    v = _slovo(name)
    if k and key in _UZKE and v not in _SLABE[key]:  # „email · Odpověď…“ stays an e-mail, the name's „odpově“ is no chat
        return k
    if v or not k:
        return v or _slovo(rest) or _stary(rest, name)
    v = _slovo(rest)
    return v if v in _SLABE[key] else k


def rodina(kinds):
    """The kinds plus every kind sharing an old format bucket with one of them (a PDF of games may be „tisk“)."""
    kinds = set(kinds)
    return kinds | {k for members in _SLABE.values() if set(members) & kinds for k in members}


def spec(kind):
    """A copy of the kind's whole entry: cs, sk, aliases, foto, ui, label, glyph, logo, motiv (vec, svet, vysledek, kresba)."""
    return copy.deepcopy(DRUHY[kind])


def label(kind, lang="cs"):
    return DRUHY[kind]["label"]["sk" if lang == "sk" else "cs"]


def glyph(kind):
    """A Lucide icon id (kresleni.platno.ICONS)."""
    return DRUHY[kind]["glyph"]


def foto(kind):
    """English, positive-only phrase of what a photo of this kind shows."""
    return DRUHY[kind]["foto"]


def ui(kind, lang="cs"):
    """The readable interface words a picture of this kind may carry, in the plan's language."""
    return list(DRUHY[kind]["ui"]["sk" if lang == "sk" else "cs"])


def platforma(*texts):
    """facebook|instagram|google|youtube|tiktok|linkedin or None: the first text with a platform word, its earliest one."""
    for t in texts:
        t = _bez(t)
        hit = min(((m.start(), k) for rx, k in _PLATFORMY for m in [rx.search(t)] if m), default=None)
        if hit:
            return hit[1]
    return None


def plocha(kind, platform=None):
    """The way screenshot of (kind, platform): {look, label, slots}; the first `plochy` row that fits, `*` = any.
    look None = the kind's first product preview look (obrazky_nabidka.LOOKS), chosen by the caller."""
    row = next(r for r in _PLOCHY["plochy"] if r["kind"] in (kind, "*") and r["platform"] in (platform, "*"))
    return copy.deepcopy({"look": row["look"], "label": row.get("label"), "slots": row["slots"]})


def plosne(s):
    """Lower case without accents, 1 char for 1 char, so a match's position holds in the original text."""
    return "".join((_bez(c) or c)[:1] for c in (s or ""))


def znacka(text):
    """The first known platform word in a text (Sreality, Excel, Gmail…) as written there, else None."""
    m = _ZNACKY.search(plosne(text))
    return m and re.match(r"\w+", (text or "")[m.start():]).group(0)


def znama(name):
    """The known platform's label (Airbnb) when the name is one, else None; a device maker (Apple…) is never one."""
    t = plosne(name).strip()
    if not t or _VYROBCI.search(t):
        return None
    return next((k for k, rx in _JEDNA.items() if rx.fullmatch(t) or plosne(k) == t), None)


def bez(text, label):
    """The text without the platform `label`'s own names, so it may stand where the picture's place is named."""
    rx, t = _JEDNA.get(label), text or ""
    for m in reversed(list(rx.finditer(plosne(t))) if rx else []):
        t = t[:m.start()] + "platforma" + t[m.end():]
    return t


def tvrzeni(text):
    """The words saying a platform is a partner of, certifies or recommends someone (partner Airbnb), else None."""
    m = _TVRZENI.search(plosne(text))
    return m and (text or "")[m.start():m.end()]


def label_of(kind, platform=None, lang="cs"):
    """The page label of a way: its surface's own (Příspěvky na Facebooku) or the kind's."""
    own = plocha(kind, platform)["label"]
    return own["sk" if lang == "sk" else "cs"] if own else label(kind, lang)
