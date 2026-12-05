#!/usr/bin/env python3
"""Zvýší limit na fotky, jen když si o to člověk sám řekne: obrazky_limit.py <složka plánu> <USD navíc, nejvýš 20>.
Fotky k plánu po „ne“ zase zapne: obrazky_limit.py <složka plánu> fotky.

Samostatný příkaz schválně: není v allowed-tools skillu, takže Claude Code se člověka před spuštěním zeptá.
"""
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from obrazky_openrouter import Stop, _usd  # noqa: E402
from obrazky_rozpocet import zvys  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent / "kontrola"))
from stav_planu import PLAN_MD, nastav_fotky  # noqa: E402

NEJVYS = Decimal(20)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        if len(argv) == 2 and argv[1] == "fotky" and Path(argv[0]).expanduser().is_dir():
            print(nastav_fotky(Path(argv[0]).expanduser().resolve() / PLAN_MD, "ano", souhlas=True))
            return 0
        folder, usd = Path(argv[0]).expanduser().resolve(), Decimal(argv[1].replace(",", "."))
        if len(argv) != 2 or not folder.is_dir() or not usd.is_finite() or not 0 < usd <= NEJVYS:
            raise ValueError
        print("Útrata je zatím %s, odteď jde utratit ještě %s." % (_usd(zvys(folder, usd)), _usd(usd)))
        return 0
    except (IndexError, ValueError, InvalidOperation):
        print("Použití: obrazky_limit.py <složka plánu> <USD navíc, víc než 0 a nejvýš %s> nebo <složka plánu> fotky" % NEJVYS)
    except Stop as s:
        print(str(s))
    return 1


if __name__ == "__main__":
    sys.exit(main())
