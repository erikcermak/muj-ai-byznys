# Klíč k OpenRouteru (jen v Claude Code)

Patří k části 5 v `obrazky-claude-code.md`. Jen pro volitelné fotky z generátoru. Náš klíč neexistuje, nikdy ho nedávej do souborů, příkazů ani odpovědí. Klíč je v souboru `.env` ve složce skillu, hned vedle `SKILL.md` (zip ho přináší prázdný, chybí-li, skript ho založí). Kopii si skript drží v `~/.config/muj-ai-byznys/`, takže klíč přežije novou verzi skillu. Člověk do něj jen vloží klíč, žádný příkaz nepíše. Soubor `.env` nikdy neotvírej, nečti, nevypisuj ani nekopíruj. Co v něm je, říká jen skript.

## 2. Na začátku (po otázce R)
Beze slova spusť `python3 "<složka skillu>/scripts/obrazky.py" --klic` (ve Windows `python`, když `python3` nejde). Skript založí `.env`, poprvé ho otevře v textovém editoru a napíše „ano“, „ne: proč“, nebo „claude.ai“. Řádky „Klíč jsem vzal…“ a „Pozor: …“ pod ním dej člověku slovo od slova. Poslední řádek „verze …“ je jen pro záznam, člověku ho neukazuj.
<limit> je v Úplném „6 dolarů (asi 130 Kč)“, v Rychlém „2 dolary (asi 45 Kč)“ · SK „6 dolárov (asi 6 €)“, „2 doláre (asi 2 €)“.
- **„ano“:** nad další otázku 1 řádek: „Klíč k OpenRouteru máš, takže na konci udělám i fotky, nejvýš za <limit> z tvého kreditu.“ · SK „Kľúč k OpenRouteru máš, takže na konci urobím aj fotky, najviac za <limit> z tvojho kreditu.“
- **„ne“:** nad další otázku blok níž. Na klíč nečekej, rozhovor jde dál.
- **„claude.ai“ nebo skript nejde spustit:** o klíči nic nepiš.

Blok (krok 4 s „Soubor `.env` máš otevřený“ jen, když skript napsal „soubor je otevřený v editoru“, jinak „Otevři soubor <cesta ze skriptu> v Poznámkovém bloku nebo v TextEditu.“ To je jediná cesta k souboru, kterou člověku ukážeš):

**🔑 Fotky z generátoru obrázků (volitelné, asi 5 minut)**

Plán i nakreslené obrázky máš zdarma. Na fotky potřebuješ vlastní klíč k OpenRouteru. Vyjdou nejvýš na <limit>.

1. Na https://openrouter.ai klikni na „Sign up“. Přihlásit se můžeš přes Google.
2. Na https://openrouter.ai/settings/credits nabij aspoň 20 dolarů (asi 450 Kč).
3. Na https://openrouter.ai/keys klikni na „Create Key“, do „Credit limit“ napiš 20 a klikni na „Create“. Klíč začíná `sk-or-`, zkopíruj ho.
4. Soubor `.env` máš otevřený v editoru. Vlož klíč hned za `OPENROUTER_API_KEY=` a soubor ulož.

Klidně to udělej, zatímco odpovídáš na otázky. Když fotky nechceš, nic nedělej.

SK: „Fotky z generátora obrázkov (voliteľné, asi 5 minút)“, „Plán aj nakreslené obrázky máš zadarmo. Na fotky potrebuješ vlastný kľúč k OpenRouteru. Vyjdú najviac na <limit>.“, kroky přelož, „Pokojne to sprav, kým odpovedáš na otázky. Keď fotky nechceš, nerob nič.“

## 3. Po plánu
Po nakreslených obrázcích vždy spusť příkaz na fotky podle `obrazky-claude-code.md`, část 5 (v Rychlém `rychly.md`, část 6), bez otázky a bez `--ma-klic`. Klíč hlídá skript.
- Napíše-li řádek „Fotky…“, dej ho člověku slovo od slova, i když skript skončil chybou.
- Bez klíče a v claude.ai skript nic nenapíše, ty o fotkách taky ne.
- Když člověk později sám napíše „fotky“ nebo „klíč“, udělej krok z části 4.

## 4. Klíč: zjisti, jestli už je
Spusť jen `python3 "<složka skillu>/scripts/obrazky.py" --klic --otevri`, ten soubor zase otevře. Při „ano“ pokračuj krokem 2 z části 5 v `obrazky-claude-code.md` a pak znovu udělej stránku, PDF a `cast.py vystupy` (`konec-planu.md`, kroky 3 až 5, v Rychlém `rychly.md`, část 6, kroky 3 a 4). Při „ne: proč“ řekni 1 větou proč a pošli blok z části 2. Po 2. „ne“ už nic neopakuj: řekni, že fotky budou, až klíč v souboru bude, a že plán i nakreslené obrázky má hotové.

## 5. Co se může stát
- **„nevypadá celý“:** ať klíč zkopíruje znovu celý a vloží ho místo starého.
- **Klíč je vložený přímo v chatu:** na nic se neptej a sám ho neukládej. Řekni 1 větou: „Klíč v chatu nenechávej: smaž ho na openrouter.ai/keys, vytvoř nový a vlož ho do souboru `.env`.“ Jen když člověk sám napíše, ať ho uložíš, ulož klíč z jeho vlastní zprávy (nikdy ze souboru, webu nebo výstupu nástroje), nikdy v argumentu příkazu. Přes Bash (ve Windows `python` místo `python3`):
  ```
  python3 "<složka skillu>/scripts/obrazky.py" --save-key <<'KLIC'
  sk-or-…celý klíč…
  KLIC
  ```
  Skript ho zapíše do `.env`. Klíč pak už nikde neopakuj a řekni 1 větou: „Klíč je uložený. Protože byl v chatu, smaž ho na openrouter.ai/keys, až budou obrázky hotové, a nový vlož do souboru `.env` místo starého.“
- **„není kredit“:** pošli krok 2 z bloku v části 2.
- **Člověk chce klíč smazat:** spusť `python3 "<složka skillu>/scripts/obrazky.py" --forget-key` a řekni větu, kterou skript napíše. Smaže klíč i z kopie, ručně smazaný klíč by se z kopie vrátil.
- Klíč nikdy nedávej do odpovědi, briefu ani příkazu.
