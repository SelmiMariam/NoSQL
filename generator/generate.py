import csv, json, random
from datetime import timedelta
from faker import Faker

fake = Faker("fr_FR")
Faker.seed(42)
random.seed(42)

CITIES = ["Sfax", "Tunis", "Sousse", "Monastir", "Nabeul", "Gabès", "Gafsa", "Bizerte"]
N_USERS, N_TRIPS, N_BOOKINGS, N_EVENTS = 500, 2000, 5000, 50000

# --- Users ---
users = []
for i in range(1, N_USERS + 1):
    users.append({
        "user_id": f"U{i:04d}",
        "name": fake.name(),
        "email": fake.unique.email(),
        "city": random.choice(CITIES),
        "role": random.choices(["driver", "passenger", "both"], [0.2, 0.5, 0.3])[0],
        "created_at": fake.date_time_between("-2y", "now").isoformat(),
    })
drivers = [u for u in users if u["role"] in ("driver", "both")]
passengers = [u for u in users if u["role"] in ("passenger", "both")]

# --- Trips ---
trips = []
for i in range(1, N_TRIPS + 1):
    origin, dest = random.sample(CITIES, 2)
    trips.append({
        "trip_id": f"T{i:04d}",
        "driver_id": random.choice(drivers)["user_id"],
        "origin": origin,
        "destination": dest,
        "departure": fake.date_time_between("-6M", "+1M").isoformat(),
        "seats": random.randint(1, 4),
        "price_tnd": random.randint(5, 40),
    })
trip_by_id = {t["trip_id"]: t for t in trips}

# --- Bookings ---
bookings, seen, taken = [], set(), {}
attempts = 0
while len(bookings) < N_BOOKINGS and attempts < N_BOOKINGS * 5:
    attempts += 1
    t = random.choice(trips)
    p = random.choice(passengers)["user_id"]
    key = (t["trip_id"], p)
    if p == t["driver_id"] or key in seen or taken.get(t["trip_id"], 0) >= t["seats"]:
        continue
    seen.add(key)
    taken[t["trip_id"]] = taken.get(t["trip_id"], 0) + 1
    bookings.append({
        "booking_id": f"B{len(bookings)+1:04d}",
        "trip_id": t["trip_id"],
        "passenger_id": p,
        "status": random.choices(["completed", "cancelled", "pending"], [0.7, 0.15, 0.15])[0],
        "booked_at": fake.date_time_between("-6M", "now").isoformat(),
    })

# --- Reviews (sur les réservations terminées) ---
reviews = []
for b in bookings:
    if b["status"] == "completed" and random.random() < 0.6:
        reviews.append({
            "review_id": f"R{len(reviews)+1:04d}",
            "booking_id": b["booking_id"],
            "passenger_id": b["passenger_id"],
            "driver_id": trip_by_id[b["trip_id"]]["driver_id"],
            "rating": random.choices([1, 2, 3, 4, 5], [0.05, 0.05, 0.15, 0.35, 0.4])[0],
            "comment": fake.sentence(nb_words=8),
        })

# --- Events (logs) ---
events = []
for i in range(1, N_EVENTS + 1):
    events.append({
        "event_id": f"E{i:06d}",
        "user_id": random.choice(users)["user_id"],
        "event_type": random.choice(["login", "search", "view_trip", "book_click"]),
        "trip_id": random.choice(trips)["trip_id"],
        "timestamp": fake.date_time_between("-3M", "now").isoformat(),
    })

# --- Écriture ---
def write_csv(name, rows):
    with open(f"data/{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

write_csv("users", users)
write_csv("bookings", bookings)
write_csv("reviews", reviews)
write_csv("events", events)
with open("data/trips.json", "w", encoding="utf-8") as f:
    json.dump(trips, f, ensure_ascii=False, indent=2)

print(len(users), "users,", len(trips), "trips,", len(bookings), "bookings,",
      len(reviews), "reviews,", len(events), "events")