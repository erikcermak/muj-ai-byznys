"""The short page's text rules: no calendar date (ruling 7) and 1 voice, „ty“ (ARCH-7).

bez_dat(text) takes a date out with the words that only carry it („do 31. 1. 2027“, „(viděno 2026)“), Czech and Slovak;
a text without a date comes back untouched, a link is never changed, no word or number is ever added. A bare month name
(„sezona je leden“) stays: it has no safe cut, so over.dates still warns. cisto(slots) does it to every text of the page.
SLOVA: the code-written sentences of the slots, cs + sk; po_slovensku(text, lang) turns a Czech calculator text Slovak.
osloveni, prinosy: what a way's card text may show (spec-recipe §4), a line that breaks the rule is dropped.
"""
import re

from .verze import kontrola

kontrola()
from rychly_osloveni import RADOST, VAM, ZNAMENA  # noqa: E402  1 rule: the save check and the page read a card the same way
from rychly_cena import SLOVA as DVERE  # noqa: E402  the price door's period words, cs + sk

MESIC = ("led(?:en|na|nu)|únor[au]?|březen|březn[au]|duben|dubn[au]|květen|květn[au]|červenec|července?|červenci|červen|červn[au]|"
         "srpen|srpn[au]|září|říjen|říjn[au]|listopadu?|prosinec|prosinc[ei]|január[ai]?|február[ai]?|marec|marc[ai]|apríl[ai]?|"
         "máj[ai]?|jún[ai]?|júl[ai]?|august[ae]?|septemb(?:er|ra|ri)|októb(?:er|ra|ri)|novemb(?:er|ra|ri)|decemb(?:er|ra|ri)")
ROK = r"20\d\d"
DEN = r"\d{1,2}\."
PLNE = r"(?:(?:%s\s?)?\d{1,2}\.\s?%s|%s-\d\d-\d\d|\d{1,2}/(?:\d{1,2}/)?%s|(?:%s\s?)?(?:%s)\s%s)" % (DEN, ROK, ROK, ROK, DEN, MESIC, ROK)
KRATKE = r"(?:%s\s?(?:%s)|%s\s?\d{1,2}\.(?!\s?\d)|(?:%s))" % (DEN, MESIC, DEN, MESIC)
KDY = r"(?:%s|%s)" % (PLNE, KRATKE)
ROZSAH = r"(?:(?:%s\s?)?%s\s?(?:–|-|až|a)\s?)?" % (DEN, r"(?:\d{1,2}\.|(?:%s))?" % MESIC)
PRED = (r"(?:(?:nejpozději|najneskôr|platí|až)\s)?(?:do|od|ode|ve?|vo|ke?|dne|dňa|ze?|po|před|pred|na|mezi|medzi)\s"
        r"(?:(?:konce|konca|začátku|začiatku|půlky|poloviny|polovice)\s)?")
KONEC = r"(?![\w/-])"
DATUM = re.compile("|".join((
    r"[,;]?\s?(?P<zav>\()?\b(?:viděno|videné|zjištěno|zistené)\s(?:ve?\s|dne\s|dňa\s)?(?:%s|%s)%s(?(zav)\))" % (KDY, ROK, KONEC),
    r"\b(?:ve?|od|do|v)\s(?:roce|roku)\s%s%s" % (ROK, KONEC),
    r"\b%s%s%s%s" % (PRED, ROZSAH, KDY, KONEC),
    r"(?<![\w.,/-])%s%s%s" % (ROZSAH, PLNE, KONEC))), re.I)
ODKAZ = re.compile(r"(\]\([^)\s]*\)|(?:https?://|www\.)\S*[^\s.,;:!?)])")
VETA = re.compile(r"(?<=[.!?])\s+")
JA = {"Přidám": "Přidáš", "Naučím": "Naučíš", "vytvořím": "vytvoříš", "Vytvořím": "Vytvoříš", "Oslovím": "Oslovíš",
      "Začnu": "Začneš"}
MIMO = ("file", "src", "href", "typ", "id", "varovani")  # slots that are no text of the page


def _uklid(new, old):
    """The seams a cut date leaves: spaces, doubled marks, an empty bracket, a sentence of 1 leftover word."""
    for pat, rep in ((r"\(\s*[,;]\s*", "("), (r"\(\s*\)", ""), (r"\s{2,}", " "), (r"\s+([,.;:!?)])", r"\1"), (r"[,;:]+([.!?])", r"\1"),
                     (r",{2,}", ","), (r"([!?.])\.+", r"\1"), (r"^[\s,.;:]+", "")):
        new = re.sub(pat, rep, new)
    own = VETA.split(old)
    new = " ".join(v for v in VETA.split(new.strip()) if v in own or len(re.findall(r"\w+", v)) > 1)
    return new[:1].upper() + new[1:] if old[:1].isupper() else new


def bez_dat(text):
    parts = ODKAZ.split(text)
    cut = "".join(x if i % 2 else DATUM.sub("", x) for i, x in enumerate(parts))
    return text if cut == text else _uklid(cut, text)


def cisto(x):
    """The same slots with bez_dat on every text, as new objects: the page model is also written to report.json."""
    if isinstance(x, str):
        return bez_dat(x)
    if isinstance(x, dict):
        return {k: v if k in MIMO else cisto(v) for k, v in x.items()}
    return type(x)(cisto(v) for v in x) if type(x) in (list, tuple) else x


def kroky(steps):
    """The code-written steps of the plan („Přidám se …“) as the page says them: „Přidáš se …“."""
    ty = [re.sub(r"\w+", lambda m: JA.get(m[0], m[0]), s) for s in steps]
    return tuple(s.replace("ukázku „%s“", "první ukázku pro klienty") for s in ty)


def kroky_sk(steps):
    """The 5 code-written steps in Slovak, the plan's own „ukázka“ name kept; other steps come back as they are."""
    if len(steps) != 5 or not steps[0].startswith("Přidáš se"):
        return tuple(steps)
    name, sk = re.search(r"„.+“", steps[2]), SLOVA["sk"]["kroky"]
    return sk[:2] + ("S Claudom vytvoríš ukážku %s." % name[0] if name else sk[2],) + sk[3:]


def cesta(steps, way):
    """The road to the first money: the steps and the main way's finished example under the „ukázka“ step."""
    vec, out = way.get("hotova_vec"), []
    for s in steps:
        popis = vec if vec and ("ukázk" in s or "ukážk" in s) else None
        vec = None if popis else vec
        out.append({"text": s, "popis": popis})
    return {"kroky": out}


ROZSAH_CISEL = re.compile(r"\d\s*(?:až|–|-)\s*\d")


def osloveni(text):
    """The line for the buyer without its quotes, or None: it speaks to „vy“, has no „to znamená“ and at most 45 words."""
    t = (text or "").strip().strip("„“\" ")
    return t if t and VAM.search(t) and not ZNAMENA.search(t) and len(t.split()) <= 45 else None


def prinosy(rows):
    """The new-form benefits [{titul, veta}]: an incomplete line, a range or „víc radosti“ is dropped."""
    ok = [x for x in rows or [] if isinstance(x, dict) and x.get("titul") and x.get("veta")]
    return [{"titul": x["titul"], "veta": x["veta"]} for x in ok
            if not RADOST.search(x["titul"] + " " + x["veta"])
            and not ROZSAH_CISEL.search(x["titul"] + " " + x["veta"])]


def texty(x):
    """Every text and whole number of the page model as 1 string: what build reads when it gets no plan text."""
    if isinstance(x, (dict, list, tuple)):
        return "\n".join(texty(v) for v in (x.values() if isinstance(x, dict) else x))
    return str(x) if isinstance(x, (str, int)) and not isinstance(x, bool) else ""


SLOVA = {
    "cs": {"souhrn": "Máš %d %s, jak s AI vydělávat, %s od toho, s čím začneš hned, po větší výdělek později.",
           "moznost": ("možnost", "možnosti", "možností"), "razena": ("seřazenou", "seřazené", "seřazených"),
           "vic_nez": "víc než %s", "asi": "asi ", "podil": "+ podíl z %s", "na_cil": "na cíl %s",
           "snadne": "snadné", "narocne": "náročné", "vetsi": "větší výdělek", "mensi": "menší výdělek",
           "kdo": ("Pro koho", "Ukázka hotové věci", "Co udělá AI", "Co uděláš ty"),
           "kdo_1": "1 klient ti zaplatí", "kdo_mesic": "1 klient ti každý měsíc zaplatí", "kdo_kus": "1 klient ti zaplatí za 1 kus",
           "kdo_zhlednuti": "Za 1 000 zhlédnutí dostaneš", "kdo_podil": "Z 1 prodeje máš podíl",
           "kolik_klientu": "Kolik klientů budeš mít?", "kolik_kusu": "Kolik %s měsíčně prodáš?", "kusy": "%d %s měsíčně:",
           "obr": "Jak může vypadat: %s", "cta": "Další informace", "odhad": "odhad",
           "bez_ceny": "místní cenu plán zatím nemá", "srovnani": "%s, jen pro srovnání", "kdo_bez": "Cena"},
    "sk": {"souhrn": "Máš %d %s, ako s AI zarábať, %s od toho, s čím začneš hneď, po väčší zárobok neskôr.",
           "moznost": ("možnosť", "možnosti", "možností"), "razena": ("zoradenú", "zoradené", "zoradených"),
           "kroky": ("Pridáš sa do komunity AI Tvůrci.", "Naučíš sa pracovať s Claudom.",
                     "S Claudom vytvoríš prvú ukážku pre klientov.", "Oslovíš prvého klienta pomocou AI.", "Začneš zarábať."),
           "mista": ("Chceš sa naučiť, ako na týchto miestach nájsť kontakty a s AI osloviť ideálnych zákazníkov s touto "
                     "ponukou? Pridaj sa do komunity AI Tvůrci."),
           "vic_nez": "viac ako %s", "asi": "asi ", "podil": "+ podiel z %s", "na_cil": "na cieľ %s",
           "snadne": "ľahké", "narocne": "náročné", "vetsi": "väčší zárobok", "mensi": "menší zárobok",
           "kdo": ("Pre koho", "Ukážka hotovej veci", "Čo urobí AI", "Čo urobíš ty"),
           "kdo_1": "1 klient ti zaplatí", "kdo_mesic": "1 klient ti každý mesiac zaplatí", "kdo_kus": "1 klient ti zaplatí za 1 kus",
           "kdo_zhlednuti": "Za 1 000 zhliadnutí dostaneš", "kdo_podil": "Z 1 predaja máš podiel",
           "kolik_klientu": "Koľko klientov budeš mať?", "kolik_kusu": "Koľko %s mesačne predáš?", "kusy": "%d %s mesačne:",
           "obr": "Ako môže vyzerať: %s", "cta": "Ďalšie informácie", "odhad": "odhad",
           "bez_ceny": "miestnu cenu plán zatiaľ nemá", "srovnani": "%s, len pre porovnanie", "kdo_bez": "Cena"}}
# The calculator's and the code's Czech phrases -> Slovak, the longer first; the period words are the door's.
_SK = tuple(sorted({(c, DVERE["sk"][k]) for k, c in DVERE["cs"].items() if c != DVERE["sk"][k]}, key=lambda x: (-len(x[0]), x))) + (
       ("do 1 měsíce", "do 1 mesiaca"), ("za 1 až 3 měsíce", "o 1 až 3 mesiace"), ("za 3 až 6 měsíců", "o 3 až 6 mesiacov"),
       ("za víc než 6 měsíců", "o viac ako 6 mesiacov"), ("měsíci", "mesiaci"), ("klientů", "klientov"),
       ("klienty", "klientov"), ("zakázek", "zákaziek"), ("zakázky", "zákazky"), ("zakázku", "zákazku"), ("prodejů", "predajov"),
       ("prodeje", "predaje"), ("prodej", "predaj"), ("členů", "členov"), ("členy", "členov"), ("kusů", "kusov"))
_VE = re.compile(r"\bve (?=\d)")


def po_slovensku(text, lang):
    """A short code-written phrase in the page's language; "" and None as None."""
    if not text or lang != "sk":
        return text or None
    for cs, sk in _SK:
        text = re.sub(r"\b%s\b" % cs, sk, text)
    return _VE.sub("v ", text)
