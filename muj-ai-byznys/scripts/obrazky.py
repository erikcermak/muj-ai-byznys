#!/usr/bin/env python3
"""Obrázky k nabídce: zdarma jako SVG bez klíče (výchozí), nebo přes OpenRouter vlastním klíčem (jen Claude Code).

  python3 obrazky.py brief.json --kresli svg [--dry-run] [--out SLOŽKA] [--only SLUG]   SVG zdarma, bez klíče a sítě
  python3 obrazky.py muj-ai-byznys-obrazky                         SVG všech nabídek a/, b/, c/ najednou
  python3 obrazky.py --kresli gpt brief.json [--dry-run] [--only SLUG] [--max-usd 6] [--out SLOŽKA]
  python3 obrazky.py --save-key | --forget-key                     klíč ze vstupu (práva 600) / smaže uložený klíč
  python3 obrazky.py --klic [--otevri]                             založí .env na klíč, poprvé (s --otevri vždy) ho otevře
  python3 obrazky.py --nastav-model firma/model | vychozi          model obrázků v .env (OPENROUTER_IMAGE_MODEL) pro všechny fotky
  python3 obrazky.py --ma-klic                                     „ano“, „ne: proč“ nebo „claude.ai“, pak verze; klíč nikdy
  python3 obrazky.py --kresli gpt brief.json --gifs-only           jen GIFy z hotových obrázků, zdarma
  … --rychly                                                       Rychlý: jen 3 reklamy na nabídku; Rychlý plán vždy

Volba, kterou má jen placená cesta (--dry-run, --gifs-only, --max-usd, --quality, klíč), bez --kresli vybere gpt.
Brief v2 kontroluje obrazky_brief.py. Před placeným voláním se ověří zbytek limitu klíče
a odhad ceny proti --max-usd. GIFy se udělají samy po obrázcích. Jinak jen standardní knihovna.
"""
import argparse, json, math, sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
PAID = ("--dry-run", "--gifs-only", "--save-key", "--forget-key", "--ma-klic", "--klic", "--otevri", "--nastav-model", "--max-usd", "--quality", "-h", "--help")


def kresli(argv):
    """svg (free, the default) or gpt: an explicit --kresli wins, then any option only the paid adapter has."""
    for i, x in enumerate(argv):
        if x == "--kresli" and i + 1 < len(argv):
            return argv[i + 1]
        if x.startswith("--kresli="):
            return x.split("=", 1)[1]
    return "gpt" if not argv or {x.split("=", 1)[0] for x in argv} & set(PAID) else "svg"


if __name__ == "__main__" and "--z-planu" in sys.argv[1:]:  # plan ➜ brief.json only: no drawing, no network code
    from obrazky_zplanu_brief import from_plan_cli
    sys.exit(from_plan_cli(sys.argv[1:]))
if __name__ == "__main__" and kresli(sys.argv[1:]) == "svg":  # before the paid imports: an SVG run loads no network code
    from kresleni.obrazky_svg import main as _svg
    sys.exit(_svg(sys.argv[1:]))

from obrazky_openrouter import Stop, _usd, build_request, check_model  # noqa: E402
from obrazky_klic import KEY_FILE, forget_key, has_key, key_remaining, load_key, model, nastav_model, prepare_env, save_key, where  # noqa: E402,F401
from obrazky_beh import draw, estimate, shot_usd  # noqa: E402
from obrazky_brief import load  # noqa: E402,F401 (public door: callers load a brief here)
from obrazky_nabidka import LOOKS, ROLES, STYLES  # noqa: E402,F401 (tests and callers read them here)
from obrazky_prompty import on_accent, shots  # noqa: E402,F401 (on_accent: public door)
from obrazky_galerie import demo_link, write_gallery  # noqa: E402
import obrazky_gif as gif  # noqa: E402
import obrazky_sada as sada  # noqa: E402
from obrazky_rozpocet import otevri  # noqa: E402
from obrazky_pokryti import nacti, rezim  # noqa: E402

MAX_USD_CAP = Decimal(20)
MAX_USD_DEFAULT = Decimal(6)  # 3 offers × 8 images at the high price (5,28 USD) + logo references


def say(msg):
    print(msg, flush=True)


def pick(all_shots, all_gifs, only, gifs_only):
    """(images, GIFs) to make; --only adds GIFs built from a chosen image."""
    if gifs_only and not all_gifs:
        raise Stop("Brief nemá „gifs“.")
    if not only:
        return ([] if gifs_only else all_shots), all_gifs
    want = {s.strip() for o in only for s in o.split(",") if s.strip()}
    unknown = sorted(w for w in want if w not in {s["slug"] for s in all_shots + all_gifs})
    if unknown:
        raise Stop("V briefu není ukázka ani GIF: " + ", ".join(unknown))
    imgs = [] if gifs_only else [s for s in all_shots if s["slug"] in want]
    made = {s["slug"] for s in imgs}
    return imgs, [g for g in all_gifs if g["slug"] in want or made & set(g["from"])]


def run(a):
    a.rychly = rezim(a.brief, a.out, getattr(a, "rychly", False))  # a Rychlý plan is always Rychlý: only the ads
    if Path(a.brief).expanduser().is_dir():
        return sada.run(a, shots, run, say)
    b = nacti(a.brief, a.rychly, a.only)
    a.model, a.zdroj = (check_model(a.model), getattr(a, "zdroj", None) or "zadaný") if getattr(a, "model", None) else model()
    sh = shots(b)
    todo, gtodo = (sh, []) if a.rychly else pick(sh, gif.jobs(b, sh), a.only, a.gifs_only)
    if a.dry_run:
        need = sum(shot_usd(s, a.model)[1] for s in todo)
        for s in todo:
            r = build_request(a.model, s, None, a.quality)
            r["prompt"] = s.get("follow_prompt") or s.get("insp_prompt") or r["prompt"]
            ref = ("\n(kreslí se s předlohou %s, když ji model umí)" % s["follow"] if s.get("follow") else
                   "\n(kreslí se podle inspirace %s, když ji model umí)" % s["inspiration"] if s.get("inspiration") else "")
            say("=== %s.png · %s%s\n%s" % (s["file"], s["caption"], ref, json.dumps(r, ensure_ascii=False, indent=2)))
        if todo:
            say(estimate(todo, a.model) + (" · ukázka v akci: " + b["demo_html"] if b.get("demo_html") else ""))
        if need > a.max_usd:
            say("Pozor: odhad je nad limitem --max-usd %s. Vyber ukázky přes --only." % _usd(a.max_usd))
        if a.rychly:
            say(sada.vejde(todo, need, a.max_usd))
        if gtodo:
            say(gif.plan_line(gtodo))
        say("Zkouška nanečisto: nic se neposlalo a nic nestálo. Parametry modelu se upřesní při běhu.")
        return
    out = Path(a.out).expanduser().resolve()
    if any(b.get(k) for k in ("web", "logos", "plan")) and out != Path(a.brief).expanduser().resolve().parent:
        raise Stop("Web, loga a plán leží vedle briefu, tak spusť s --out " + str(Path(a.brief).parent) + ".")
    if not todo:  # GIFs only: free, no key, no network
        out.mkdir(parents=True, exist_ok=True)
        if not gif.make(gtodo, out, say):
            raise Stop("Žádný GIF se neudělal.")
        say("Galerie: %s\nGIFy jsou zdarma, nic to nestálo." % write_gallery(out, b, sh, demo_link(b, a.brief, out)))
        return
    if getattr(a, "rozpocet", None):  # obrazky_sada holds the lock and the budget of all 3 offers
        return _zaplat(a, b, sh, todo, gtodo, out)
    with otevri(a.brief, out, a.rychly, a.max_usd) as a.rozpocet:
        _zaplat(a, b, sh, todo, gtodo, out)


def _zaplat(a, b, sh, todo, gtodo, out):
    """The paid part of run(), always inside the plan's open budget."""
    if a.rychly or not a.only:
        todo = [s for s in todo if not a.rozpocet.hotova(out, s, a.model, a.quality)]
    demo = demo_link(b, a.brief, out)
    if not todo:
        return say("Fotky už jsou hotové, znovu se neplatí. Galerie: %s" % write_gallery(out, b, sh, demo))
    need = sum(shot_usd(s, a.model)[1] for s in todo)
    if need > a.max_usd:
        raise Stop("Běh může stát až %s, limit --max-usd je %s. Vyber ukázky přes --only, nebo spusť "
                   "s --max-usd %s." % (_usd(need), _usd(a.max_usd), Decimal(math.ceil(need * 10)) / 10))
    a.rozpocet.over(min(shot_usd(s, a.model)[1] for s in todo))
    key = load_key()
    left = key_remaining(key)
    if left is None:
        say("Klíč nemá limit. Nastav ho na https://openrouter.ai/settings/keys, ať nikdy neutratíš víc, než chceš.")
    if left is not None and left < need:
        raise Stop("Na klíči zbývá %s, běh může stát až %s. Zvyš limit klíče na "
                   "https://openrouter.ai/settings/keys, nebo vyber ukázky přes --only." % (_usd(left), _usd(need)))
    out.mkdir(parents=True, exist_ok=True)
    say("Generuji: %s (model %s, %s)…" % (estimate(todo, a.model), a.model, a.zdroj))
    done, spent = draw(a, b, todo, key, out, sh, demo, say)
    if gtodo and gif.make(gtodo, out, say):
        write_gallery(out, b, sh, demo)
    if not done:
        raise Stop("Žádný obrázek se nepovedl." + (" Mohlo to stát asi %s." % _usd(spent) if spent else ""))
    say("Galerie: %s\nCelkem asi %s z tvého kreditu na OpenRouteru." % (out / "galerie.html", _usd(spent)))


def max_usd(text):
    try:
        v = Decimal(text.strip().replace(",", "."))
    except InvalidOperation:
        v = None
    if v is None or not v.is_finite() or not 0 < v <= MAX_USD_CAP:
        raise argparse.ArgumentTypeError("musí být číslo větší než 0 a nejvýš %s, třeba 2,5" % MAX_USD_CAP)
    return v


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--z-planu" in argv:
        from obrazky_zplanu_brief import from_plan_cli
        sys.exit(from_plan_cli(argv))
    if kresli(argv) == "svg":
        from kresleni.obrazky_svg import main as svg
        sys.exit(svg(argv))
    for stream in (sys.stdout, sys.stderr):  # Windows pipes are cp1250/cp1252
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Obrázky k nabídce: SVG zdarma (výchozí), nebo přes OpenRouter (vlastní klíč).")
    ap.add_argument("--kresli", default="gpt", choices=["svg", "gpt"], help="svg zdarma bez klíče (výchozí), gpt přes OpenRouter")
    ap.add_argument("brief", nargs="?", help="JSON soubor s briefem v2, nebo složka s nabídkami a/, b/, c/")
    ap.add_argument("--out", default="muj-ai-byznys-obrazky", help="složka pro obrázky")
    ap.add_argument("--quality", default="high", choices=["low", "medium", "high"])
    ap.add_argument("--only", action="append", help="jen tyto ukázky (slug, víc oddělit čárkou)")
    ap.add_argument("--max-usd", type=max_usd, default=MAX_USD_DEFAULT, help="strop ceny za běh v USD, výchozí 6 stačí na 3 nabídky, nejvýš 20")
    ap.add_argument("--gifs-only", action="store_true", help="jen GIFy z hotových obrázků, zdarma")
    ap.add_argument("--rychly", action="store_true", help="Rychlý režim: jen 3 reklamy na nabídku, bez GIFů")
    ap.add_argument("--dry-run", action="store_true", help="jen vypíše prompty a odhad, nic nevolá")
    ap.add_argument("--save-key", action="store_true", help="uloží klíč ze vstupu")
    ap.add_argument("--forget-key", action="store_true", help="smaže uložený klíč")
    ap.add_argument("--ma-klic", action="store_true", help="ano / ne: proč; klíč nevypíše")
    ap.add_argument("--klic", action="store_true", help="založí .env na klíč a poprvé ho otevře v editoru")
    ap.add_argument("--nastav-model", metavar="MODEL", help="uloží model obrázků do .env (OPENROUTER_IMAGE_MODEL), vychozi = výchozí")
    ap.add_argument("--otevri", action="store_true", help="s --klic otevře .env v editoru i znovu")
    a = ap.parse_args(argv)
    try:
        if a.ma_klic or a.klic:
            from obrazky_kopie import vypis
            say("\n".join(vypis(a.klic, a.otevri)))
        elif a.nastav_model is not None:
            nastav_model(a.nastav_model, say)
        elif a.save_key:
            save_key(say)
        elif a.forget_key:
            say("Uložený klíč je smazaný." if forget_key() else "Žádný uložený klíč nebyl.")
        elif a.brief:
            sada.fotky(a, run, say)  # the plan's photo folder ends with its 1 line for the person
        else:
            ap.print_help()
    except Stop as s:
        say(str(s))
        sys.exit(1)
    except KeyboardInterrupt:
        say("Přerušeno.")
        sys.exit(130)


if __name__ == "__main__":
    main()
