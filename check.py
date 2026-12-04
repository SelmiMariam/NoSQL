import csv, json
users = {r["user_id"] for r in csv.DictReader(open("data/users.csv", encoding="utf-8"))}
trips = {t["trip_id"] for t in json.load(open("data/trips.json", encoding="utf-8"))}
bookings = list(csv.DictReader(open("data/bookings.csv", encoding="utf-8")))

assert all(b["passenger_id"] in users and b["trip_id"] in trips for b in bookings)
print("OK : tous les identifiants sont cohérents")
