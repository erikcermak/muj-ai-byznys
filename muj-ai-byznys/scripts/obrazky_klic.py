"""The person's OpenRouter key for obrazky.py: 1 store, ~/.config/muj-ai-byznys/.env (rights 600), and its limit.

Invariant: .env is the only saved key (an older openrouter-key file is moved into it once); OPENROUTER_API_KEY
from the environment is used only when .env has none. The key is never printed, never an argument, never in a
message; messages name the source only.
"""
import getpass, os, re, subprocess, sys, tempfile
from decimal import Decimal
from pathlib import Path

from obrazky_openrouter import Stop, _call, _usd, explain

ENV_FILE = Path.home() / ".config" / "muj-ai-byznys" / ".env"  # survives a reinstall of the skill
KEY_FILE = ENV_FILE.with_name("openrouter-key")  # before 2026-12-02: read once, moved into .env
ENV_NAME = "OPENROUTER_API_KEY"
ENV_TEMPLATE = ("# Klic k OpenRouteru na fotky z generatoru obrazku. Je to volitelne.\n"
                "# Vloz klic hned za rovnitko na poslednim radku a soubor uloz.\n"
                "# Bez klice dostanes plan i nakreslene obrazky, jen ne fotky.\n"
                + ENV_NAME + "=")  # ASCII only, no newline: Notepad leaves the cursor right after „=“
KEY_RE = re.compile(r"sk-or-[A-Za-z0-9_\-]{16,}")
CLAUDE_AI = Path("/mnt/user-data")  # claude.ai's file sandbox (SKILL.md, outputs); no editor, no .env for the person


def _secure(path, mode=0o600):
    if os.name == "posix" and path.exists():
        os.chmod(path, mode)


def _text(path):
    raw = path.read_bytes()
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    return raw.decode(enc, errors="replace")


def env_key():
    """The key in ENV_FILE: the last non-empty OPENROUTER_API_KEY= value, else a line that is a key on its own."""
    try:
        _secure(ENV_FILE)
        lines = _text(ENV_FILE).splitlines()
    except OSError:
        return ""
    named, bare = "", ""
    for line in lines:
        s = line.strip()
        name, sep, value = s.partition("=")
        if sep and name.strip().removeprefix("export ").strip() == ENV_NAME:
            value = value.split(" #", 1)[0].strip().strip("\"'").strip()
            named = value or named
        elif KEY_RE.fullmatch(s.strip("\"'")):
            bare = s.strip("\"'")
    return named or bare


def _write_env(key):
    """Puts `key` on the OPENROUTER_API_KEY= line of ENV_FILE, whole file swapped in, created 600."""
    ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
    _secure(ENV_FILE.parent, 0o700)
    try:
        lines = [l for l in _text(ENV_FILE).splitlines() if l.strip().partition("=")[0].strip() != ENV_NAME
                 and not KEY_RE.fullmatch(l.strip().strip("\"'"))]
    except OSError:
        lines = ENV_TEMPLATE.splitlines()[:-1]
    fd, tmp = tempfile.mkstemp(dir=str(ENV_FILE.parent))
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write("\n".join(lines + [ENV_NAME + "=" + key]) + "\n")
    os.replace(tmp, str(ENV_FILE))
    _secure(ENV_FILE)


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
    """(yes, why_not): a usable key is in .env or the environment; the why names the source, never the value."""
    _migrate()
    key, src = env_key(), "v souboru " + str(ENV_FILE)
    if not key:
        key, src = os.environ.get(ENV_NAME, "").strip(), "v proměnné " + ENV_NAME
    if not key:
        return False, "v souboru " + str(ENV_FILE) + " klíč není"
    if not KEY_RE.fullmatch(key):
        return False, "klíč " + src + " nevypadá celý (má začínat „sk-or-“), zkopíruj ho znovu celý"
    return True, ""


def _editor(path):
    if os.name == "nt":
        cmd = [os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "notepad.exe"), str(path)]
    elif sys.platform == "darwin":
        cmd = ["open", "-t", str(path)]
    elif os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        cmd = ["xdg-open", str(path)]
    else:
        return False  # no screen: never claim the file is open
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=os.name != "nt")
        return True
    except OSError:
        return False


def prepare_env(force_open=False, open_new=True):
    """Creates ENV_FILE from the template when missing (exclusively, 600). Opens it in a text editor when it was just
    made or force_open, and only while it has no key. Returns True when the editor was started."""
    _migrate()
    made = False
    if not ENV_FILE.is_file():
        ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
        _secure(ENV_FILE.parent, 0o700)
        try:
            fd = os.open(str(ENV_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0), 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(ENV_TEMPLATE)
            made = True
        except FileExistsError:
            pass
    if ((made and open_new) or force_open) and not has_key()[0]:
        return _editor(ENV_FILE)
    return False


def load_key():
    """(key, from_env): .env first, then OPENROUTER_API_KEY; a value that is not a whole key stops here."""
    ok, why = has_key()
    if not ok:
        raise Stop("Chybí klíč k OpenRouteru: " + why + ". Vlož ho do souboru " + str(ENV_FILE)
                   + " za OPENROUTER_API_KEY= a soubor ulož.\nKlíč si vytvoříš na https://openrouter.ai/keys")
    key = env_key()
    return (key, False) if key else (os.environ[ENV_NAME].strip(), True)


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
    """Empties the key line of .env (and drops an older key file); True when a key was there."""
    _migrate()
    had = bool(env_key())
    if ENV_FILE.is_file():
        _write_env("")
    return had


def _remaining(body):
    d = (body.get("data") or {}) if isinstance(body, dict) else {}
    vals = [d.get("limit_remaining"), (d.get("effective_budget") or {}).get("remaining_usd")]
    vals = [Decimal(str(v)) for v in vals if v is not None]
    return min(vals) if vals else None


def key_remaining(key):
    """USD left on the key (lower of key limit and active budget); None = no limit set.

    Stops when the key is rejected or OpenRouter is unreachable: no paid call without this check."""
    status, body = _call("GET", "/key", key, None, 30)
    if status != 200:
        raise Stop(explain(status, body))
    return _remaining(body)
