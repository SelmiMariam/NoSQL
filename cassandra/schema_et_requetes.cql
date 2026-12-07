-- PROJET COVOITURAGE : PARTIE CASSANDRA
-- A executer dans cqlsh.
-- Ne pas recreer les tables si elles existent deja.

CREATE KEYSPACE IF NOT EXISTS covoiturage
WITH replication = {
    'class': 'SimpleStrategy',
    'replication_factor': 1
};

USE covoiturage;

-- 1. Events par date et heure
CREATE TABLE IF NOT EXISTS events_by_hour (
    event_date date,
    event_hour int,
    event_time timestamp,
    event_id text,
    user_id text,
    event_type text,
    trip_id text,
    PRIMARY KEY ((event_date, event_hour), event_time, event_id)
) WITH CLUSTERING ORDER BY (event_time ASC, event_id ASC);

-- 2. Events par date, heure et type
CREATE TABLE IF NOT EXISTS events_by_type_hour (
    event_date date,
    event_hour int,
    event_type text,
    event_time timestamp,
    event_id text,
    user_id text,
    trip_id text,
    PRIMARY KEY ((event_date, event_hour, event_type), event_time, event_id)
) WITH CLUSTERING ORDER BY (event_time ASC, event_id ASC);

-- 3. Bookings par trajet
CREATE TABLE IF NOT EXISTS bookings_by_trip (
    trip_id text,
    booked_at timestamp,
    booking_id text,
    passenger_id text,
    status text,
    PRIMARY KEY ((trip_id), booked_at, booking_id)
) WITH CLUSTERING ORDER BY (booked_at ASC, booking_id ASC);

-- 4. Reviews par conducteur
CREATE TABLE IF NOT EXISTS reviews_by_driver (
    driver_id text,
    review_id text,
    booking_id text,
    passenger_id text,
    rating int,
    comment text,
    PRIMARY KEY ((driver_id), review_id)
);

-- IMPORTATION : les fichiers prepares doivent etre dans ./data
-- (monte dans le conteneur sous /data/import).

-- COPY events_by_hour (event_date,event_hour,event_time,event_id,user_id,event_type,trip_id)
-- FROM '/data/import/events_prepared.csv' WITH HEADER = TRUE;

-- COPY events_by_type_hour (event_date,event_hour,event_type,event_time,event_id,user_id,trip_id)
-- FROM '/data/import/events_prepared.csv' WITH HEADER = TRUE;

-- COPY bookings_by_trip (trip_id,booked_at,booking_id,passenger_id,status)
-- FROM '/data/import/bookings_prepared.csv' WITH HEADER = TRUE;

-- COPY reviews_by_driver (driver_id,review_id,booking_id,passenger_id,rating,comment)
-- FROM '/data/import/reviews_prepared.csv' WITH HEADER = TRUE;

-- EXEMPLES DE REQUETES
SELECT COUNT(*) FROM events_by_hour
WHERE event_date = '2026-09-07' AND event_hour = 22;

SELECT event_id, event_type, event_time
FROM events_by_type_hour
WHERE event_date = '2026-09-07'
AND event_hour = 22 AND event_type = 'search';

SELECT COUNT(*) FROM bookings_by_trip WHERE trip_id = 'T1025';

SELECT booking_id, passenger_id, status, booked_at
FROM bookings_by_trip WHERE trip_id = 'T1025';

SELECT review_id, passenger_id, rating, comment
FROM reviews_by_driver WHERE driver_id = 'U0063';

-- CRUD de test (utiliser une cle de test distincte)
-- INSERT INTO reviews_by_driver
-- (driver_id,review_id,booking_id,passenger_id,rating,comment)
-- VALUES ('U0063','R_TEST','B_TEST','U0001',5,'Excellent conducteur');
-- SELECT * FROM reviews_by_driver
-- WHERE driver_id='U0063' AND review_id='R_TEST';
-- UPDATE reviews_by_driver SET rating=4
-- WHERE driver_id='U0063' AND review_id='R_TEST';
-- DELETE FROM reviews_by_driver
-- WHERE driver_id='U0063' AND review_id='R_TEST';

-- EXPORTS POUR PYTHON
-- COPY reviews_by_driver (driver_id,review_id,booking_id,passenger_id,rating,comment)
-- TO '/data/import/reviews_export.csv' WITH HEADER = TRUE;
-- COPY bookings_by_trip (trip_id,booked_at,booking_id,passenger_id,status)
-- TO '/data/import/bookings_export.csv' WITH HEADER = TRUE;
