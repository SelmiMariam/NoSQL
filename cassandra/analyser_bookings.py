
import csv
from collections import Counter

statuts = Counter()

with open("data/bookings_export.csv", "r", encoding="utf-8") as fichier:
    lecteur = csv.DictReader(fichier)

    for ligne in lecteur:
        statuts[ligne["status"]] += 1

print("=== REPARTITION DES BOOKINGS PAR STATUT ===")

total = sum(statuts.values())

for statut, nombre in statuts.items():
    pourcentage = (nombre / total) * 100

    print(
        statut,
        "| Nombre:", nombre,
        "| Pourcentage:", round(pourcentage, 2), "%"
    )

print("\nTotal bookings:", total)

