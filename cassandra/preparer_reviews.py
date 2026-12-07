
import csv

with open("data/reviews.csv", "r", encoding="utf-8") as fichier:
    lecteur = csv.DictReader(fichier)

    with open("data/reviews_prepared.csv", "w", newline="", encoding="utf-8") as sortie:
        colonnes = [
            "driver_id",
            "review_id",
            "booking_id",
            "passenger_id",
            "rating",
            "comment"
        ]

        writer = csv.DictWriter(sortie, fieldnames=colonnes)
        writer.writeheader()

        for ligne in lecteur:
            writer.writerow({
                "driver_id": ligne["driver_id"],
                "review_id": ligne["review_id"],
                "booking_id": ligne["booking_id"],
                "passenger_id": ligne["passenger_id"],
                "rating": ligne["rating"],
                "comment": ligne["comment"]
            })

print("Reviews preparees avec succes !")
