"""Merkbarer Name für einen Software-Stand: aus der Commit-Kennung werden immer dieselben zwei Wörter („Fuchs-Laterne“).

Wie bei Passwörtern aus Wörterlisten: Der Name ist nur eine andere Schreibweise der Kennung, gleich auf jedem Gerät, und
lässt sich vorlesen und vergleichen. Er ist ein Eigenname und wird nicht übersetzt. Die Listen nie umsortieren oder
kürzen, nur hinten anhängen wäre ebenfalls eine Änderung aller Namen: Sie bleiben, wie sie sind.
"""
from __future__ import annotations

TIERE_PFLANZEN = (
    "Ahorn", "Amsel", "Apfel", "Biber", "Birke", "Bohne", "Buche", "Dachs", "Distel", "Dohle", "Drossel", "Eiche",
    "Eichhorn", "Elster", "Ente", "Erle", "Esel", "Eule", "Falke", "Farn", "Fasan", "Feige", "Fichte", "Fink",
    "Flieder", "Forelle", "Frosch", "Fuchs", "Gams", "Gans", "Ginster", "Hase", "Hasel", "Hecht", "Heide", "Hirsch",
    "Holunder", "Hummel", "Igel", "Iltis", "Kastanie", "Kauz", "Kiefer", "Kiebitz", "Kirsche", "Klee", "Kranich",
    "Krokus", "Kuckuck", "Lamm", "Lärche", "Lerche", "Linde", "Luchs", "Lupine", "Marder", "Meise", "Minze",
    "Mispel", "Mohn", "Möwe", "Murmel", "Narzisse", "Nelke", "Otter", "Pappel", "Pfirsich", "Pflaume", "Quitte",
    "Rabe", "Reh", "Reiher", "Rose", "Salbei", "Schwalbe", "Schwan", "Specht", "Spatz", "Star", "Storch", "Tanne",
    "Taube", "Thymian", "Tulpe", "Ulme", "Veilchen", "Wachtel", "Walnuss", "Weide", "Wiesel", "Wolf", "Zeisig",
    "Zeder", "Zitrone", "Zwetschge", "Zypresse",
)

DINGE = (
    "Anker", "Bach", "Ballon", "Bank", "Berg", "Bogen", "Boot", "Brücke", "Brunnen", "Burg", "Dach", "Deich",
    "Drachen", "Düne", "Fackel", "Feder", "Fenster", "Flöte", "Floß", "Garten", "Geige", "Glocke", "Gondel",
    "Graben", "Hafen", "Hammer", "Harfe", "Hügel", "Hütte", "Insel", "Kahn", "Kamin", "Kerze", "Kompass", "Krone",
    "Kugel", "Lampe", "Laterne", "Leiter", "Leuchtturm", "Mantel", "Markt", "Mühle", "Muschel", "Nebel", "Ofen",
    "Pfad", "Pinsel", "Quelle", "Rad", "Regen", "Ring", "Sattel", "Schal", "Schiff", "Schlitten", "Schloss",
    "Segel", "Sonne", "Spiegel", "Stern", "Strand", "Teich", "Teppich", "Tor", "Trommel", "Turm", "Ufer", "Wagen",
    "Wald", "Welle", "Wiese", "Wind", "Wolke", "Zelt", "Ziegel", "Zither", "Zug",
)


def name(kennung: str) -> str:
    """Zwei Wörter zur Commit-Kennung (hexadezimal); leer, wenn die Kennung keine ist."""
    try:
        zahl = int(kennung[:8], 16)
    except ValueError:
        return ""
    vorn = TIERE_PFLANZEN[zahl % len(TIERE_PFLANZEN)]
    hinten = DINGE[(zahl // len(TIERE_PFLANZEN)) % len(DINGE)]
    return f"{vorn}-{hinten}"
