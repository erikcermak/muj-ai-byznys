"""OpenRouter client for obrazky.py: the only place that talks to the network or holds the key.

POST /api/v1/images (docs: openrouter.ai/docs/guides/overview/multimodal/image-generation);
parameters are filtered per model from the free catalogue /api/v1/images/models/<id>/endpoints;
The key (obrazky_klic.py holds it) is never printed or passed as an argument,
and only goes to paths built here, never to a URL taken from a response. Nothing here raises a
network error: every failure is a status (None = not reached, CERT, 408 timeout, CUT = cut mid-way).
"""
import base64, binascii, http.client, json, re, socket, ssl, time
import urllib.error, urllib.request
from decimal import ROUND_HALF_UP, Decimal

from obrazky_texty import Stop, image_type  # noqa: F401 (Stop re-exported: callers import it from here)

API = "https://openrouter.ai/api/v1"
TIMEOUT_S = 180
# Western image vendors in the free catalogue (2026-11-28); Chinese labs are never used
VENDORS = ("openai/", "google/", "black-forest-labs/", "recraft/", "microsoft/", "krea/", "sourceful/", "x-ai/")
HEADERS = {"User-Agent": "muj-ai-byznys-obrazky/1.0", "X-Title": "muj-ai-byznys"}
CERT, CUT = -1, 499
MAX_IMAGE = 40 * 1024 * 1024


class Failed(Exception):
    """status as _call; cost = USD OpenRouter reported, or None."""
    def __init__(self, status, body, cost=None):
        super().__init__(status)
        self.status, self.body, self.cost = status, body, cost


def maybe_billed(status):
    """True when a failed call may still have been charged (counted at the high estimate)."""
    return status is not None and status != CERT and not (400 <= status < 500 and status not in (408, CUT))


def _call(method, path, key, payload, timeout):
    """(status, JSON or text). Never raises."""
    headers, data = dict(HEADERS), None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(API + path, data=data, headers=headers, method=method)
    if key:
        req.add_unredirected_header("Authorization", "Bearer " + key)  # a redirect never carries the key
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, _parse(resp.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, _parse(e.read())
        except (OSError, http.client.HTTPException):
            return e.code, None
    except urllib.error.URLError as e:  # raised before the request reached OpenRouter
        r = e.reason
        return (CERT if isinstance(r, ssl.SSLCertVerificationError)
                else 408 if isinstance(r, (socket.timeout, TimeoutError)) else None), None
    except (socket.timeout, TimeoutError):
        return 408, None
    except (OSError, http.client.HTTPException):
        return CUT, None


def _parse(raw):
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return raw[:300].decode("utf-8", "replace")


def explain(status, body, model=None):
    """Czech line for a failed call; model None = a key or catalogue call, not an image."""
    err = body.get("error") if isinstance(body, dict) else None
    d = str(err.get("message", "") if isinstance(err, dict) else body or "")[:200]
    if status is None:
        return "Nejde se spojit s OpenRouterem. Zkontroluj internet a zkus to znovu."
    if status == CERT:
        return ("Python nemá certifikáty pro bezpečné spojení. Na Macu otevři Finder ➜ Aplikace ➜ "
                "složku Python 3 a dvakrát klikni na „Install Certificates.command“. Pak to zkus znovu.")
    if status == 0:
        return ("Obrázek se nepodařilo uložit (%s). Zkus to znovu." % body if isinstance(body, str)
                else "Odpověď neobsahovala obrázek. Zkus to znovu.")
    if status == 401:
        return ("Klíč nefunguje (401). Vytvoř nový na https://openrouter.ai/keys "
                "a vlož ho do souboru .env místo starého. Soubor je ve složce skillu, vedle SKILL.md.")
    if status == 402:
        return ("Na OpenRouteru nemáš kredit (402). Dobij ho na "
                "https://openrouter.ai/settings/credits a spusť to znovu.")
    if status == 403:
        return "Generátor tenhle obrázek odmítl (403). Uprav popis v briefu. (" + d + ")"
    if model and (status == 404 or (status == 400 and "model" in d.lower())):
        return ("Model „" + model + "“ OpenRouter nezná. Oprav OPENROUTER_IMAGE_MODEL= v souboru .env ve složce skillu,"
                " prázdný řádek = výchozí model skillu.")
    if status in (408, CUT):
        return (("Spojení se přerušilo." if status == CUT else "OpenRouter neodpověděl do %d s." % TIMEOUT_S)
                + (" OpenRouter ti obrázek mohl i tak naúčtovat. Zkus ho znovu přes --only, případně s --quality medium."
                   if model else " Zkus to za chvíli znovu."))
    if status == 429:
        return "Moc požadavků najednou (429). Počkej minutu a zkus to znovu."
    if status >= 500:
        return ("OpenRouter teď nefunguje (%d)." % status + (" Mohl ti obrázek i tak naúčtovat, proto ho znovu nezkouším. "
                                                         "Zkus to za pár minut přes --only." if model else " Zkus to za pár minut."))
    return "OpenRouter vrátil chybu %d: %s" % (status, d)


def check_model(model):
    """Normalised model id: a plain vendor/name of a Western image vendor (it goes into a catalogue URL)."""
    m = model.strip().lstrip("~").lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9._:-]*", m) or not m.startswith(VENDORS):
        raise Stop(("Model „" + model.strip() + "“" if len(m) < 80 and not m.startswith("sk-") else "Tenhle model") + " nejde: skill kreslí jen s modely firem " + ", ".join(v.rstrip("/") for v in VENDORS)
                   + " (ve tvaru firma/model) a nepoužívá čínské modely. Oprav OPENROUTER_IMAGE_MODEL= v "
                   "souboru .env ve složce skillu, prázdný řádek = výchozí model skillu.")
    return m


def model_params(model):
    """Supported parameters from the free public catalogue; None when offline."""
    status, body = _call("GET", "/images/models/" + check_model(model) + "/endpoints", None, None, 30)
    if status in (400, 404):
        raise Stop(explain(404, body, model))
    if status != 200 or not isinstance(body, dict) or not body.get("endpoints"):
        return None
    return body["endpoints"][0].get("supported_parameters") or {}


def takes_reference(model, params):
    spec = (params or {}).get("input_references")
    return isinstance(spec, dict) and (spec.get("max") or 0) >= 1


def build_request(model, shot, params, quality, ref=None, small=False):
    """ref = data URL of the frame this one follows, else of its inspiration image; only when the model takes references.
    small: JPEG (else WebP) at 85 % when the catalogue lists it, for a page that carries the pictures inside; else PNG."""
    req = {"model": model, "prompt": shot["prompt"], "n": 1}
    if ref and takes_reference(model, params):
        req["prompt"] = shot.get("follow_prompt") or shot["insp_prompt"]
        req["input_references"] = [{"type": "image_url", "image_url": {"url": ref}}]
    if params is None:
        req["aspect_ratio"] = shot["ratio"]
        if model.startswith("openai/"):
            req["quality"] = quality
        return req

    def ok(name, value):
        spec = params.get(name)
        return isinstance(spec, dict) and value in spec.get("values", [value])

    if ok("aspect_ratio", shot["ratio"]):
        req["aspect_ratio"] = shot["ratio"]
    if ok("quality", quality):
        req["quality"] = quality
    elif ok("resolution", "2K"):
        req["resolution"] = "2K"
    listed = (params.get("output_format") or {}).get("values") or []
    lehky = next((f for f in ("jpeg", "webp") if f in listed), None) if small and ok("output_compression", 85) else None
    if lehky:
        req.update(output_format=lehky, output_compression=85)
    elif ok("output_format", "png"):
        req["output_format"] = "png"
    return req


def _fetch(url, cost):
    if not url.startswith("https://"):
        raise Failed(0, "obrázek není na https adrese", cost)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60) as r:
            data = r.read(MAX_IMAGE + 1)
    except (OSError, http.client.HTTPException, ValueError):
        raise Failed(CUT, None, cost)
    if len(data) > MAX_IMAGE:
        raise Failed(0, "obrázek je větší než 40 MB", cost)
    return data


def generate(key, req):
    """One image -> (bytes, media_type, cost). Retries once only on 429 (never billed); raises Failed."""
    for attempt in range(2):
        status, body = _call("POST", "/images", key, req, TIMEOUT_S)
        if status == 429 and attempt == 0:
            time.sleep(8)
            continue
        break
    cost = ((body.get("usage") or {}).get("cost") if isinstance(body, dict) else None)
    if status != 200 or not isinstance(body, dict) or not body.get("data"):
        raise (Failed(status, body, cost) if status != 200  # raw page text is no image detail
               else Failed(0, body if isinstance(body, dict) else None, cost))
    item = body["data"][0] if isinstance(body["data"][0], dict) else {}
    if item.get("b64_json"):
        try:
            data = base64.b64decode(item["b64_json"], validate=True)
        except (binascii.Error, ValueError, TypeError):
            raise Failed(0, "poškozený obrázek", cost)
    elif isinstance(item.get("url"), str):
        data = _fetch(item["url"], cost)
    else:
        raise Failed(0, body, cost)
    media = image_type(data)
    if not media:
        raise Failed(0, "odpověď není PNG, JPEG ani WEBP", cost)
    return data, media, cost


def _usd(v):
    """Display only, 2 decimals; a cost above 0 never shows as 0,00."""
    try:
        d = Decimal(str(v))
        shown = d.quantize(Decimal("0.01"), ROUND_HALF_UP)
        return (format(max(shown, Decimal("0.01")) if d > 0 else shown, "f") + " USD").replace(".", ",")
    except (TypeError, ValueError, ArithmeticError):
        return "?"
