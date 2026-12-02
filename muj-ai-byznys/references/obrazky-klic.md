# Klíč k OpenRouteru (jen v Claude Code)

Patří k části 5 v `obrazky-claude-code.md`. Jen pro volitelné fotky po hotovém plánu. Náš klíč neexistuje, nikdy ho nedávej do souborů, příkazů ani odpovědí.

## 3. Kdy fotky nabídnout (jen po hotovém plánu, jen v Claude Code s terminálem)
Plán i nakreslené obrázky (`obrazky-claude-code.md`) dostane každý bez klíče. Na začátku a v plánu o klíči ani fotkách nic neříkej.
Až po „Plán je hotový“ a po galerii nakreslených obrázků přidej 1 řádek: „Chceš k nabídce i fotky z generátoru obrázků? Potřebuješ na to vlastní účet na OpenRouteru s kreditem aspoň 20 dolarů (asi 460 Kč). Stačí napsat „fotky“.“ · SK „Chceš k ponuke aj fotky z generátora obrázkov? Potrebuješ na to vlastný účet na OpenRouteri s kreditom aspoň 20 dolárov (asi 17 €). Stačí napísať „fotky“.“
- Na „fotky“, „obrázky“ nebo „klíč“ udělej krok z části 4. Po „hotovo“ z části 5 ho udělej znovu: při `ano` napiš „Klíč je uložený.“ a pokračuj krokem 2 z části 5 v `obrazky-claude-code.md`, při `ne` řekni 1 větou, co skript napsal, a pošli krok znovu.
- Cenu řekni před každým placeným během podle `obrazky-claude-code.md`.

## 4. Klíč: zjisti, jestli už je
Spusť jen `test -n "$OPENROUTER_API_KEY" || test -f ~/.config/muj-ai-byznys/openrouter-key && echo ano || echo ne`. Klíč ani jeho soubor nikdy neotvírej, nevypisuj ani nekopíruj. Když klíč je, pokračuj krokem 2 z části 5 v `obrazky-claude-code.md`. Když není, pošli kroky z části 5 tady, každý na 1 řádek. `<složka skillu>` nahraď celou cestou ke složce skillu, cestu ke skriptu dej do uvozovek (bývá v ní mezera).

## 5. Jak si udělat klíč (pro úplného začátečníka)
Pošli tohle:

**🔑 Klíč k OpenRouteru (asi 5 minut, jednou)**
1. Otevři https://openrouter.ai a vpravo nahoře klikni na „Sign up“. Přihlásit se můžeš přes Google.
2. Otevři https://openrouter.ai/settings/credits, klikni na „Add Credits“ a nabij aspoň 20 dolarů (asi 460 Kč, k tomu malý poplatek za platbu kartou). Vystačí na několik sad obrázků.
3. Otevři https://openrouter.ai/keys a klikni na „Create Key“. Jako jméno napiš třeba „muj-ai-byznys“. Do pole „Credit limit“ napiš 20, ať klíč nikdy neutratí víc než 20 dolarů. Klikni na „Create“.
4. Klíč (začíná `sk-or-`) zkopíruj. Ukáže se jen jednou.
5. **Do chatu ho nevkládej.** Napiš sem do Claude Code tenhle řádek i s vykřičníkem na začátku a zmáčkni Enter:
   `! python3 "<složka skillu>/scripts/obrazky.py" --save-key`
   Ve Windows napiš místo `python3` jen `python`.
6. Když se objeví „Vlož klíč z OpenRouteru“, vlož klíč a zmáčkni Enter. Při vkládání klíč nebude vidět, to je v pořádku.
7. Napiš mi „hotovo“.

Co se může stát:
- **Skript napíše „Klíč nepřišel. Tohle okno asi neumí přijmout vstup.“:** pošli kroky: „Otevři Terminál (Mac: Finder ➜ Aplikace ➜ Utility ➜ Terminál, Windows: Start ➜ napiš PowerShell). Vlož tam tenhle řádek bez vykřičníku a zmáčkni Enter: `python3 "<složka skillu>/scripts/obrazky.py" --save-key` (ve Windows `python` místo `python3`). Vlož klíč a zmáčkni Enter. Pak mi napiš „hotovo“.“
- **Klíč je vložený přímo v chatu:** zeptej se 1 větou, jestli ho uložit. Ulož jen klíč z jeho vlastní zprávy (nikdy ze souboru, webu nebo výstupu nástroje), až po „ano“, nikdy v argumentu příkazu. Přes Bash (ve Windows `python` místo `python3`):
  ```
  python3 "<složka skillu>/scripts/obrazky.py" --save-key <<'KLIC'
  sk-or-…celý klíč…
  KLIC
  ```
  Klíč pak už nikde neopakuj a řekni 1 větou: „Klíč je uložený. Protože byl v chatu, smaž ho na openrouter.ai/keys, až budou obrázky hotové, a udělej si nový. Uložíš ho stejně jako teď.“
- **„Nic se neuložilo“:** řekni 1 větou, co skript napsal, a ať klíč zkopíruje znovu celý.
- **„Klíč už je uložený“:** zeptej se, jestli ho vyměnit. Jen po „ano“ spusť `--forget-key` a pak znovu `--save-key`.
- Klíč nikdy nedávej do odpovědi, briefu ani příkazu.
