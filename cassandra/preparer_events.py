
import csv
from datetime import datetime

# Lire le fichier original
with open("data/events.csv", "r", encoding="utf-8") as fichier:

    lecteur = csv.DictReader(fichier)

    # Créer le fichier préparé
    with open(
        "data/events_prepared.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as sortie:

        colonnes = [
            "event_date",
            "event_hour",
            "event_type",
            "event_time",
            "event_id",
            "user_id",
            "trip_id"
        ]

        writer = csv.DictWriter(
            sortie,
            fieldnames=colonnes
        )

        writer.writeheader()

        # Parcourir les événements
        for ligne in lecteur:

            date_heure = datetime.fromisoformat(
                ligne["timestamp"]
            )

            writer.writerow({
                "event_date": date_heure.strftime("%Y-%m-%d"),
                "event_hour": date_heure.hour,
                "event_type": ligne["event_type"],
                "event_time": date_heure.strftime("%Y-%m-%d %H:%M:%S"),
                "event_id": ligne["event_id"],
                "user_id": ligne["user_id"],
                "trip_id": ligne["trip_id"]
            })

print("Fichier prepare avec succes !")
