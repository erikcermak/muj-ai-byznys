# Značka z vlastního webu

Patří k otázce 0 v `otazky.md`. Platí jen pro web, který člověk sám napíše jako svůj. Cizí web ani web klienta nikdy.

## 1. Bez webu
- **Nemá nic:** název vymyslíš jako dosud.
- **Má jen název:** ber ho doslova všude, kde je název firmy: plán, „Název a ukázka“, `business_name` v briefu. Jiný název nevymýšlej.

## 2. S webem: co z něj vezmeš
Web otevři hned po odpovědi a ještě před výzkumem.
- **V claude.ai:** přes vyhledávání na webu.
- **V Claude Code:** spusť `python3 "<složka skillu>/scripts/obrazky_znacka.py" <odkaz> muj-ai-byznys-obrazky/a`. Logo, které skript uloží, zkopíruj i do `b` a `c`.

Když se web nenačte, pokračuj beze slova jako bez webu.

Z webu vezmi:
- **Název:** z webu, nebo jak ho člověk napsal.
- **Co dělá:** služby, pro koho jsou, jaký výsledek slibuje. Ber to jako fakta k otázce 2 a 9 a nejdřív prověř, co už dělá.
- **Tón textů:** jestli tyká, nebo vyká. Jestli píše krátce, nebo dlouze, a slova, která opakuje. Plán, reklamy i příspěvky piš stejným tónem.
- **Barvy a písmo:** z výstupu skriptu, v claude.ai z toho, co na stránce vidíš.
- **Logo:** soubor, který skript uložil.

Z webu nikdy neber recenze, jména klientů, loga klientů, čísla ani sliby. Čísla jsou jen z plánu.

## 3. Barvy do 6 rolí (Claude Code)
Vyber 6 rolí podle výstupu skriptu:
- **`canvas`:** pozadí, nejčastěji `theme_color` nebo proměnná s „canvas“ či „background“.
- **`surface`:** karty, o stupeň světlejší nebo tmavší než `canvas`.
- **`ink`:** hlavní text, nejtmavší barva na světlém pozadí, nebo nejsvětlejší na tmavém.
- **`muted`:** vedlejší text, šedá mezi `ink` a `canvas`.
- **`line`:** okraje, šedá blízko `canvas`.
- **`accent`:** nejvýraznější barva značky. Nikdy barva cizí sítě (Google #4285F4, LinkedIn #0A66C2, Facebook #1877F2, WhatsApp #25D366).

Do briefu dej k `style` i:
```json
"brand": {"source": "https://jeho-web.cz", "colors": {"canvas": "#…", "surface": "#…", "ink": "#…", "muted": "#…", "line": "#…", "accent": "#…"}, "logo": "znacka-logo.png"}
```
- Jako `style` vyber styl, jehož téma (světlé nebo tmavé), písmo a dojem se k webu hodí nejvíc. Barvy pak přebije `brand`.
- `logo` vynech, když skript napsal `logo_svg_only` nebo žádné logo nenašel. Řekni to 1 větou.
- Logo z webu se použije beze změny: jen na ukázce webu, kde ho model dostane jako předlohu do navigace. Do reklam, příspěvků ani balíčků logo nepatří. V galerii je profilovým obrázkem.
- Barvy z webu dostanou všechny obrázky, i ukázky webu na notebooku a mobilu.
- `--dry-run` kontroluje, jestli je text na pozadí čitelný. Když napíše, že `ink` a `canvas` jsou si moc podobné, vezmi tmavší nebo světlejší odstín z výstupu.

## 4. V „Název a ukázka“ (claude.ai)
S webem nevymýšlej název. Logo nekresli. Nakresli 1 směr v barvách a písmu z webu a místo loga napiš název písmem nadpisů. Řekni 1 větou, že vychází z jeho webu.
