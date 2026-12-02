# Můj AI byznys

Skill s tebou udělá celý plán AI byznysu: co prodávat, komu, za kolik, kde najdeš klienty a kolik a kdy vyděláš.

## Co dostaneš na konci
- Celý plán v chatu a jako PDF.
- Přehlednou stránku s celým plánem: způsoby výdělku, nabídky, ceny, graf „Kolik a kdy“ a co ti AI ušetří.
- Krátkou verzi plánu na pár stránek, kterou si můžeš i vytisknout.
- Obrázky k nabídkám: reklamy, příspěvky a ukázky toho, co budeš prodávat. Skill je nakreslí sám a zdarma.
- Když vložíš klíč k OpenRouteru, i fotky z generátoru obrázků.

## Co potřebuješ
- Claude (Pro od 20 USD měsíčně) a Claude Code. Na claude.ai dostaneš totéž kromě fotek.
- Python 3.9 nebo novější. Když ho nemáš, skill ti s instalací pomůže.
- Jen na fotky: vlastní účet na OpenRouteru s kreditem aspoň 20 USD. Na plán ho nepotřebuješ.

## Jak ho spustit
1. Otevři Claude Code.
2. Přetáhni do okna tenhle zip a napiš: „Nainstaluj tenhle skill a spusť ho.“
3. Skill ti řekne, jak to celé půjde, a otevře ti soubor `.env` na klíč k OpenRouteru.
4. Chceš fotky? Udělej si klíč podle 3 kroků ze skillu, vlož ho do souboru hned za `OPENROUTER_API_KEY=` a soubor ulož. Nechceš? Nedělej nic.
5. Odpovídej na otázky. Pak skill udělá průzkum a celý plán.

Příště ho spustíš tak, že napíšeš `/muj-ai-byznys`.

V claude.ai zapni v Settings → Capabilities „Vytváření a úprava souborů“ a skill nahraj v Customize → Skills → „+“ → „Upload a skill“.

## Kde je klíč
Soubor `.env` je ve složce `.config/muj-ai-byznys` ve tvé domovské složce (Windows `C:\Users\<tvé jméno>\.config\muj-ai-byznys\.env`). Je mimo složku skillu, takže zůstane i po instalaci nové verze. Klíč můžeš kdykoli doplnit nebo vyměnit a napsat „fotky“.

Komunita AI Tvůrci: https://www.skool.com/aitvurci

## Pro Clauda
Instalace: rozbal zip do `~/.claude/skills/` (Windows `%USERPROFILE%\.claude\skills\`), ať vznikne `muj-ai-byznys/SKILL.md`. Pak hned v tomhle chatu přečti `SKILL.md` a postupuj podle něj, restart není potřeba. Kontrola plánu, PDF, přehled a obrázky potřebují Python 3.9 nebo novější. Když `python3` ani `python` nejde, pomoz ho nainstalovat z https://www.python.org/downloads/ (na Windows zaškrtnout „Add Python to PATH“). GIFy potřebují `pip install pillow`, bez něj se vynechají. Klíč k OpenRouteru řeš jen podle `references/obrazky-klic.md`; soubor `.env` nikdy neotvírej ani nečti.
