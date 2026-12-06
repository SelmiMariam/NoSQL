
import csv
from collections import defaultdict, Counter

reviews = defaultdict(list)
distribution = Counter()

with open("data/reviews_export.csv", "r", encoding="utf-8") as fichier:
    lecteur = csv.DictReader(fichier)

    for ligne in lecteur:
        driver = ligne["driver_id"]
        rating = int(ligne["rating"])

        reviews[driver].append(rating)
        distribution[rating] += 1

# Moyenne et nombre de reviews par conducteur
resultats = []

for driver, notes in reviews.items():
    moyenne = sum(notes) / len(notes)

    resultats.append({
        "driver": driver,
        "nombre_reviews": len(notes),
        "moyenne": moyenne
    })

# Trier par moyenne décroissante
resultats.sort(key=lambda x: x["moyenne"], reverse=True)

print("=== TOP 10 CONDUCTEURS ===")

for resultat in resultats[:10]:
    print(
        resultat["driver"],
        "| Reviews:", resultat["nombre_reviews"],
        "| Moyenne:", round(resultat["moyenne"], 2)
    )

print("\n=== DISTRIBUTION DES NOTES ===")

for note in sorted(distribution):
    print(f"Note {note}: {distribution[note]} reviews")

print("\nNombre total de conducteurs:", len(reviews))
print("Nombre total de reviews:", sum(distribution.values()))
