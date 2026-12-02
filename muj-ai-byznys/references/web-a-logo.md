# Web a 3 loga, jen na přání (píšeš je ty, ne generátor)

Celou prodejní stránku a 3 loga jako soubory dělej jen tehdy, když o ně člověk požádá. Výchozí sada obrázků je bez nich (`obrazky-claude-code.md`, část 2). Generátor je nekreslí, rozmazal by je, napíšeš je sám. V Claude Code je na přání ulož vedle `brief.json` té nabídky a zapiš do jejího briefu (`"web"`, `"logos"`). Na claude.ai pošli web na přání jako 1 HTML artefakt, místo fotky dej SVG nebo CSS scénu (`design.md`). Pravidla z části 2 platí pro každé logo, které nakreslíš.

## 1. web.html: prodejní stránka tvé nabídky
Čte ji majitel firmy, kterému nabídku prodáváš (`viewer` kupujici). Stránka má tyhle sekce v tomhle pořadí, každou na celou šířku:
1. **Hlavička:** logo 1 a název firmy vlevo, 3 odkazy na kotvy (`#nabidka`, `#jak`, `#otazky`), vpravo 1 tlačítko. Na mobilu odkazy schovej (`@media (max-width: 720px)`), zůstanou logo a tlačítko.
2. **Hero:** pozadí celé sekce je fotka z ukázky s lookem `foto-hero`, kterou kvůli webu přidáš do `assets`: `background: linear-gradient(…barvy stylu…), url(<soubor>) center/cover`. Jméno souboru vypíše `--dry-run`. Text leží na prázdné straně fotky: nadpis, 1 věta, 2 tlačítka. Přechod drží text čitelný, a když fotka chybí (`--dry-run`), zbude jen přechod, nikdy rozbitý obrázek. Sekce má výšku `min-height: 560px`, na mobilu 480 px.
3. **2 až 4 výhody:** každá má ikonu, krátký nadpis a 1 větu. Věta vede od problému klienta z plánu k výsledku.
4. **Jak to funguje** (`id="jak"`): 3 kroky s čísly 1, 2, 3.
5. **Nabídka** (`id="nabidka"`): název 🏆 nabídky, části a bonusy z `offer` s hodnotou, hodnota celkem, cena. Když má část vlastní ukázku `part`, dej k ní její obrázek (`<img src="<soubor>" alt="…">`, jméno z `--dry-run`). Pod tím jsou doslova garance a omezení.
6. **Otázky** (`id="otazky"`): 3 časté otázky klienta s krátkou odpovědí, v `<details><summary>`.
7. **Pás s výzvou:** 1 nadpis a 1 tlačítko.
8. **Patička** (`<footer>`): logo a texty podle `texty-obrazku.md`, část „Sekce prodejní stránky“.

Texty:
- Všechna slova jdou přes `texty-obrazku.md`, stejně jako texty reklam: tam jsou i délky nadpisů a obsah patičky. Piš je krátce, konkrétně a bez pomlček.
- Částky, procenta a čísla jen doslova z `offer`. Žádná jména lidí ani cizích firem, žádné hvězdičky, recenze, počty klientů.
- Tlačítka vedou na kotvu `#nabidka`. `mailto:` jen s e-mailem z plánu, prázdný `mailto:` skript vrátí.

Vzhled:
- Barvy jen z `style` (`scripts/obrazky-styly-*.json`, `colors`) v hex, k tomu `#fff` a `#000`. Průhlednost přes 8místný hex (`#0B355899`). Písmo z jeho `fonts` přes 1 odkaz na Google Fonts.
- Hodně vzduchu: sekce `padding` aspoň 72 px na počítači a 48 px na mobilu, šířka obsahu nejvýš 1120 px. Žádné prázdné díry: obrázek má `width:100%;height:auto` a nikdy není širší, než je.
- Nadpis hero má `clamp(36px, 6vw, 64px)`, text 17 až 18 px. Mřížky mají `repeat(auto-fit, minmax(min(280px, 100%), 1fr))`, ať se na 390 px poskládají pod sebe.
- Karty, stíny a zaoblení podle `shape` a `components` ve `style`. 1 zvýrazněná karta v nabídce, zbytek tichý.

**Ikony** jen z `scripts/ikony-lucide-*.json` (Lucide, licence ISC v `ikony-lucide-LICENSE.txt`). Vlož je přímo do stránky:
`<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">…obsah z JSON…</svg>`
Vyber ikonu podle významu (`clock`, `calendar-check`, `message-circle`, `shield-check`). Ikony nekresli sám a `star` nikdy nedávej k hodnocení.

Technika, bez které skript web vrátí:
- `<!doctype html>`, `<meta charset="utf-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1">`, CSS v `<style>`, nejvýš 512 KB. Stránka musí mít sekce s `id` `nabidka`, `jak`, `otazky` a `<footer>`.
- Jen obyčejné značky textu, sekcí, obrázků, tabulek a SVG tvarů. Bez `<script>`, formulářů, rámců, videa, `on…=`, `srcset`, `@import`, `@font-face`, `\` v CSS a textu v `content:`. Odkazy jen `#…` a `mailto:` s adresou, obrázky a `url()` jen z ukázek briefu (jména z `--dry-run`) nebo `data:image/`, písmo jen Google Fonts.
- Skript stránku přestaví ze schválených značek a galerie ukáže jen tu přestavěnou kopii (`galerie-web.html`). Zkontroluje každé slovo a barvy a ověří, že stránka nese cenu, garanci, omezení a štítek AI.

## 2. 3 loga: 3 různé nápady
Když člověk chce loga, jsou vždy přesně 3. Ulož `logo-1.svg`, `logo-2.svg`, `logo-3.svg`, do briefu `"logos": ["logo-1.svg", "logo-2.svg", "logo-3.svg"]`. Galerie každé logo ukáže s názvem firmy písmem nadpisů na světlém i tmavém pozadí. Logo 1 je v hlavičce webu a v galerii profilový obrázek, nikdy ne v samotném obrázku reklamy, příspěvku ani balíčku.
1. **Monogram:** počáteční písmeno názvu poskládané z tvarů (`path`), ne písmem.
2. **Symbol z produktu:** 1 věc, kterou produkt dělá, zjednodušená na 1 až 2 tvary (bublina s fajfkou, klíč, kalendářový list).
3. **Geometrická značka:** 2 až 3 jednoduché tvary s 1 nápadem (otevřený kruh, 2 překryté obdélníky).

Pravidla:
- Kořen `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">`. Jen `path`, `circle`, `ellipse`, `rect`, `line`, `polyline`, `polygon`, `g`, případně `defs` s přechodem. 1 až 14 tvarů, nejvýš 30 KB.
- Bez `<text>`, `<image>`, `<use>`, `<style>`, `<a>`, komentářů, `on…=` a atributu `style`. Barvy jen `currentColor` (hlavní barva, ať logo funguje na světlém i tmavém pozadí), `none` a hex barvy ze `style`, nikdy bílá ani černá. Díru do tvaru udělej přes `fill-rule="evenodd"` nebo `mask`, ne bílým tvarem navrch. Přechod jen výjimečně a s vlastním `id` (`logo2-g`).
- Musí se přečíst i ve 32 px: silné tvary, žádné tenké čáry pod 4 jednotky, žádné drobnosti.
- Žádné klišé AI (mozek, žárovka, robot, glóbus, vlnovka, jiskry), žádná podoba se známou značkou. 3 loga se liší na první pohled.
