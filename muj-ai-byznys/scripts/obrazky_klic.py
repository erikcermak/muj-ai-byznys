"""The person's OpenRouter key for obrazky.py: saved once with rights 600, read, and its limit.

Invariant: the saved key wins over OPENROUTER_API_KEY, so its own spending limit applies; the key
is never printed, never an argument, and an existing saved key is replaced only after a yes.
"""
import getpass, os, re, sys, tempfile
from decimal import Decimal
from pathlib import Path

from obrazky_openrouter import Stop, _call, _usd, explain

KEY_FILE = Path.home() / ".config" / "muj-ai-byznys" / "openrouter-key"
ME = '"' + str(Path(__file__).resolve().with_name("obrazky.py")) + '"'
WIN = " (ve Windows python místo python3):\n"  # before the command, so the line copies clean


def _secure(path):
    if os.name == "posix":
        os.chmod(path, 0o600)


def load_key():
    """(key, from_env): the saved key wins, so its own limit applies; env only when nothing is saved."""
    if KEY_FILE.is_file():
        _secure(KEY_FILE)
        key = KEY_FILE.read_text(encoding="utf-8").strip()
        if key:
            return key, False
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise Stop("Chybí klíč k OpenRouteru. Ulož ho příkazem" + WIN + "python3 " + ME + " --save-key\n"
                   "Klíč si vytvoříš na https://openrouter.ai/keys")
    return key, True


def save_key(say):
    tty = sys.stdin.isatty()
    if KEY_FILE.is_file():
        if not tty:
            raise Stop("Klíč už je uložený. Nový klíč uložím, až výměnu potvrdíš. Nejdřív spusť tohle" + WIN
                       + "python3 " + ME + " --forget-key\nPotom znovu --save-key.")
        if input("Klíč už je uložený. Přepsat ho novým? (ano/ne): ").strip().lower() not in ("ano", "áno"):
            raise Stop("Nechávám uložený klíč.")
    key = (getpass.getpass("Vlož klíč z OpenRouteru a stiskni Enter (klíč nebude vidět): ") if tty
           else sys.stdin.readline()).strip()
    if not key:
        raise Stop("Klíč nepřišel. Tohle okno asi neumí přijmout vstup.\n"
                   "Otevři Terminál (Mac: Terminál, Windows: PowerShell) a spusť" + WIN
                   + "python3 " + ME + " --save-key")
    if not re.fullmatch(r"sk-or-[A-Za-z0-9_\-]{16,}", key):
        raise Stop("Tohle nevypadá jako klíč z OpenRouteru (začíná „sk-or-“). Nic se neuložilo.")
    status, body = _call("GET", "/key", key, None, 30)
    if status == 401:
        raise Stop("OpenRouter tenhle klíč nezná (401). Zkontroluj ho na "
                   "https://openrouter.ai/keys. Nic se neuložilo.")
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        os.chmod(KEY_FILE.parent, 0o700)
    fd, tmp = tempfile.mkstemp(dir=str(KEY_FILE.parent))  # created 600, swapped in whole
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(key + "\n")
    os.replace(tmp, str(KEY_FILE))
    _secure(KEY_FILE)
    say("Klíč je uložený v " + str(KEY_FILE) + " (jen pro tebe).")
    if status == 200:
        left = _remaining(body)
        say("Klíč funguje." + (" Na klíči zbývá " + _usd(left) + "." if left is not None else ""))
    else:
        say("Ověřit klíč teď nešlo (" + explain(status, body) + "), ale je uložený.")


def forget_key():
    if KEY_FILE.is_file():
        KEY_FILE.unlink()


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
