// ======================================
// CRUD - Gestion des utilisateurs
// ======================================

// 1. CREATE - Creer un utilisateur

CREATE (u:User {
    user_id: "TEST_U001",
    name: "Utilisateur Test",
    email: "test@example.com",
    city: "Sfax",
    role: "passenger",
    created_at: localdatetime()
})
RETURN u;

// 2. READ - Rechercher un utilisateur

MATCH (u:User {user_id: "TEST_U001"})
RETURN u;

// 3. UPDATE - Modifier un utilisateur

MATCH (u:User {user_id: "TEST_U001"})
SET u.city = "Tunis",
    u.role = "both"
RETURN u;

// 4. DELETE - Supprimer un utilisateur

MATCH (u:User {user_id: "TEST_U001"})
DELETE u;

// ==========================================
// CRUD - Gestion des reservations (BOOKED)
// ==========================================

// Creation d'un passager de test

CREATE (p:User {
    user_id: "TEST_U002",
    name: "Passager Test",
    email: "passager.test@example.com",
    city: "Bizerte",
    role: "passenger",
    created_at: localdatetime()
})
RETURN p;

// 1. CREATE - Creer une reservation

MATCH (p:User {user_id: "TEST_U002"})
MATCH (t:Trip {trip_id: "T0001"})

CREATE (p)-[b:BOOKED {
    booking_id: "TEST_B001",
    status: "pending",
    booked_at: localdatetime()
}]->(t)

RETURN p, b, t;

// 2. READ - Consulter une reservation

MATCH (p:User)-[b:BOOKED]->(t:Trip)
WHERE b.booking_id = "TEST_B001"

RETURN p.name AS passager,
       t.trip_id AS trajet,
       b.booking_id AS reservation,
       b.status AS statut,
       b.booked_at AS date_reservation;

// 3. UPDATE - Annuler une reservation

MATCH (p:User)-[b:BOOKED]->(t:Trip)
WHERE b.booking_id = "TEST_B001"

SET b.status = "cancelled"

RETURN p, b, t;

// 4. DELETE - Supprimer une reservation

MATCH ()-[b:BOOKED]->()
WHERE b.booking_id = "TEST_B001"

DELETE b;

// Suppression du passager de test

MATCH (p:User {user_id: "TEST_U002"})
DELETE p;

// Verification du nombre d'utilisateurs

MATCH (u:User)
RETURN count(u) AS total_users;

// Verification du nombre de reservations

MATCH ()-[b:BOOKED]->()
RETURN count(b) AS total_bookings;

