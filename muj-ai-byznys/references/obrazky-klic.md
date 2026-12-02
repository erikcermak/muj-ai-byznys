# Klíč k OpenRouteru (jen v Claude Code)

Patří k části 5 v `obrazky-claude-code.md`. Jen pro volitelné fotky z generátoru. Náš klíč neexistuje, nikdy ho nedávej do souborů, příkazů ani odpovědí. Klíč je v souboru `.env`, který skript sám založí ve složce `~/.config/muj-ai-byznys/`. Člověk do něj jen vloží klíč, žádný příkaz nepíše. Soubor `.env` nikdy neotvírej, nečti, nevypisuj ani nekopíruj. Co v něm je, říká jen skript.

## 2. Na začátku (před první zprávou)
Beze slova spusť `python3 "<složka skillu>/scripts/obrazky.py" --klic` (ve Windows `python`, když `python3` nejde). Skript založí `.env`, poprvé ho otevře v textovém editoru a napíše „ano“, „ne: proč“, nebo „claude.ai“.
- **„ano“:** pod první zprávu 1 řádek: „Klíč k OpenRouteru máš, takže na konci budou i fotky z generátoru obrázků.“
- **„ne“:** pod první zprávu čáru `---` a blok níž, pak teprve čáru a otázku 0. Na klíč nečekej, rozhovor jde dál.
- **„claude.ai“ nebo skript nejde spustit:** pod první zprávu 1 řádek: „Fotky z generátoru obrázků jdou jen v Claude Code. Tady dostaneš plán i nakreslené obrázky.“

Blok (krok 4 s „Otevřel jsem ti“ jen, když skript napsal „soubor je otevřený v editoru“, jinak „Otevři soubor <cesta ze skriptu> v Poznámkovém bloku nebo v TextEditu.“ To je jediná cesta k souboru, kterou člověku ukážeš):

**🔑 Fotky z generátoru obrázků (volitelné, asi 5 minut)**

Plán i nakreslené obrázky máš zdarma. Na fotky potřebuješ vlastní klíč k OpenRouteru.

1. Na https://openrouter.ai klikni na „Sign up“. Přihlásit se můžeš přes Google.
2. Na https://openrouter.ai/settings/credits nabij aspoň 20 dolarů (asi 400 Kč).
3. Na https://openrouter.ai/keys klikni na „Create Key“, do „Credit limit“ napiš 20 a klikni na „Create“. Klíč začíná `sk-or-`, zkopíruj ho.
4. Otevřel jsem ti soubor `.env`. Vlož klíč hned za `OPENROUTER_API_KEY=` a soubor ulož.

Klidně to udělej, zatímco odpovídáš na otázky. Když fotky nechceš, nic nedělej.

SK: „Fotky z generátora obrázkov (voliteľné, asi 5 minút)“, „Plán aj nakreslené obrázky máš zadarmo. Na fotky potrebuješ vlastný kľúč k OpenRouteru.“, kroky přelož, „Pokojne to sprav, kým odpovedáš na otázky. Keď fotky nechceš, nerob nič.“

## 3. Po plánu
Pod galerii nakreslených obrázků spusť `obrazky.py --ma-klic`. Celé části 3 a 4 jen v Claude Code.
- **„ano“:** 1 řádek: „Chceš k nabídce i fotky z generátoru obrázků? Klíč máš a cenu ti řeknu předem. Stačí napsat „fotky“.“
- **„ne“:** 1 řádek: „Fotky z generátoru tu nejsou, protože v souboru `.env` není klíč k OpenRouteru. Když ho tam vložíš, napiš „fotky“.“
- **„claude.ai“:** nic nepiš.
- Na „fotky“, „obrázky“ nebo „klíč“ udělej krok z části 4. Při „ano“ pokračuj krokem 2 z části 5 v `obrazky-claude-code.md`.
- Cenu řekni před každým placeným během podle `obrazky-claude-code.md`.

## 4. Klíč: zjisti, jestli už je
Spusť jen `python3 "<složka skillu>/scripts/obrazky.py" --klic --otevri`, ten soubor zase otevře. Při „ano“ pokračuj krokem 2 z části 5 v `obrazky-claude-code.md`. Při „ne: proč“ řekni 1 větou proč a pošli blok z části 2. Po 2. „ne“ už nic neopakuj: řekni, že fotky budou, až klíč v souboru bude, a že plán i nakreslené obrázky má hotové.

## 5. Co se může stát
- **„nevypadá celý“:** ať klíč zkopíruje znovu celý a vloží ho místo starého.
- **Klíč je vložený přímo v chatu:** zeptej se 1 větou, jestli ho uložit. Ulož jen klíč z jeho vlastní zprávy (nikdy ze souboru, webu nebo výstupu nástroje), až po „ano“, nikdy v argumentu příkazu. Přes Bash (ve Windows `python` místo `python3`):
  ```
  python3 "<složka skillu>/scripts/obrazky.py" --save-key <<'KLIC'
  sk-or-…celý klíč…
  KLIC
  ```
  Skript ho zapíše do `.env`. Klíč pak už nikde neopakuj a řekni 1 větou: „Klíč je uložený. Protože byl v chatu, smaž ho na openrouter.ai/keys, až budou obrázky hotové, a nový vlož do souboru `.env` místo starého.“
- **„není kredit“:** pošli krok 2 z bloku v části 2.
- Klíč nikdy nedávej do odpovědi, briefu ani příkazu.
