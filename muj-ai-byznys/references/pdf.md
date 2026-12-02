# PDF s plánem

Ke každému plánu uděláš PDF s celým plánem. Krátkou verzi nahrazuje přehled jako stránka (`SKILL.md`, „Konec plánu“). Bez otázky a beze slova o postupu, člověk uvidí jen řádek s PDF v závěrečných větách (`zpravy.md`). PDF má na konci stránku s odkazem do komunity AI Tvůrci a odkaz v zápatí, to dělá skript sám.
- Jen když umíš spustit kód: Claude Code, nebo claude.ai se zapnutým „Vytváření a úprava souborů“. Jinak PDF vynech a nic o něm nepiš.
- Na cestě „Bez otázek“ PDF nedělej, udělá ho web.

## Jak
1. Soubor `muj-ai-byznys-plan.md` už máš: každý krok do něj uložíš přes `cast.py krok` (`SKILL.md`, „Každý krok“). Kroky uložení, závěrečné věty a výpisy kódu v něm nejsou.
2. Po přehledu, před závěrečnými větami, spusť `python3 "<složka skillu>/scripts/plan_pdf.py" "<plán>" --out "<složka plánu>/Můj AI byznys.pdf" --date "<dnešní datum, třeba 29. 11. 2026>"`. Ve Windows `python` místo `python3`, když `python3` nejde.
3. Výpis skriptu do chatu nepiš. Řádek s PDF je v `zpravy.md`, „Závěrečné věty“.

## Když něco nejde
- Skript skončí chybou, nebo Python chybí: PDF i jeho řádek vynech beze slova. Nic neopravuj a neinstaluj.
- Když vzniknou fotky z generátoru (`obrazky-claude-code.md`, část 5), po zprávě s galerií spusť krok 2 znovu s `--images "<složka plánu>/muj-ai-byznys-obrazky/a"` navíc a napiš „Celý plán i s obrázky máš v PDF <kde>.“ Obrázky se samy dají pod svou kapitolu. Nakreslené obrázky `.svg` PDF nevezme, ty jsou jen v přehledu a v galerii.
- Po změně části ulož opravenou část přes `cast.py krok` a udělej, co výpis řekne: obnoví se přehled, stránka i PDF.
