"""Text rules for brief v2: tokens that must come from the offer, words that may never be shown,
person and business names, and the demo HTML scan. Pure functions, no network code; also home of the
shared `Stop` error and the image-type sniff, so the free SVG path never loads obrazky_openrouter.
"""
import json, re, sys, unicodedata
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "kontrola"))
from tvary import castky  # noqa: E402  the one amount parser (contract C3)
from obrazky_druh import tvrzeni  # noqa: E402

MAGIC = ((b"\x89PNG\r\n\x1a\n", "image/png"), (b"\xff\xd8\xff", "image/jpeg"))


class Stop(Exception):
    pass


def image_type(data):
    """media type from the first bytes, None when it is not PNG, JPEG or WEBP."""
    for magic, media in MAGIC:
        if data.startswith(magic):
            return media
    return "image/webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else None

LETTERS = {"cs": set("áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ"), "sk": set("áäčďéíĺľňóôŕšťúýžÁÄČĎÉÍĹĽŇÓÔŔŠŤÚÝŽ")}
_END = r"(?:u|e|em|ou|y|a|i|ovi|ům|ech|om|ov)?"
# Czech-visible text: stems + case endings (Facebooku, Googlem); English scene: whole words only
CS_BRANDS = re.compile(r"\b(?:facebook|instagram|meta|appl|iphon|ipad|macbook|googl|android|whatsapp|messenger|"
                       r"tiktok|youtub|linkedin|microsoft|samsung|viber|telegram|sms|chatgpt|openai|booking|"
                       r"gmail|outlook|airbnb|wolt|uber)" + _END + r"\b", re.I)
EN_BRANDS = re.compile(r"\b(?:facebook|instagram|meta|apple|iphone|ipad|macbook|google|android|whatsapp|tiktok|"
                       r"youtube|linkedin|microsoft|samsung|viber|telegram|sms|chatgpt|openai|gmail|airbnb|wolt|"
                       r"uber|booking\.com)\b", re.I)
BANNED = re.compile(r"vrac|vrác|vrát|peníze\szpět|peniaze\sspäť|lorem|ipsum|[★☆⭐]|recenz|hodnocen|hodnoten|"
                    r"n[ae]jlepš|spokoj(?:en|n)", re.I)
_NUM = r"\d{1,3}(?:[ .]\d{3})+(?:,\d+)?|\d+(?:[,.]\d+)?"
_CUR = r"(?:Kč|CZK|€|EUR)"
MONEY = re.compile(r"(?:%s) ?(?:,- ?)?%s|%s ?(?:%s)" % (_NUM, _CUR, _CUR, _NUM))
# a multiplier is a comparison (3× víc); 70 × 100 cm and 2x lak are not
_MORE = r"(?= ?(?:víc|více|viac|vyšší|vyššie|rychleji|rýchlejšie|méně|menej|levněji|lacnejšie|tolik|toľko)\b)"
OTHER = re.compile(r"(?:%s) ?%%|(?:%s) ?(?:×|x|krát)%s" % (_NUM, _NUM, _MORE))
TIMES = re.compile(r"(\d+(?:,\d+)?) ?(?:×|x|krát)")
_DEVICE = (r"screens?|displays?|chats?|apps?|e-?mails?|websites?|homepages?|widgets?|inbox|dashboards?|notifications?|"
           r"laptops?|(?:smart)?phones?|tablets?|monitors?")
# DEVICE: a lit screen (ads draw the device and its screen lines); SCREEN also counts printed pages and messages.
# Search them in shown(scene): „no screens“ must not turn a photo ad into a device ad.
DEVICE = re.compile(r"\b(?:%s)\b" % _DEVICE, re.I)
SCREEN = re.compile(r"\b(?:%s|pages?|messages?)\b" % _DEVICE, re.I)
_NEGATED = re.compile(r"\b(?:no|without)\b[^.,;]*", re.I)


def shown(scene):
    """An English scene without its negated parts („no screens in view“, „without a laptop or phone“)."""
    return _NEGATED.sub("", scene)


_SLOVA = json.loads(Path(__file__).with_name("obrazky-slova.json").read_text(encoding="utf-8"))
AI_PHRASES = {k: re.compile(r"(?<!\w)(?:%s)" % "|".join(map(re.escape, sorted(v, key=len, reverse=True))), re.I)
              for k, v in _SLOVA.items() if k in ("cs", "sk")}


def norm(s):
    return re.sub(r"[   ]", " ", s)


def tokens(s):
    """Money, percent and multiplier tokens that must come verbatim from the offer."""
    return MONEY.findall(norm(s)) + OTHER.findall(norm(s))


CENTS = re.compile(r"\d[.,](\d{1,2})(?![\d\u00a0 ]*\d)")  # „19,90 €“: castky keeps whole units only (needs F2b)


def amount(token):
    """(Decimal, currency code) of a money token, read by kontrola/tvary.castky, cents kept; (None, None) if none."""
    found = castky(norm(token))
    if not found:
        return None, None
    c = CENTS.search(found[0].raw) if not re.search(r"tis|k\b", found[0].raw) else None
    return Decimal(found[0].hodnota) + (Decimal(c.group(1).ljust(2, "0")) / 100 if c else 0), found[0].mena


LINE_MAX = 60


def words(texts):
    """Words on an image; an amount like 9 900 Kč is 1 word."""
    return sum(len(MONEY.sub("0", norm(str(t))).split()) for t in texts)


# the ONE exception to the star and review ban (owner Q1 2026-12-04): text on a way screenshot, mode „plocha“
PLOCHA_OK = re.compile(r"[★☆⭐–]|recenz|hodnocen|hodnoten", re.I)  # „Předmět – náhled“ is how a mail list reads


def check(where, s, lang, mode, err, lines=False, allow=()):
    """mode cs = shown Czech or Slovak text, en = English scene or role, about = English mood fields, plocha = text on a way
    screenshot: cs rules, but star glyphs, the dash – and the words recenze/hodnocení pass and `allow` (its fixed UI words) passes whole;
    lines = an ad or post text: short lines and single empty lines allowed."""
    if not isinstance(s, str) or (mode == "plocha" and s in allow):
        return
    if mode == "plocha":
        return check(where, PLOCHA_OK.sub("", s), lang, "cs", err, lines)
    if '"' in s or "\r" in s or ("\n" in s and not lines):
        err.append("%s: bez rovných uvozovek \" a bez nových řádků, použij „…“" % where)
    if lines and ("\n\n\n" in s.strip() or any(len(x) > LINE_MAX for x in s.split("\n"))):
        err.append("%s: řádek nejvýš %d znaků, mezi bloky 1 prázdný řádek" % (where, LINE_MAX))
    brands = CS_BRANDS if mode == "cs" else EN_BRANDS if mode == "en" else None
    for m in (brands.findall(s) if brands else []) + BANNED.findall(s):
        err.append("%s: zakázané slovo „%s“ (značky, SMS, vracení peněz, hvězdičky, recenze, "
                   "„nejlepší“, „spokojený“, lorem)" % (where, m))
    if mode != "cs":
        return
    if tvrzeni(s):  # a real platform on a picture is only the place, never this business's partner or endorser
        err.append("%s: „%s“: platforma tu není partner ani nikoho nedoporučuje, je jen místo" % (where, tvrzeni(s)))
    if "–" in s or "—" in s:
        err.append("%s: bez pomlček – a —, rozděl větu nebo dej čárku" % where)
    for m in sorted({m.lower() for m in AI_PHRASES[lang].findall(norm(s))}):
        err.append("%s: fráze „%s“ zní jako AI, napiš to obyčejně (texty-obrazku.md)" % (where, m))
    bad = {c for c in s if unicodedata.category(c).startswith("L") and not c.isascii() and c not in LETTERS[lang]}
    if bad:
        err.append("%s: písmena mimo %s: %s" % (where, "češtinu" if lang == "cs" else "slovenštinu", "".join(sorted(bad))))


def cizi_cisla(s, plan):
    """Numbers in s that the plan text never has (18 000 = 18000); a way screenshot shows only the plan's own numbers."""
    def vsechna(t):
        return {re.sub(r"[ .\u00a0\u202f]", "", x).replace(",", ".") for x in re.findall(_NUM, norm(t))}
    return sorted(vsechna(s) - vsechna(plan))


def _own(w, own):
    return any(w == o or (len(o) > 3 and w[:len(o) - 1] == o[:-1]) for o in own)


def names(s, own):
    """Capitalised words inside a sentence (Nováková, u Lípy): names; own = words of the person's own names, and
    own phrases (a part or bonus name like „Co přinést do banky“) that pass as a whole wherever they stand."""
    found, text = [], norm(str(s))
    for p in sorted((o for o in own if " " in o.strip()), key=len, reverse=True):
        text = re.sub(r"(?<!\w)%s(?!\w)" % r"\s+".join(map(re.escape, p.split())), "ok", text)
    for line in text.split("\n"):  # every line of an ad text starts fresh
        found += _names(line, own)
    return found


def _names(s, own):
    found, start = [], True
    for tok in norm(s).split():
        w = tok.strip(".,!?:;…“”„()")
        if tok[:1] in "„(":
            start = True
        if (w[:1].isupper() and not start and not w.isupper() and not _own(w, own) and w != "Kč"
                and not any(c.isdigit() for c in w)):
            found.append(w)
        start = tok[-1:] in ".!?:;…" or not any(c.isalnum() for c in tok)
    return found


EMOJI, BLOCKS = "💰🛡⏳✅", (("💰", "price"), ("🛡", "guarantee"), ("⏳", "scarcity"))


def flat(s):
    """Text for word-for-word comparison: any line breaks or spaces count as 1 space."""
    return " ".join(norm(str(s)).replace("\ufe0f", "").split())


def check_copy(where, text, kind, offer, err):
    """An ad or post text in the format of texty-obrazku.md (text reklamy a příspěvku); returns its hook."""
    bl = [[x.strip() for x in b.split("\n")] for b in re.split(r"\n[ \t]*\n", text.strip())]
    hook = flat("\n".join(bl[0]))
    if not hook.endswith("?"):
        err.append(where + ": 1. blok je háček, otevřená otázka, která končí „?“")
    lines = [x for b in bl for x in b]
    if any(c in x[1:] for x in lines for c in EMOJI):
        err.append(where + ": emoji 💰 🛡️ ⏳ ✅ stojí jen na začátku řádku")
    if any(b[0][:1] in EMOJI[:3] and any(x[:1] in EMOJI for x in b[1:]) for b in bl):
        err.append(where + ": emoji je jen na 1. řádku bloku 💰, 🛡️ nebo ⏳, další řádky bloku jsou bez něj")
    n = sum(x.startswith("✅") for x in lines)
    if kind in ("ad", "package") and not 2 <= n <= 4:
        err.append(where + ": počet řádků s ✅ je %d, patří sem 2 až 4 odrážky s částmi nabídky" % n)
    for emo, f in BLOCKS:
        v = offer.get(f) if isinstance(offer, dict) else None
        if isinstance(v, str) and v.strip() and not any(
                b[0].startswith(emo) and flat(v) in flat("\n".join(b)) for b in bl):
            err.append(where + ": blok %s nese doslova „%s“ z nabídky" % (emo, v))
    return hook
