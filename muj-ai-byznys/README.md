# Můj AI byznys

Skill s tebou udělá plán AI byznysu: co prodávat, komu, za kolik a kde najdeš klienty.

Na začátku si vybereš:
- **Rychlý plán, asi 10 minut:** 10 možností, jak s AI vydělávat, 3 obory, ke každému nabídka s cenou a místa, kde najdeš zákazníky, obrázky a 1 krátká stránka.
- **Úplný plán, asi hodinu:** k tomu hluboký průzkum, celý plán krok za krokem, přehled jako stránka a PDF.

Odpovíš na asi 13 krátkých otázek a pak už se skill na nic neptá.

## Co dostaneš na konci
Všechno v 1 složce „Můj AI byznys“, na claude.ai ke stažení pod zprávou:
- plán, v úplném i jako PDF,
- přehlednou stránku, kterou si můžeš i vytisknout,
- obrázky k nabídkám: reklamy, příspěvky a ukázky toho, co budeš prodávat, nakreslené zdarma,
- v Claude Code s klíčem k OpenRouteru i fotky z generátoru obrázků.

## Co potřebuješ
- Claude Pro, stojí od 20 USD měsíčně.
- Jen na fotky: Claude Code a vlastní účet na OpenRouteru s kreditem. Fotky stojí nejvýš 2 USD v rychlém a 6 USD v úplném plánu. Na plán ho nepotřebuješ.

## Jak ho spustit
**Na claude.ai (3 kroky):**
1. V Settings → Capabilities zapni „Vytváření a úprava souborů“.
2. V Customize → Skills klikni na „+“ → „Upload a skill“ a vyber tenhle zip.
3. V novém chatu napiš „Chci plán AI byznysu“.

**V Claude Code (první instalace i nová verze, 3 kroky):**
1. Rozbal zip kamkoli, třeba do Stažených souborů. Vznikne složka `muj-ai-byznys`.
2. Zavři Claude Code. Otevři Terminál (Windows: PowerShell), napiš `py ` s mezerou na konci (Mac a Linux `python3 `), přetáhni do okna soubor `instaluj.py` ze složky `muj-ai-byznys/scripts` a stiskni Enter.
3. Otevři Claude Code znovu a napiš `/muj-ai-byznys`. Skill ti řekne, jak to celé půjde, a zeptá se, jestli chceš rychlý, nebo úplný plán.

Skript dá skill na 1 místo, do `~/.claude/skills/muj-ai-byznys`. Starší kopie skillu nesmaže, jen je přesune do složky `muj-ai-byznys-zaloha` ve tvé domovské složce. Klíč k fotkám nechá. Na konci ti 1 až 3 řádky řeknou, co udělal. Spustit ho můžeš klidně víckrát, nic se nerozbije.

Chceš fotky? Skill ti otevře soubor `.env`. Udělej si klíč podle 3 kroků ze skillu, vlož ho hned za `OPENROUTER_API_KEY=` a soubor ulož. Nechceš? Nedělej nic. Pak už jen odpovídáš na otázky, zbytek udělá skill sám.

Nechceš Terminál? Přetáhni zip do okna Claude Code a napiš: „Nainstaluj tenhle skill.“ Claude spustí stejný skript.

## Když něco nejde (Claude Code)
1. **Python:** když `py` (Windows) nebo `python3` (Mac, Linux) hlásí, že ho počítač nezná, stáhni Python 3.9 nebo novější z https://www.python.org/downloads/. Na Windows zaškrtni „Add Python to PATH“. Na Windows místo `py ` zkus taky `python `.
2. **Skript napíše „Zavři Claude Code“:** nějaká složka je ještě otevřená. Zavři Claude Code a Terminál otevřený v té složce a spusť krok 2 znovu.
3. **Animované obrázky (volitelné):** `py -m pip install pillow` (Mac a Linux `python3 -m pip install pillow`). Bez toho skill GIFy jen vynechá.
4. **Soubor `.env` na fotky ručně (volitelné):** je ve složce skillu hned vedle `SKILL.md`. Otevři ho v Poznámkovém bloku nebo v TextEditu:
   - Mac a Linux: `nano ~/.claude/skills/muj-ai-byznys/.env`
   - Windows: `notepad "$env:USERPROFILE\.claude\skills\muj-ai-byznys\.env"`
   - Vlož klíč hned za `OPENROUTER_API_KEY=` a soubor ulož. Hotový soubor vypadá takhle (řádky s `#` jsou jen nápověda):
     ```
     OPENROUTER_IMAGE_MODEL=openai/gpt-image-2.6-sunburst
     OPENROUTER_API_KEY=sk-or-v1-abc123...
     ```
   - Klíč si vytvoříš na https://openrouter.ai/keys. Na účtu OpenRouter měj kredit aspoň 2 USD.
   - Jak psát: jen hodnotu hned za `=`, bez uvozovek, bez závorek a bez mezer. Kdyby tam uvozovky byly, nevadí to.
   - Model je předvyplněný. Nech ho, jak je, nebo ho přepiš na jiný model z OpenRouteru (tvar `firma/model`, třeba `openai/gpt-image-2`).
5. **Kde jsou výsledky:** Claude Code spusť v libovolné prázdné složce (`claude`). Výsledky skill uloží do podsložky „Můj AI byznys“ v té složce.

## Kde je klíč
Soubor `.env` je ve složce skillu hned vedle `SKILL.md` (Windows `C:\Users\<tvé jméno>\.claude\skills\muj-ai-byznys\.env`, Mac `~/.claude/skills/muj-ai-byznys/.env`). Na Macu soubory s tečkou na začátku uvidíš ve Finderu po Cmd+Shift+tečka. Kopii si skill drží ve složce `.config/muj-ai-byznys` ve tvé domovské složce (Windows `C:\Users\<tvé jméno>\.config\muj-ai-byznys\.env`), takže klíč zůstane i po instalaci nové verze. Skill měj nainstalovaný jen na 1 místě, o to se postará `instaluj.py`. Když najde klíč v jiné své kopii, sám si ho vezme a řekne ti, ze kterého souboru. Chceš ho smazat? Napiš Claudovi „smaž klíč“. Klíč můžeš kdykoli doplnit nebo vyměnit. Když ho doplníš po plánu, napiš „fotky“. Ve stejném souboru je řádek `OPENROUTER_IMAGE_MODEL=` s předvyplněným modelem. Když tam napíšeš jiný model z OpenRouteru (třeba `openai/gpt-image-2`), skill jím kreslí všechny fotky. Píšeš jen hodnotu za `=`, bez uvozovek a závorek.

| Co v řádku je | Co se stane |
|---|---|
| `OPENROUTER_API_KEY=` prázdné | Plán i nakreslené obrázky dostaneš, jen fotky ne. |
| Klíč, který nezačíná `sk-or-` | Skill fotky nedělá a řekne ti, ať klíč zkopíruješ znovu celý. |
| Klíč, který nefunguje, nebo na něm není kredit | Na konci plánu ti skill 1 řádkem „Fotky…“ řekne, co se stalo a co udělat. |
| `OPENROUTER_IMAGE_MODEL=` prázdné | Skill kreslí výchozím modelem (ten předvyplněný). |
| Model ve špatném tvaru (bez `firma/`) nebo čínský model | Skill se zastaví dřív, než něco zaplatíš, a řekne ti, co v řádku opravit. |
| Model, který OpenRouter nezná | Skill kreslí výchozím modelem a řekne ti to. |

Komunita AI Tvůrci: https://www.skool.com/aitvurci

## Pro Clauda
Instalace: rozbal zip do dočasné složky, nikdy ne do `.claude/skills`. Pak spusť `python3 "<rozbalená složka>/muj-ai-byznys/scripts/instaluj.py"` (Windows `python` nebo `py`). Skript dá skill do `~/.claude/skills/muj-ai-byznys`, ostatní kopie přesune do zálohy a klíč nechá; jeho řádky řekni člověku tak, jak jsou. Pak hned v tomhle chatu přečti `~/.claude/skills/muj-ai-byznys/SKILL.md` a postupuj podle něj, restart není potřeba. Kontrola plánu, PDF, přehled a obrázky potřebují Python 3.9 nebo novější. Když `python3` ani `python` nejde, pomoz ho nainstalovat z https://www.python.org/downloads/ (na Windows zaškrtnout „Add Python to PATH“). GIFy potřebují `pip install pillow`, bez něj se vynechají. Klíč k OpenRouteru řeš jen podle `references/obrazky-klic.md`; soubor `.env` nikdy neotvírej ani nečti.
