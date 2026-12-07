import csv
from collections import Counter

compteur = Counter()

with open("data/events_prepared.csv", "r", encoding="utf-8") as fichier:
    lecteur = csv.DictReader(fichier)

    for ligne in lecteur:
        if ligne["event_type"] == "search":
            heure = int(ligne["event_hour"])
            compteur[heure] += 1

print("Nombre de recherches par heure :")

for heure, nombre in sorted(compteur.items()):
    print(f"{heure:02d}:00 - {nombre}")

print("\nHeure avec le plus de recherches :")
print(compteur.most_common(1)[0])