# Můj AI byznys

Skill pro Claude, který s tebou krok za krokem sestaví plán podnikání s AI. Je pro lidi z Česka a Slovenska, kteří začínají od nuly.

Návod s obrázky: https://erikcermak.github.io/muj-ai-byznys/

## Co dostaneš

Claude se tě zeptá na pár věcí o tobě a pak projde lekce kurzu AI Tvůrci. Na konci máš plán, podle kterého můžeš začít hned další den:

- jak budeš s AI vydělávat a proč právě tak,
- 3 obory, kterým můžeš pomáhat, a problémy, které je trápí,
- nabídky s garancí a ceny,
- kde najdeš první klienty a konkrétní firmy, kterým můžeš napsat,
- nástroje, které budeš potřebovat,
- co je potřeba zařídit úředně v Česku nebo na Slovensku,
- co dělat prvních 30 dní.

Plán uvidíš v chatu a skill ho uloží i jako soubor `muj-ai-byznys-plan.md`, jako přehlednou webovou stránku a jako 2 PDF: celý plán a krátkou verzi „v kostce“.

Ceny, firmy a čísla bere skill z webových stránek, které během práce otevře, a u každého údaje uvede odkaz. Částky v plánu jsou příklady tržeb, ne slib příjmu.

## Stažení

Stáhni si [muj-ai-byznys.zip](https://github.com/erikcermak/muj-ai-byznys/releases/latest/download/muj-ai-byznys.zip).

## Instalace na claude.ai

1. V Settings ➜ Capabilities zapni „Vytváření a úprava souborů“.
2. V Customize ➜ Skills klikni na „+“ a pak „Upload a skill“.
3. Vyber stažený zip.
4. V chatu zapni hledání na webu: „+“ v poli pro zprávu ➜ „Web search“.

## Instalace v Claude Code

Nejjednodušší je přetáhnout zip do okna Claude Code a napsat: „Nainstaluj tenhle skill a spusť ho.“

Ručně: rozbal zip do `~/.claude/skills/` (na Windows `%USERPROFILE%\.claude\skills\`), aby vznikl soubor `muj-ai-byznys/SKILL.md`.

```bash
mkdir -p ~/.claude/skills
unzip -o muj-ai-byznys.zip -d ~/.claude/skills/
```

Skill potřebuje Python 3.9 nebo novější. Když ho nemáš, Claude ti pomůže ho nainstalovat z https://www.python.org/downloads/ (na Windows zaškrtni „Add Python to PATH“).

## Jak začít

Otevři nový chat a napiš třeba: „Ahoj, chci začít s AI vydělávat.“ V Claude Code můžeš napsat `/muj-ai-byznys`. V Claude Code ho spouštěj v prázdné složce, protože tam skill ukládá plán, stránku a PDF.

Další možnosti:

- Vlož představení o sobě, třeba z komunity. Skill z něj vezme, co jde, a na zbytek se doptá.
- Napiš „Bez otázek“ a skill udělá celý plán sám.
- Vlož rozpracovaný dokument „Můj byznys na jedné stránce“ a skill ho dokončí.
- Když se chat přeruší, napiš cokoli. Skill pokračuje tam, kde skončil.

Celý plán zabere zhruba hodinu, protože skill během práce hledá na webu skutečné ceny a firmy.

## Dobré vědět

- Claude Code se před spuštěním skriptů skillu může ptát na povolení. Odklikni „Yes“. Na claude.ai se neptá.
- Obrázky k nabídkám nakreslí skill v Claude Code zdarma. Fotky z generátoru obrázků jsou volitelné a potřebuješ na ně vlastní klíč k OpenRouteru s kreditem aspoň 20 USD. Na začátku ti skill ukáže 3 kroky, jak klíč získat, a otevře ti soubor `.env`. Klíč do něj vložíš hned za `OPENROUTER_API_KEY=` a soubor uložíš, žádný příkaz nepíšeš. Bez klíče dostaneš všechno kromě fotek. Cenu fotek ti skill řekne předem.
- Soubor s klíčem je `.config/muj-ai-byznys/.env` ve tvé domovské složce, takže zůstane i po instalaci nové verze.
- GIFy potřebují `pip install pillow`. Bez něj je skill vynechá.

## Komunita

Skill vychází z kurzu komunity AI Tvůrci: https://aitvurci.cz/komunita?z=github
