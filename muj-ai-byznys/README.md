# Můj AI byznys

Skill s tebou udělá celý plán AI byznysu: co prodávat, komu, za kolik a kde najdeš klienty.

## Jak ho spustit
1. Otevři Claude Code.
2. Přetáhni do okna tenhle zip a napiš: „Nainstaluj tenhle skill a spusť ho.“
3. Odpověz na pár otázek. Dostaneš celý plán v chatu, jako PDF a jako přehlednou stránku. Nic dalšího nepotřebuješ.

V claude.ai zapni v Settings → Capabilities „Vytváření a úprava souborů“ a skill nahraj v Customize → Skills → „+“ → „Upload a skill“. Dostaneš tam totéž.

Komunita AI Tvůrci: https://aitvurci.cz/komunita?z=skill

## Pro Clauda
Instalace: rozbal zip do `~/.claude/skills/` (Windows `%USERPROFILE%\.claude\skills\`), ať vznikne `muj-ai-byznys/SKILL.md`. Pak hned v tomhle chatu přečti `SKILL.md` a postupuj podle něj, restart není potřeba. Kontrola plánu, PDF, přehled a obrázky potřebují Python 3.9 nebo novější. Když `python3` ani `python` nejde, pomoz ho nainstalovat z https://www.python.org/downloads/ (na Windows zaškrtnout „Add Python to PATH“). GIFy potřebují `pip install pillow`, bez něj se vynechají.
