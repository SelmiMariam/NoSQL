import json
import csv

# Lire les données JSON
with open("data/trips.json", "r", encoding="utf-8") as f:
    trips = json.load(f)

# Convertir les données en CSV
with open("data/trips.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=trips[0].keys())
    writer.writeheader()
    writer.writerows(trips)

print(f"{len(trips)} trajets convertis avec succes.")