"""The plan's state file muj-ai-byznys-stav.json and its mode (plan 2026-12-02 §4): the only reader and writer, used
through cast.py. {cast: {zkontrolovano, cizi?, odeslano, zastarala?, hotova, zbyva}, "_ceka": [ids printed for chat],
"_konec": {od, kolo, vynechana?}, "rezim": "rychly"|"uplny", "fotky": false = the person said no paid photos}. A missing mode is uplny (old plans, the web runner); a damaged file of a Rychlý
plan is read again from the plan's own markers (H12).
"""
import json, os, re, tempfile
from pathlib import Path

from nacti import UPLNY, Prikaz

STAV, CEKA, KONEC, REZIM, FOTKY = "muj-ai-byznys-stav.json", "_ceka", "_konec", "rezim", "fotky"
REZIMY = {"rychly": "rychlý", UPLNY: "úplný"}
PLAN_MD = "muj-ai-byznys-plan.md"
_RYCHLY = re.compile(r"^<!-- cast: rychly-\S+ -->|^[-*] \*\*Body:\*\* ", re.M)


def _zapis(path, text):
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix="." + path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _z_planu(plan_path, raw):
    """The state of a Rychlý plan whose state file does not parse: every saved part counts as accepted; Úplný: {}."""
    plan = Path(plan_path)
    text = plan.read_text(encoding="utf-8") if plan.is_file() else ""
    if not (_RYCHLY.search(text) or re.search(r'"rezim"\s*:\s*"rychly"', raw)):
        return {}
    ids = re.findall(r"^<!-- cast: (\S+) -->[ \t]*$", text, re.M)
    return {REZIM: "rychly", **{c: {"zkontrolovano": 0, "odeslano": True, "hotova": True} for c in ids}}


def doc(plan_path):
    """The whole state file ({} when missing; a broken entry is dropped, never a crash after a save)."""
    raw = ""
    try:
        raw = Path(plan_path).with_name(STAV).read_bytes().decode("utf-8", "replace")
        d = json.loads(raw)
    except OSError:
        return {}
    except ValueError:  # a damaged file never turns a „no“ to photos back into a yes
        return {**_z_planu(plan_path, raw), **({FOTKY: False} if re.search(r'"fotky"\s*:\s*false', raw) else {})}
    return {k: v for k, v in d.items() if isinstance(v, dict) or k in (CEKA, REZIM, FOTKY)} if isinstance(d, dict) else {}


def polozka(st, na=(), **kw):
    """A chunk's entry after a check: `kw` set, `na` (the parts a failed check names) kept only when there are any."""
    return dict({k: v for k, v in st.items() if k != "na"}, **kw, **({"na": list(na)} if na else {}))


def nejdriv(d, chunks, cast_id):
    """The first chain chunk before `cast_id` (no `when` chunk) whose check failed, else None: it blocks later saves,
    except of a part its findings name (`na`: the fix may belong there). An id outside the chain: None (a wrong command)."""
    if cast_id not in {c["id"] for c in chunks}:
        return None
    for c in chunks:
        if c["id"] == cast_id:
            return None
        st = d.get(c["id"])
        if not c.get("when") and isinstance(st, dict) and st.get("hotova") is False and cast_id not in st.get("na", ()):
            return c["id"]
    return None


def zapis_stav(plan_path, d):
    _zapis(Path(plan_path).with_name(STAV), json.dumps(d, ensure_ascii=False, indent=1) + "\n")


def stav(plan_path):
    """Chunk entries only, in first-save order."""
    return {k: v for k, v in doc(plan_path).items() if isinstance(v, dict) and not k.startswith("_")}


def ceka(d):
    c = d.get(CEKA) or []
    return [c] if isinstance(c, str) else list(c)


def rezim(plan_path=None):
    """The plan's mode from its state file: „rychly“ or „uplny“ (no plan, no file or no key: uplny)."""
    r = doc(plan_path).get(REZIM) if plan_path else None
    return r if r in REZIMY else UPLNY


def fotky(plan_path):
    """False when the person said no paid photos for this plan, or its state file exists but cannot be read."""
    f = Path(plan_path).with_name(STAV)
    try:
        d = json.loads(f.read_bytes().decode("utf-8", "replace")) if f.exists() else {}
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and d.get(FOTKY) is not False


def nastav_fotky(plan_path, value, souhlas=False):
    """Saves the person's ano/ne to paid photos of this plan. `cast.py fotky` takes only „ne“ (it lowers spending);
    „ano“ comes from obrazky_limit.py, outside allowed-tools, so the person approves it. Returns the line to print."""
    if value not in ("ano", "ne"):
        raise Prikaz("fotky jsou ano nebo ne, ne %r" % value)
    if value == "ano" and not souhlas:
        raise Prikaz("fotky zpátky zapne jen člověk: obrazky_limit.py <složka plánu> fotky")
    path = Path(plan_path)
    if path.name != PLAN_MD:
        raise Prikaz("plán se musí jmenovat %s, ne %s" % (PLAN_MD, path.name))
    path.parent.mkdir(parents=True, exist_ok=True)
    d = doc(path)
    d[FOTKY] = value == "ano"
    zapis_stav(path, d)
    return "Fotky: ano" if value == "ano" else "Fotky: ne, k tomuhle plánu žádné placené fotky"


def nastav_rezim(plan_path, value):
    """Makes the plan folder and saves the mode; returns the 1 line `cast.py rezim` prints."""
    if value not in REZIMY:
        raise Prikaz("režim je rychly nebo uplny, ne %r" % value)
    path = Path(plan_path)
    if path.name != PLAN_MD:
        raise Prikaz("plán se musí jmenovat %s, ne %s" % (PLAN_MD, path.name))
    path.parent.mkdir(parents=True, exist_ok=True)
    d, ted = doc(path), rezim(path)
    if value != ted and stav(path):  # the chain and the checks differ per mode: a saved step locks it
        raise Prikaz("Režim už nejde změnit, plán má uložený krok %s. Pokračuj v režimu %s."
                     % (next(iter(stav(path))), REZIMY[ted]))
    d[REZIM] = value
    zapis_stav(path, d)
    return "Režim: %s" % REZIMY[value]
