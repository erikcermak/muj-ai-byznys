"""What „v kostce“ takes from the plan: saved sections of sekce-dokumentu.md first, chat sections as fallback."""

FIELD = ""  # the field's own row: „A: obor“, „A, obor: …“
DROP, MONEY, OFFER = "", "m", "o"
OFFERS = ("Moje nabídky",)

# (heading, keep, parts); part = (section names, first found wins: saved, then chat CZ/SK; labels)
CHAPTERS = (
    ("Jak budu vydělávat", DROP, ((("Jak budu vydělávat",), ("Způsob", "Konkrétně", "Co budu prodávat", "Jak mi budou platit")),)),
    ("Můj hlavní obor", DROP, ((("Moje 3 obory",), ("Země a město", FIELD, "Co udělám", "Problém")),)),
    ("Moji klienti", DROP, ((("Moji klienti",), ("Kdo", "Problém číslo 1", "Kdo to cítí", "Signály")),)),
    ("Moje nabídka", OFFER, ((OFFERS, ("Nabídka a garance", "Služba", "Ukázka hotové věci", "Garance")),)),
    ("Moje ceny", MONEY, ((("Moje ceny",), ("ceny", "Tvoje cena")),
                          (("Moje ceny",), ("věta na hovor",)))),
    ("Kde najdu klienty", DROP, ((("Kde najdu klienty",), (FIELD, "Co tam uděláš")),)),
    ("Prvních 30 dní", DROP, ((("Prvních 30 dní",), ("Pořadí", "Cíl", "Test poptávky")),)),
    ("Čísla mého byznysu", DROP, ((("Čísla mého byznysu",), ("Cíl měsíčně", "Klienti do cíle", "Kdy nejsem v minusu")),)),
    ("Moje firma a papíry", DROP, ((("Moje firma a papíry",), ("Co založím a kdy", "Kolik měsíčně a kolik odložím")),)),
    ("Nástroje na start", DROP, ((("Nástroje na start",), ("Hned", "Až bude první zakázka")),)),
    ("Další kroky", DROP, ((("Další kroky", "Ďalšie kroky"), None),)),
)
LEAD = "To nejdůležitější z tvého plánu: co budeš nabízet, komu a za kolik. Podrobnosti najdeš v celém plánu."
