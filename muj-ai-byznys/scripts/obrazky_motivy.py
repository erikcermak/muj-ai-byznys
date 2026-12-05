"""What the 3 Rychlý ads show: the SOLD thing's kind (obrazky_druh `motiv`) in the place of the obor (J4).

motivy(offers) -> {letter: {slug: motiv}}; a motiv = {cast, vec, znak, obor, trapeni, n, scena}: reklama-1 shows the
thing itself (`vec`), reklama-2 the buyer's world (`svet`), pribeh the buyer's result in their own place (`vysledek`).
`vec` is the kresleni/motivy.py drawer (spec `motiv.kresba`), `znak` the kind's icon; no 2 obory of a plan share an obor
icon. `scena` = the same picture in English for a paid photo: never a device (a Rychlý ad has no screen lines), so a
kind text naming one shows its drawn product instead (VEC_FOTO, by drawer), and svet/vysledek drop it; never a stand-in
object (path, flag, calendar).
"""
import re
import unicodedata

import obrazky_druh
from obrazky_texty import DEVICE, shown

CASTI = {"reklama-1": "vec", "reklama-2": "svet", "pribeh": "vysledek"}
# (word stems without diacritics, Lucide icon, the place in English); the first hit wins, so the narrow ones stand first
OBORY = (
    ("oslav|naroz|svatb|svadb|vecir", "gift", "a room decorated for a party with balloons and a wrapped present"),
    ("skolk|predskol|jesl|rodic|rodin|matk|detsk|deti", "baby", "a bright playroom with wooden blocks and toys"),
    ("skol|zapis|trid|uci|uce|zak|student|douc|kurz|lekto|vzdel", "graduation-cap", "a small bright classroom desk with a school bag"),
    ("doprav|logist|kamion|preprav|spedi|dispec|dodav|kuryr", "truck", "a loading yard with a parked white truck in the morning"),
    ("staveb|stavb|remesl|zedn|rekonstr|strech|instal|elektrik", "hard-hat", "a tidy building site with a yellow helmet on a wooden beam"),
    ("e-?shop|zboz|tovar|internetov", "shopping-bag", "a packing table with paper bags and small boxes"),
    ("autoserv|servis|pneu|automob|vozid|taxi", "car", "a clean car workshop with a parked car"),
    ("zub|lekar|ordin|klinik|fyzio|masaz|zdrav|terap", "stethoscope", "a calm bright consulting room"),
    ("kavar|kaviar|cukrar|pekar", "coffee", "a small cafe counter with a cup of coffee"),
    ("restaur|jidl|jedl|gastro|kuchy|hospod|bistr", "utensils", "a set table in a small restaurant"),
    ("kader|salon|kosmet|krasa|nehty|barber|holic", "scissors", "a bright hair salon with a chair and a mirror"),
    ("trener|sport|posil|fitn|joga|jogy", "dumbbell", "a small gym with dumbbells on a mat"),
    ("veter|zvir|zver|psi|psy|pes|pejsk|kocic", "paw-print", "a green park path with a happy dog from behind"),
    ("zahrad|kvet|farm|zemedel|pestit", "sprout", "a garden bed with young green plants"),
    ("hotel|penzion|ubyt|apart|chat|chalup", "bed", "a cosy guest room with a made bed"),
    ("cestov|dovolen|letad|zajezd", "plane", "a packed suitcase by a sunny window"),
    ("realit|nemovit|makler|byt|domac|bydlen|interier|najem", "house", "a family house with a small garden"),
    ("uklid|uprat|cist", "droplets", "a shining clean room with a bucket and gloves"),
    ("uctar|uctov|ucet|dan|financ|pojis|hypot|uver", "receipt", "an office desk with a neat folder of receipts"),
    ("pravn|advok|notar|kancelar|poraden", "briefcase", "a quiet office with a leather briefcase"),
    ("fotogr|foto", "camera", "a photo studio with a camera on a stand"),
    ("hudb|kapel|zpev|spev", "eighth-notes", "a music room with a guitar"),
    ("kolo|kola|cyklo|bicy", "bike", "a bike workshop with a bike on the wall"),
    ("obchod|prodej|predaj|maloob|kramek|butik", "store", "a small shop front in a sunny street"),
    ("vyrob|strojir|prumys|tovarn|dilna|dieln", "wrench", "a tidy workshop with tools on the wall"),
    ("krouz|kruz|klub|spol|komunit|obec|obce", "users", "a bright club room with chairs in a circle"),
)
OBOR_JINAK = (("store", "a small shop front in a sunny street"), ("briefcase", "a quiet office with a leather briefcase"),
              ("users", "a bright meeting room with chairs"), ("handshake", "two people shaking hands by a window"))
_PRISTROJ = re.compile(r",? (?:on|with|from) (?:a|an|the) (?:laptop|phone|tablet)(?: or (?:a )?(?:laptop|phone|tablet))?")
# the product as the drawer draws it, for a kind whose own text names a device; no device, no readable words
VEC_FOTO = {
    "hovor": "a big round answer button sending a live sound wave to a ticked card of the handled request",
    "tok": "an envelope flowing through a small round robot helper into a finished record card with every row ticked",
    "bubliny": "two big speech bubbles floating in the air, a question and a ticked answer",
    "seznam": "a finished record card with every row ticked off",
    "dopis": "an opened envelope with a short letter and one big button card",
    "stranka": "a big floating card with a hero picture, a headline bar and one button",
    "prispevky": "a business card with five gold stars and a big call button",
    "kalendar": "a week grid of booked slots on a floating card, each slot ticked",
}
TRAPENI = (("hled|nevi |nevedi|nenajd", "search"), ("prepis|pis[eiu]|psan|rucne", "pen-tool"), ("zavol|telef|volaj", "phone"),
           ("zakazn|klient|zajemc", "users"), ("zmesk|zapomin|zabud", "bell"), ("korun|kc|eur|€", "banknote"))


def _bez(s):
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _volba(tab, jinak, texty, used):
    """First table row a text names that no earlier obor took, else a spare one."""
    rows = [r[1:] for t in texty for r in tab if re.search(r"(?<![a-z])(?:%s)" % r[0], _bez(t))]
    free = [r for r in rows + list(jinak) + [r[1:] for r in tab] if r[0] not in used]
    used.add(free[0][0])
    return free[0]


def _scena(kind, cast, place):
    m = obrazky_druh.spec(kind)["motiv"]
    t = _PRISTROJ.sub("", m[cast])
    ok = not DEVICE.search(shown(t))  # e-mail, chat, web: the thing itself is a screen
    if cast == "vec":
        return _velke(t if ok else VEC_FOTO.get(m["kresba"], m["vysledek"])) + ", large and sharp in soft daylight"
    return "%s, in %s" % (_velke(t), place) if ok else _velke(place)


def _velke(s):
    return s[:1].upper() + s[1:]


def motivy(offers):
    """offers = [(letter, obor, offer name, kind of the sold thing, problem)] in plan order."""
    out, obory = {}, set()
    for n, (letter, obor, name, kind, problem) in enumerate(offers):
        o = _volba(OBORY, OBOR_JINAK, [obor, name], obory)
        t = next((i for rx, i in TRAPENI if re.search(rx, _bez(problem))), "file-text")
        vec = obrazky_druh.spec(kind)["motiv"]["kresba"]
        out[letter] = {slug: {"cast": c, "vec": vec, "znak": obrazky_druh.glyph(kind), "obor": o[0], "trapeni": t,
                              "n": n % 3, "scena": _scena(kind, c, o[1]) + "."} for slug, c in CASTI.items()}
    return out
