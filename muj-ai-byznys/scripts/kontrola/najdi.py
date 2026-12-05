"""The save door behind stranka.py: fetch pages in parallel, save them, find sentences, write evidence rows.

najdi(urls, vety, slozka, trh) -> Vysledek, never raises (`trh`: the buyer's 2-letter market, on each new row);
radky(v) -> printed lines; kod(v) -> exit code. Writes hold an OS lock on <slozka>/.zamek: pages saved as they come,
then 1 evidence pass in URL order (exact, then shoda.veta); evidence.jsonl has no other writer, ids go on after the
highest E-number. A page in index.json is never fetched again (old quotes stay valid).
"""
import datetime, json, os, queue, re, socket, tempfile, threading, time
from collections import namedtuple
from contextlib import contextmanager, suppress
from pathlib import Path

from adresy import klic
import shoda

SLOZKA = "muj-ai-byznys-zdroje"
NEPRELOZENO = "adresu nejde přeložit"
CAS = "vypršel čas 10 s"
SITOVE = (NEPRELOZENO, "spojení selhalo", CAS)
SIT_TEST = "example.com"  # tells a mistyped host from no network
MAX_SOUBEZNE, DOBEH_S = 8, 2.0
ZAMEK, ZAMEK_CEKA_S = ".zamek", 10.0
ZAMCENO = "složka zdrojů je zamčená jiným zápisem, zkus to znovu"
DUKAZY = "evidence.jsonl"
BEZ_SITE = "bez-site.txt"  # the last fetch found no network; V1 takes „Doplníš:“ (zdroj.py)
Veta = namedtuple("Veta", "text id citace url podobne")  # id None: not found; url: after redirects
Vysledek = namedtuple("Vysledek", "urls stranky vety bez_site slozka chyba")  # chyba: the evidence write failed


def najdi(urls, vety=(), slozka=SLOZKA, trh=None):
    """Save `urls` and look for each of `vety` on them (first URL wins): 1 evidence row per hit, a repeat keeps its id."""
    import stranka
    urls, folder = list(urls), Path(slozka)
    vety = [shoda.cisty(v).strip() for v in vety]
    got = [_ulozena(folder, u) for u in urls]
    bez = Vysledek(urls, got, [Veta(v, None, None, None, []) for v in vety], True, str(slozka), None)
    if (folder / BEZ_SITE).exists() and not any(got) and not _sit_jde():
        got[:] = [{"ok": False, "error": BEZ_SITE}] * len(urls)
        return bez  # known outage (claude.ai): 1 probe, no fetch per URL
    _stahni_vse(stranka, folder, urls, got)
    pages = [dict(r, od=u) for u, r in zip(urls, got) if r.get("ok")]
    if urls and not pages and all(r.get("error", "").startswith(SITOVE) for r in got) and not _sit_jde():
        _sit(folder, False)
        return bez
    if any(r.get("ok") and not r.get("driv") for r in got):
        _sit(folder, True)
    found, chyba = [None] * len(vety), None
    if vety and pages:
        hits = [_hledej(v, pages) for v in vety]  # before the lock: the near search may take seconds
        try:
            with _zamek(folder):
                found = _zapis_dukazy(folder, hits, trh)
        except TimeoutError:
            chyba = ZAMCENO
        except (OSError, ValueError) as e:
            chyba = "zápis selhal (%s)" % type(e).__name__
    texts = [(r["url"], r["text"]) for r in pages]
    out = [Veta(v, *f, []) if f else Veta(v, None, None, None, shoda.podobne(v, texts)) for v, f in zip(vety, found)]
    return Vysledek(urls, got, out, False, str(slozka), chyba)


def radky(v):
    """1 line per page, 1 per sentence (+ ≤ 2 near sentences), page text cleaned."""
    if v.bez_site:
        return ["BEZ SÍTĚ"]
    import stranka
    c, out = shoda.cisty, []
    for url, r in zip(v.urls, v.stranky):
        if r.get("ok"):
            how = " (uložená dřív)" if r.get("driv") else " (zkrácená)" if r.get("truncated") else ""
            out.append(c("ULOŽENO %s → %s/%s%s" % (url, v.slozka, r["soubor"], how)))
        else:
            out.append(c("NEJDE %s: %s" % (url, r.get("error") or r.get("status"))))
    if v.chyba:
        out.append("NEJDE %s: %s" % (DUKAZY, v.chyba))
    for s in v.vety:
        if s.id:
            out.append("NAŠEL „%s“ → %s (%s): „%s“" % (c(s.text), s.id, c(s.url), c(s.citace)))
        else:
            out.append("NENÍ „%s“" % c(s.text))
            out.extend("  podobné: „%s“ (%s)" % (c(t), c(u)) for u, t in s.podobne)
    return out


def kod(v):
    """0 when every page was saved and every sentence found, else 1."""
    return 0 if all(r.get("ok") for r in v.stranky) and all(s.id for s in v.vety) and not v.chyba else 1


def _stahni_vse(stranka, folder, urls, got):
    """Fetch the None slots of `got` on daemon threads, saving each page as it comes; a hung one costs itself."""
    todo, q, sem = [i for i, r in enumerate(got) if r is None], queue.Queue(), threading.Semaphore(MAX_SOUBEZNE)

    def run(i):
        with sem:
            try:
                r = stranka.fetch(urls[i])
                n = len(r.get("text", "").strip()) if r.get("ok") else 0
                if r.get("ok") and n < stranka.MIN_TEXT_CHARS:
                    r = dict(r, ok=False, error="stránka skoro nemá text (%d znaků), asi ji skládá JavaScript: cituj "
                             "jinou" % n)
            except Exception as e:  # noqa: BLE001  a page never takes the call down
                r = {"ok": False, "url": urls[i], "error": "spojení selhalo (%s)" % type(e).__name__}
            q.put((i, r))
    for i in todo:
        threading.Thread(target=run, args=(i,), daemon=True).start()
    end = time.monotonic() + stranka.DEADLINE_S * -(-len(todo) // MAX_SOUBEZNE) + DOBEH_S
    for _ in todo:
        try:
            i, r = q.get(timeout=max(0.0, end - time.monotonic()))
        except queue.Empty:
            break
        got[i] = _uloz(stranka, folder, urls[i], r) if r.get("ok") else r
    for i in todo:
        got[i] = got[i] or {"ok": False, "url": urls[i], "error": CAS}


def _uloz(stranka, folder, url, r):
    try:
        with _zamek(folder):
            key = klic(url)
            name = stranka.soubor(key)
            path = folder / name
            if path.resolve().parent != folder.resolve():
                raise ValueError("soubor mimo složku zdrojů")
            _napis(path, r["text"])
            index = _index(folder)
            entry = {"soubor": name, "stazeno": _dnes().isoformat(), "url": r["url"],
                     "zkraceno": bool(r.get("truncated") or r.get("cut_at_1mb"))}
            index.update(dict.fromkeys({key, klic(r["url"])}, entry))
            _napis(folder / "index.json", json.dumps(index, ensure_ascii=False, indent=1))
        return dict(r, klic=key, soubor=name)
    except TimeoutError:
        return dict(r, ok=False, error=ZAMCENO)
    except (OSError, ValueError) as e:
        return dict(r, ok=False, error="zápis selhal (%s)" % type(e).__name__)


def _ulozena(folder, url):
    """The saved page of `url` as a fetch result marked `driv`, or None."""
    import stranka
    e = _index(folder).get(klic(url))
    try:
        path = (folder / str(e["soubor"])).resolve()
        if path.parent != folder.resolve():
            return None
        text = shoda.cisty(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, TypeError, KeyError):
        return None
    if len(text.strip()) < stranka.MIN_TEXT_CHARS:
        return None
    return {"ok": True, "driv": True, "url": str(e.get("url") or url), "text": text, "soubor": e["soubor"],
            "klic": klic(url), "truncated": bool(e.get("zkraceno"))}


def _index(folder):
    try:
        index = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}  # missing or corrupt: rebuilt from the pages saved next
    return index if isinstance(index, dict) else {}


def _dnes():
    return datetime.date.today()


def _sit(folder, jde):
    """Sets (or, once a page is fetched again, clears) the no-network flag; a failed write never fails the call."""
    if jde and not (folder / BEZ_SITE).exists():
        return
    with suppress(OSError, TimeoutError), _zamek(folder):
        if jde:
            (folder / BEZ_SITE).unlink(missing_ok=True)
        else:
            _napis(folder / BEZ_SITE, _dnes().isoformat() + "\n")


def _sit_jde():
    """DNS and a 3 s TCP connect to SIT_TEST: an answering resolver is not yet a network."""
    try:
        addr = socket.getaddrinfo(SIT_TEST, 443, type=socket.SOCK_STREAM)[0][4][:2]
        socket.create_connection(addr, timeout=3).close()
        return True
    except OSError:
        return False


@contextmanager
def _zamek(folder):
    """flock/msvcrt on <folder>/.zamek (dies with its process); TimeoutError after ZAMEK_CEKA_S. Never unlinked: 2
    writers would lock 2 files."""
    folder.mkdir(parents=True, exist_ok=True)
    fd = os.open(folder / ZAMEK, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        end = time.monotonic() + ZAMEK_CEKA_S
        while not _zamkni(fd, True):
            if time.monotonic() > end:
                raise TimeoutError(ZAMCENO)
            time.sleep(0.02)
        try:
            yield
        finally:
            _zamkni(fd, False)
    finally:
        os.close(fd)


def _zamkni(fd, on):
    try:
        if os.name == "nt":
            import msvcrt
            os.lseek(fd, 0, 0)
            msvcrt.locking(fd, msvcrt.LK_NBLCK if on else msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB if on else fcntl.LOCK_UN)
        return True
    except OSError:
        return False


def _napis(path, text):
    """Atomic write through a unique temp file: a reader never sees half a file."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        for i in range(5):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:  # Windows: a reader may hold it briefly
                if i == 4:
                    raise
                time.sleep(0.1)
    finally:
        with suppress(FileNotFoundError):
            os.remove(tmp)


ID_RE = re.compile(r'"id"\s*:\s*"[eE](\d+)"')


def _hledej(veta, pages):
    """(page, row) of the first page holding `veta`: exact on every page first, so a near copy never hides an exact one."""
    import dukazy  # lazy: dukazy imports this module
    return next(((r, x) for volne in (False, True) for r in pages
                 for x in [dukazy.radek_ze_stranky(veta, r["url"], r["text"], volne)] if x), None)


def _zapis_dukazy(folder, hits, trh=None):
    """[(id, citace, url) | None] per `_hledej` hit, reusing a row already there. A new row keeps the asked URL as
    `od` after a redirect and the buyer's `trh`; each market gets its own row of a quote."""
    import dukazy
    path = folder / DUKAZY
    if path.is_symlink():
        raise OSError("evidence.jsonl je odkaz")
    old_text = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    rows = [r for r in dukazy.nacti_dukazy(path) if dukazy.VADNY not in r]
    have = {(klic(r["url"]), dukazy.norm(r["citace"]), r.get("trh")): r.get("id") for r in rows}
    next_id = max([int(n) for n in ID_RE.findall(old_text)] + [0]) + 1
    new, out = [], []
    for hit in hits:
        if not hit:
            out.append(None)
            continue
        od = {"od": hit[0]["od"]} if klic(hit[0]["od"]) != klic(hit[1]["url"]) else {}
        hit = dict(id=None, **hit[1], **od, **({"trh": trh} if trh else {}), videno=_dnes().strftime("%Y-%m"))
        key = (klic(hit["url"]), dukazy.norm(hit["citace"]), trh)
        if key not in have:
            have[key] = hit["id"] = "E%d" % next_id
            next_id += 1
            new.append(hit)
        out.append((have[key] or "bez id", hit["citace"], hit["url"]))
    if new:
        sep = "" if not old_text or old_text.endswith("\n") else "\n"
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o644)
        with os.fdopen(fd, "a", encoding="utf-8", newline="\n") as f:
            f.write(sep + "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in new))
    return out

