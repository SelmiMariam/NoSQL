import csv
from datetime import datetime

with open("data/bookings.csv", "r", encoding="utf-8") as fichier:
    lecteur = csv.DictReader(fichier)

    with open("data/bookings_prepared.csv", "w", newline="", encoding="utf-8") as sortie:
        colonnes = [
            "trip_id",
            "booked_at",
            "booking_id",
            "passenger_id",
            "status"
        ]

        writer = csv.DictWriter(sortie, fieldnames=colonnes)
        writer.writeheader()

        for ligne in lecteur:
            date_heure = datetime.fromisoformat(ligne["booked_at"])

            writer.writerow({
                "trip_id": ligne["trip_id"],
                "booked_at": date_heure.strftime("%Y-%m-%d %H:%M:%S"),
                "booking_id": ligne["booking_id"],
                "passenger_id": ligne["passenger_id"],
                "status": ligne["status"]
            })

print("Bookings preparees avec succes !")