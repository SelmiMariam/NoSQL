// 1. Importation des utilisateurs

LOAD CSV WITH HEADERS FROM 'file:///users.csv' AS row

MERGE (u:User {user_id: row.user_id})

SET u.name = row.name,
    u.email = row.email,
    u.city = row.city,
    u.role = row.role,
    u.created_at = localdatetime(row.created_at);

// 2. Importation des trajets

LOAD CSV WITH HEADERS FROM 'file:///trips.csv' AS row

MERGE (t:Trip {trip_id: row.trip_id})

SET t.departure = localdatetime(row.departure),
    t.seats = toInteger(row.seats),
    t.price_tnd = toInteger(row.price_tnd);

// 3. Creation des villes et des relations

LOAD CSV WITH HEADERS FROM 'file:///trips.csv' AS row

MATCH (t:Trip {trip_id: row.trip_id})
MATCH (u:User {user_id: row.driver_id})

MERGE (origine:City {name: row.origin})
MERGE (destination:City {name: row.destination})

MERGE (u)-[:DRIVES]->(t)
MERGE (t)-[:FROM]->(origine)
MERGE (t)-[:TO]->(destination);

// 4. Importation des reservations

LOAD CSV WITH HEADERS FROM 'file:///bookings.csv' AS row

MATCH (u:User {user_id: row.passenger_id})
MATCH (t:Trip {trip_id: row.trip_id})

MERGE (u)-[r:BOOKED {booking_id: row.booking_id}]->(t)

SET r.status = row.status,
    r.booked_at = localdatetime(row.booked_at);

// 5. Importation des avis

LOAD CSV WITH HEADERS FROM 'file:///reviews.csv' AS row

MATCH (p:User {user_id: row.passenger_id})
MATCH (c:User {user_id: row.driver_id})

MERGE (p)-[r:RATED {review_id: row.review_id}]->(c)

SET r.booking_id = row.booking_id,
    r.rating = toInteger(row.rating),
    r.comment = row.comment;