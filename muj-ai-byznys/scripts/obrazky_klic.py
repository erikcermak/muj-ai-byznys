"""The person's OpenRouter key: 1 store, the .env next to SKILL.md (rights 600), and its limit; the same file holds the
image model, OPENROUTER_IMAGE_MODEL= (empty = obrazky-sceny.json's). An empty .env is refilled from the copy in
~/.config/muj-ai-byznys (prepare_env), else takes the key of another install of this skill (obrazky_kopie).

Invariant: a .env is the only key and the only consent to spend; a key in the environment is never used (SEC-6).
The key is never printed, an argument or in a message; messages name the file only.
"""
import getpass, json, os, re, sys, tempfile
from decimal import Decimal
from pathlib import Path

from otevri import otevri
import obrazky_kopie as kopie
from obrazky_openrouter import Stop, _call, _usd, check_model, explain, model_params

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"  # next to SKILL.md, the zip ships it empty
ZALOHA = Path.home() / ".config" / "muj-ai-byznys" / ".env"  # the copy that survives a reinstall; the store before 12-04
KEY_FILE = ZALOHA.with_name("openrouter-key")  # before 2026-12-02: read once, moved into .env
ENV_NAME = "OPENROUTER_API_KEY"
MODEL_NAME = "OPENROUTER_IMAGE_MODEL"
VYCHOZI = json.loads(Path(__file__).with_name("obrazky-sceny.json").read_text(encoding="utf-8"))["model"]
ENV_TEMPLATE = ("# Pis jen hodnotu hned za rovnitko: bez uvozovek, bez zavorek, bez mezer.\n"
                "# Model na fotky z OpenRouteru ve tvaru firma/model. Nech ho, jak je, nebo napis jiny,\n"
                "# treba openai/gpt-image-2. Prazdny radek = vychozi model skillu.\n"
                + MODEL_NAME + "=" + VYCHOZI + "\n"
                "# Klic k OpenRouteru na fotky (volitelne). Zacina sk-or-\n"
                "# Vloz ho hned za rovnitko na poslednim radku a soubor uloz.\n"
                "# Bez klice dostanes plan i nakreslene obrazky, jen ne fotky.\n"
                + ENV_NAME + "=")  # ASCII only, no newline: Notepad leaves the cursor right after „=“
KEY_RE = re.compile(r"sk-or-[A-Za-z0-9_\-]{16,}")
KLIC_NENI = " klíč není"  # has_key's why when no key was ever given: the photo door then says nothing
CLAUDE_AI = Path("/mnt/user-data")  # claude.ai's file sandbox (SKILL.md, outputs); no editor, no .env for the person


def _secure(path, mode=0o600):
    if os.name == "posix" and path.exists():
        os.chmod(path, mode)


def _text(path):
    raw = path.read_bytes()
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    return raw.decode(enc, errors="replace")


def _lines():
    try:
        _secure(ENV_FILE)
        return _text(ENV_FILE).splitlines()
    except OSError:
        return []


def _jmeno(line):
    """NAME of a NAME=value line, `export ` taken off; "" for any other line."""
    n, sep, _ = line.strip().partition("=")
    return n.strip().removeprefix("export ").strip() if sep else ""


def _value(lines, name):
    """The last non-empty NAME= value; quotes and the owner's ["x"] list form are taken off."""
    out = ""
    for line in lines:
        value = line.strip().partition("=")[2]
        if _jmeno(line) == name:
            out = value.split(" #", 1)[0].strip().strip("[]").split(",")[0].strip().strip("\"'").strip() or out
    return out


def env_key(lines=None):
    """The key in ENV_FILE: the last non-empty OPENROUTER_API_KEY= value, else a line that is a key on its own."""
    lines = _lines() if lines is None else lines
    bare = next((s.strip("\"'") for s in reversed([l.strip() for l in lines]) if KEY_RE.fullmatch(s.strip("\"'"))), "")
    return _value(lines, ENV_NAME) or bare


def model():
    """(model id, "tvůj" | "výchozí"): the 1 choice every paid picture uses; a bad id stops the run, never a silent swap."""
    mine = _value(_lines(), MODEL_NAME)
    if KEY_RE.search(mine):  # never echo it: a key pasted 1 line too high
        raise Stop("Na řádku %s= je klíč. Přesuň ho na poslední řádek %s= v %s." % (MODEL_NAME, ENV_NAME, ENV_FILE))
    m = check_model(mine) if mine else VYCHOZI
    return m, "výchozí" if m == VYCHOZI else "tvůj"


def parametry(m, zdroj, say, katalog=model_params):
    """(model, catalogue params); a model OpenRouter no longer has falls back to the default, said once."""
    try:
        return m, katalog(m)
    except Stop:
        if zdroj != "tvůj":
            raise
        say("Model %s už OpenRouter nemá, kreslím výchozím %s. Oprav %s= v %s." % (m, VYCHOZI, MODEL_NAME, ENV_FILE))
        return VYCHOZI, katalog(VYCHOZI)


def nastav_model(m, say):
    """Writes OPENROUTER_IMAGE_MODEL= after the free catalogue knows it; „vychozi“ writes the skill's default."""
    if where() == "claude.ai":
        return say("claude.ai")
    m = "" if m.strip().lower() in ("vychozi", "výchozí", "") else check_model(m)
    if m and model_params(m) is None:
        raise Stop("Katalog OpenRouteru teď neodpovídá, model jsem neuložil. Zkus to za chvíli znovu.")
    m = m or VYCHOZI
    ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
    old = _lines() if ENV_FILE.exists() else ENV_TEMPLATE.splitlines()
    i = next((j for j, l in enumerate(old) if _jmeno(l) == MODEL_NAME), None)
    lines = [l for l in old if _jmeno(l) != MODEL_NAME]
    if i is None:
        i = next((j for j, l in enumerate(lines) if _jmeno(l) == ENV_NAME), len(lines))
    _swap(lines[:i] + [MODEL_NAME + "=" + m] + lines[i:])
    say("Obrázky teď kreslí %s." % (VYCHOZI + " (výchozí model skillu)" if m == VYCHOZI else m + " (tvůj model)"))


def _write_env(key, path=None):
    """Puts `key` on the OPENROUTER_API_KEY= line of ENV_FILE and its copy (or only `path`), whole file swapped in, 600."""
    try:
        lines = [l for l in _text(path or ENV_FILE).splitlines() if _jmeno(l) != ENV_NAME
                 and not KEY_RE.fullmatch(l.strip().strip("\"'"))]
    except OSError:
        lines = ENV_TEMPLATE.splitlines()[:-1]
    _swap(lines + [ENV_NAME + "=" + key], path and (path,))


def _cizi(path):
    key = env_key(_text(path).splitlines())
    return key if KEY_RE.fullmatch(key) else ""


def _swap(lines, files=None):
    """Swaps the whole file in at once (600), by default into .env and its copy."""
    for path in files or (ENV_FILE, ZALOHA):
        path.parent.mkdir(parents=True, exist_ok=True)
        if path == ZALOHA:
            _secure(path.parent, 0o700)
        fd, tmp = tempfile.mkstemp(dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, str(path))
        except BaseException:
            Path(tmp).unlink(missing_ok=True)  # never a stray copy of the key
            raise
        _secure(path)


def _plny(lines):
    return bool(env_key(lines) or _value(lines, MODEL_NAME).lower() not in ("", VYCHOZI))


def _obnov():
    """A new version's zip brings an empty .env: the copy fills it back; a filled .env refreshes the copy."""
    try:
        mine, copy = _lines(), (_text(ZALOHA).splitlines() if ZALOHA.is_file() else [])
        if not _plny(mine) and _plny(copy):
            _swap(copy)
        elif _plny(mine) and mine != copy:
            _swap(mine, (ZALOHA,))
    except OSError:
        pass


def _migrate():
    """An older saved key file moves into .env once (only when .env has no key), then is deleted."""
    if not KEY_FILE.is_file():
        return
    try:
        old = KEY_FILE.read_text(encoding="utf-8", errors="replace").strip()
        if old and not env_key():
            _write_env(old)
        KEY_FILE.unlink()
    except OSError:
        pass


def where():
    """'claude.ai' in claude.ai's sandbox, else 'claude-code'."""
    return "claude.ai" if CLAUDE_AI.is_dir() else "claude-code"


def has_key():
    """(yes, why_not): a usable key is in .env; the why names the source, never the value."""
    _migrate()
    cizi = "" if env_key() else kopie.prevezmi(ENV_FILE.parent, _cizi, _write_env)
    if cizi:
        return False, cizi
    key, src = env_key(), "v souboru " + str(ENV_FILE)
    if not key:
        spatne = KEY_RE.search(_value(_lines(), MODEL_NAME))
        return False, src + (" je klíč na řádku %s=, přesuň ho na poslední řádek %s=" % (MODEL_NAME, ENV_NAME) if spatne else KLIC_NENI)
    if not KEY_RE.fullmatch(key):
        return False, "klíč " + src + " nevypadá celý (má začínat „sk-or-“), zkopíruj ho znovu celý"
    return True, ""


def _editor(path):
    return otevri(path, text=True)


def prepare_env(force_open=False, open_new=True):
    """Makes ENV_FILE from the template when missing (exclusively, 600); opens it in an editor when just made or
    force_open, only while it has no key. True when the editor started."""
    _migrate()
    made = False
    if not ENV_FILE.is_file():
        try:
            fd = os.open(str(ENV_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(ENV_TEMPLATE)
            made = True
        except FileExistsError:
            pass
    _obnov()
    if ((made and open_new) or force_open) and not has_key()[0]:
        return _editor(ENV_FILE)
    return False


def load_key():
    """The key from .env; a value that is not a whole key stops here."""
    ok, why = has_key()
    if not ok:
        raise Stop("Chybí klíč k OpenRouteru: " + why + ". Vlož ho do souboru " + str(ENV_FILE)
                   + " za OPENROUTER_API_KEY= a soubor ulož.\nKlíč si vytvoříš na https://openrouter.ai/keys")
    return env_key()


def save_key(say):
    """A key the person pasted in chat, read from stdin (never argv), checked, then written into .env."""
    tty = sys.stdin.isatty()
    key = (getpass.getpass("Vlož klíč z OpenRouteru a stiskni Enter (klíč nebude vidět): ") if tty
           else sys.stdin.readline()).strip()
    if not key:
        raise Stop("Klíč nepřišel. Vlož ho do souboru " + str(ENV_FILE) + " za OPENROUTER_API_KEY= a soubor ulož.")
    if not KEY_RE.fullmatch(key):
        raise Stop("Tohle nevypadá jako klíč z OpenRouteru (začíná „sk-or-“). Nic se neuložilo.")
    status, body = _call("GET", "/key", key, None, 30)
    if status == 401:
        raise Stop("OpenRouter tenhle klíč nezná (401). Zkontroluj ho na "
                   "https://openrouter.ai/keys. Nic se neuložilo.")
    _write_env(key)
    say("Klíč je uložený v " + str(ENV_FILE) + " (jen pro tebe).")
    if status == 200:
        left = _remaining(body)
        say("Klíč funguje." + (" Na klíči zbývá " + _usd(left) + "." if left is not None else ""))
    else:
        say("Ověřit klíč teď nešlo (" + explain(status, body) + "), ale je uložený.")


def forget_key():
    """Empties the key in .env, its copy and every other install (or it comes back); True when one was there."""
    _migrate()
    _obnov()
    had = bool(env_key())
    if ENV_FILE.is_file() or ZALOHA.is_file():
        _write_env("")
    for f in [d / ".env" for d in kopie.instalace(ENV_FILE.parent)]:
        try:
            if env_key(_text(f).splitlines()):
                had = _write_env("", f) or True
        except OSError:
            pass
    return had


def _remaining(body):
    d = (body.get("data") or {}) if isinstance(body, dict) else {}
    vals = [d.get("limit_remaining"), (d.get("effective_budget") or {}).get("remaining_usd")]
    vals = [Decimal(str(v)) for v in vals if v is not None]
    return min(vals) if vals else None


def key_remaining(key):
    """USD left (lower of key limit and active budget), None = no limit; Stop (with .status) when the key is rejected
    or OpenRouter unreachable: no paid call without this check."""
    status, body = _call("GET", "/key", key, None, 30)
    if status != 200:
        s = Stop(explain(status, body))
        s.status = status
        raise s
    return _remaining(body)
