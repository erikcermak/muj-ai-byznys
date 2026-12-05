"""The ONE budget of the paid pictures (SEC-2, SEC-3): muj-ai-byznys-utrata.json beside the plan, under an exclusive lock.

Every paid call is written at its high estimate BEFORE it is sent (`rezervuj`) and settled at its real price after
(`uhrad`); a call a cut-off run left open keeps counting. Invariant: no call starts unless its high estimate fits both
this run's --max-usd and the plan's ceiling (Rychlý 2 USD, Úplný 6 USD, raised only by obrazky_limit.py). A finished
picture of the same request is never ordered again. Brakes (`proc`): NEZDARY failed pictures in a row, also across runs
of the same plan, and a price over the reserve once the model's real price is known (the first picture teaches it alone).
Only the calls of that 1 round (at most NEZDARY) can still pass the ceiling. Amounts and request hashes only: no key, no plan text.
"""
import contextlib
import hashlib
import json
import os
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

from obrazky_openrouter import Stop, _usd, build_request
from obrazky_pokryti import FOLDERS, OBRAZKY, slozka  # noqa: F401  the plan folder = the budget's folder

UTRATA, ZAMEK = "muj-ai-byznys-utrata.json", ".muj-ai-byznys-utrata.lock"
STROP = {"rychly": Decimal(2), "uplny": Decimal(6)}
CENIK = json.loads(Path(__file__).with_name("obrazky-sceny.json").read_text(encoding="utf-8"))["prices_usd"]
CEKA, HOTOVO, CHYBA = "ceka", "hotovo", "chyba"
NEZDARY, OD = 2, "nezdary_od"  # OD: obrazky_limit.py forgives the failed rows before this one


def strop_rezimu(folder, rychly=False):
    from report.verze import kontrola
    kontrola()
    from stav_planu import PLAN_MD, REZIM, doc, rezim
    plan = folder / PLAN_MD
    return STROP["rychly" if rychly or REZIM not in doc(plan) else rezim(plan)]  # no saved mode: the lower ceiling


@contextlib.contextmanager
def zamek(folder):
    """The OS lock of 1 paid run; it ends with the process, so a killed run never blocks the next one."""
    folder.mkdir(parents=True, exist_ok=True)
    try:
        f = open(folder / ZAMEK, "a+b")
    except OSError:
        raise Stop("Do složky %s nejde zapsat útrata za fotky, tak fotky nekreslím." % folder)
    with f:
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Stop("Fotky k tomuhle plánu už kreslí jiný běh. Počkej, až skončí.")
        yield


def _castka(v):
    d = Decimal(str(v))
    if not d.is_finite() or d < 0:
        raise ValueError(v)
    return d


def _cti(folder):
    """The checked ledger; a damaged one stops, because it can't say what was already paid."""
    p = folder / UTRATA
    try:
        d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"platby": []}
        for x in d["platby"]:
            _castka(x["usd"])
            if x["stav"] not in (CEKA, HOTOVO, CHYBA) or not all(isinstance(x[k], str) for k in ("obrazek", "model", "otisk")):
                raise ValueError(x["stav"])
        _castka(d.get("strop", 0))
        if type(d.get(OD, 0)) is not int:
            raise ValueError(d[OD])
        return d
    except (OSError, ValueError, KeyError, TypeError, AttributeError, InvalidOperation):
        raise Stop("Soubor s útratou za fotky %s nejde přečíst, tak fotky nekreslím." % p)


def _zapis(folder, d):
    fd, tmp = tempfile.mkstemp(dir=str(folder), prefix=".utrata", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, str(folder / UTRATA))
    except OSError:
        Path(tmp).unlink(missing_ok=True)
        raise Stop("Útrata za fotky nejde zapsat do %s, tak další fotky nekreslím." % folder)


def _celkem(d):
    return sum((_castka(x["usd"]) for x in d["platby"]), Decimal(0))


def zvys(folder, usd):
    """Allows `usd` more from now on and forgives the failed pictures so far; only obrazky_limit.py calls it."""
    with zamek(folder):
        d = _cti(folder)
        d["strop"], d[OD] = str(_celkem(d) + usd), len(d["platby"])
        _zapis(folder, d)
        return _celkem(d)


def otisk(s, model, quality):
    """Hash of what is ordered for shot s: the same request = the same picture."""
    r = [build_request(model, s, None, quality), quality, s.get("follow"), s.get("follow_prompt"), s.get("inspiration"),
         s.get("insp_prompt")]
    return hashlib.sha256(json.dumps(r, sort_keys=True, default=str).encode("utf-8")).hexdigest()


class Rozpocet:
    """The open ledger of 1 run; only `otevri` makes one, under the lock."""

    def __init__(self, folder, strop, limit, fotky=lambda: True):  # fotky: read again before every order
        self.folder, self.d, self.fotky = folder, _cti(folder), fotky
        self.strop = max(strop, _castka(self.d.get("strop", 0)))
        self.limit, self.pred = limit, _celkem(self.d)
        self.prvni, self.skok = len(self.d["platby"]), False

    def zbyva(self):
        """USD this run may still spend."""
        total = _celkem(self.d)
        return min(self.limit - (total - self.pred), self.strop - total)

    def nezdary(self):
        """Failed pictures in a row up to now; one of an earlier run counts only when it cost money (no credit, no net and
        a bad key are fixed by the person)."""
        n = 0
        for i in range(len(self.d["platby"]) - 1, max(self.d.get(OD, 0), 0) - 1, -1):
            x = self.d["platby"][i]
            if x["stav"] == HOTOVO:
                break
            n += x["stav"] == CHYBA and (i >= self.prvni or _castka(x["usd"]) > 0)
        return n

    def proc(self):
        """Why no more pictures may be ordered now, or None."""
        if not self.fotky():  # beats any raised ceiling: obrazky_limit.py adds money, never consent the person took back
            return "člověk k tomuhle plánu fotky nechce"
        if self.skok:
            return "fotka stála víc, než byl odhad, nebo OpenRouter neřekl její cenu"
        if self.nezdary() >= NEZDARY:
            return "%d fotky po sobě se nepovedly, další by zase mohly jen stát peníze" % NEZDARY
        return None

    def kolik(self, hi, nejvic):
        """How many calls at `hi` may start at once now, at most `nejvic`."""
        return 0 if self.proc() else max(0, min(nejvic, NEZDARY - self.nezdary(), int(self.zbyva() // hi)))

    def nejvyssi(self, model):
        """Highest price paid for 1 finished picture of the model so far (0 = none yet)."""
        return max((_castka(x["usd"]) for x in self.d["platby"] if x["model"] == model and x["stav"] == HOTOVO), default=Decimal(0))

    def hotova(self, out, s, model, quality):
        """True when the same request already made a picture that is still in `out`."""
        name = self._jmeno(out, s)
        mine = [x for x in self.d["platby"] if x["obrazek"] == name and x["stav"] == HOTOVO]
        same = bool(mine) and mine[-1]["otisk"] == otisk(s, mine[-1]["model"], quality)  # a later model switch never re-buys it
        return same and any(Path(out).glob(s["file"] + ".[pjw]*"))

    def rezervuj(self, out, s, model, quality, usd):
        """Writes the call at its high estimate; returns its number for `uhrad`."""
        if self.proc():
            raise Stop("Zastavuji: %s." % self.proc())
        self.d["platby"].append({"obrazek": self._jmeno(out, s), "model": model, "otisk": otisk(s, model, quality),
                                 "stav": CEKA, "usd": str(usd)})
        _zapis(self.folder, self.d)
        return len(self.d["platby"]) - 1

    def uhrad(self, i, usd, hotovo, znama=True):
        """Settles call i; a known price over its reserve, or no price for a model the price table lacks, stops further calls."""
        x = self.d["platby"][i]
        self.skok = (self.skok or self.nejvyssi(x["model"]) > 0 and Decimal(str(usd)) > _castka(x["usd"])
                     or not znama and x["model"] not in CENIK)
        x.update(stav=HOTOVO if hotovo else CHYBA, usd=str(usd))
        _zapis(self.folder, self.d)

    def over(self, nejmin):
        """Stop when a brake holds, or not even 1 picture for `nejmin` fits the plan's ceiling any more."""
        if not self.fotky():
            raise Stop("Fotky neobjednávám: člověk k tomuhle plánu fotky nechce, obrázky zůstanou nakreslené.")
        if self.proc():
            raise Stop("Další fotky neobjednávám: %s. Zkusit to znovu jde jen na přání člověka: obrazky_limit.py." % self.proc())
        total = _celkem(self.d)
        if self.strop - total < nejmin:
            raise Stop("Limit na fotky k tomuhle plánu je %s a útrata je už %s, další fotka se nevejde. Víc jen na přání "
                       "člověka: obrazky_limit.py." % (_usd(self.strop), _usd(total)))

    @staticmethod
    def _jmeno(out, s):
        p = Path(out).expanduser().resolve()
        return "%s/%s" % (p.name, s["file"]) if p.name in FOLDERS else s["file"]


@contextlib.contextmanager
def otevri(brief, out, rychly=False, limit=STROP["uplny"]):
    folder = slozka(brief, out)
    with zamek(folder):
        from stav_planu import PLAN_MD, fotky
        yield Rozpocet(folder, strop_rezimu(folder, rychly), limit, lambda: fotky(folder / PLAN_MD))
