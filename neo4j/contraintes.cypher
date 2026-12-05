// Unicite des utilisateurs
CREATE CONSTRAINT user_id_unique IF NOT EXISTS
FOR (u:User)
REQUIRE u.user_id IS UNIQUE;

// Unicite des trajets
CREATE CONSTRAINT trip_id_unique IF NOT EXISTS
FOR (t:Trip)
REQUIRE t.trip_id IS UNIQUE;

// Unicite des villes
CREATE CONSTRAINT city_name_unique IF NOT EXISTS
FOR (c:City)
REQUIRE c.name IS UNIQUE;