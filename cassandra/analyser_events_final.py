
import csv
from collections import Counter

types = Counter()
heures = Counter()

with open("data/events.csv", "r", encoding="utf-8") as fichier:
    lecteur = csv.DictReader(fichier)

    for ligne in lecteur:
        types[ligne["event_type"]] += 1
        heure = ligne["timestamp"][11:13]
        heures[heure] += 1

print("=== EVENTS PAR TYPE ===")

for event, nombre in types.most_common():
    print(event, ":", nombre)

print("\n=== TOP 5 HEURES D'ACTIVITE ===")

for heure, nombre in heures.most_common(5):
    print(heure + "h :", nombre)

print("\nTotal events:", sum(types.values()))
