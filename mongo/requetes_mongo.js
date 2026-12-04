// Requetes MongoDB du projet (covoiturage etudiant).
// Lance automatiquement par mongo/import_mongo.ps1
// Peut etre relance plusieurs fois sans erreur.

use("covoit");

function titre(t) { print("\n=== " + t + " ==="); }

// ---------------------------------------------------------------------
// 0. PREPARATION : conversion des dates + index
// ---------------------------------------------------------------------
titre("0. Preparation (dates et index)");

db.users.find({created_at: {$type: "string"}}).forEach(d =>
  db.users.updateOne({_id: d._id}, {$set: {created_at: new Date(d.created_at)}}));
db.trips.find({departure: {$type: "string"}}).forEach(d =>
  db.trips.updateOne({_id: d._id}, {$set: {departure: new Date(d.departure)}}));
db.bookings.find({booked_at: {$type: "string"}}).forEach(d =>
  db.bookings.updateOne({_id: d._id}, {$set: {booked_at: new Date(d.booked_at)}}));

db.users.createIndex({user_id: 1}, {unique: true});
db.trips.createIndex({trip_id: 1}, {unique: true});
db.trips.createIndex({origin: 1, destination: 1});
db.reviews.createIndex({driver_id: 1});
db.reviews.createIndex({passenger_id: 1});
db.bookings.createIndex({trip_id: 1});
db.bookings.createIndex({passenger_id: 1});

print("users    : " + db.users.countDocuments());
print("trips    : " + db.trips.countDocuments());
print("bookings : " + db.bookings.countDocuments());
print("reviews  : " + db.reviews.countDocuments());

// ---------------------------------------------------------------------
// 1. GESTION DES UTILISATEURS
// ---------------------------------------------------------------------
titre("1.1 Creer un utilisateur");
db.users.deleteOne({user_id: "U0501"});   // pour pouvoir relancer le script
db.users.insertOne({
  user_id: "U0501", name: "Test User", email: "test@example.com",
  city: "Sfax", role: "both", created_at: new Date()
});

titre("1.2 Consulter / rechercher un utilisateur par identifiant");
printjson(db.users.findOne({user_id: "U0501"}, {_id: 0}));

titre("1.3 Modifier une information (ville)");
db.users.updateOne({user_id: "U0501"}, {$set: {city: "Tunis"}});
printjson(db.users.findOne({user_id: "U0501"}, {_id: 0}));

titre("1.4 Rechercher des utilisateurs (conducteurs de Sousse)");
printjson(db.users.find({city: "Sousse", role: {$in: ["driver", "both"]}},
                        {_id: 0, user_id: 1, name: 1, city: 1, role: 1}).limit(5).toArray());

// ---------------------------------------------------------------------
// 2. GESTION DES CONTENUS (catalogue de trajets)
// ---------------------------------------------------------------------
titre("2.1 Consulter le catalogue (5 premiers trajets)");
printjson(db.trips.find({}, {_id: 0}).limit(5).toArray());

titre("2.2 Rechercher des trajets Sousse vers Tunis a moins de 20 TND");
printjson(db.trips.find({origin: "Sousse", destination: "Tunis", price_tnd: {$lt: 20}},
                        {_id: 0}).limit(5).toArray());

titre("2.3 Informations associees a un trajet");
printjson(db.trips.findOne({trip_id: "T1025"}, {_id: 0}));

titre("2.4 Nombre de trajets par ville de depart");
printjson(db.trips.aggregate([
  {$group: {_id: "$origin", nb_trajets: {$sum: 1}}},
  {$sort: {nb_trajets: -1}}
]).toArray());

// ---------------------------------------------------------------------
// 3. NOTATIONS (avis)
// ---------------------------------------------------------------------
titre("3.1 Enregistrer un avis (sur la reservation B0001)");
db.reviews.deleteOne({review_id: "R9999"});   // pour pouvoir relancer le script
const b = db.bookings.findOne({booking_id: "B0001"});
const t = db.trips.findOne({trip_id: b.trip_id});
db.reviews.insertOne({
  review_id: "R9999", booking_id: b.booking_id,
  passenger_id: b.passenger_id, driver_id: t.driver_id,
  rating: 5, comment: "Super trajet"
});
printjson(db.reviews.findOne({review_id: "R9999"}, {_id: 0}));

titre("3.2 Avis recus par un conducteur");
printjson(db.reviews.find({driver_id: "U0207"}, {_id: 0}).limit(5).toArray());

titre("3.3 Avis donnes par un passager");
printjson(db.reviews.find({passenger_id: b.passenger_id}, {_id: 0}).toArray());

titre("3.4 Note moyenne d'un conducteur donne");
printjson(db.reviews.aggregate([
  {$match: {driver_id: "U0207"}},
  {$group: {_id: "$driver_id", moyenne: {$avg: "$rating"}, nb_avis: {$sum: 1}}}
]).toArray());

titre("3.5 Top 5 des conducteurs les mieux notes (au moins 5 avis)");
printjson(db.reviews.aggregate([
  {$group: {_id: "$driver_id", moyenne: {$avg: "$rating"}, nb_avis: {$sum: 1}}},
  {$match: {nb_avis: {$gte: 5}}},
  {$sort: {moyenne: -1, nb_avis: -1}},
  {$limit: 5}
]).toArray());

// ---------------------------------------------------------------------
// 4. RESERVATIONS (lien passager - trajet)
// ---------------------------------------------------------------------
titre("4.1 Nombre de reservations par statut");
printjson(db.bookings.aggregate([
  {$group: {_id: "$status", nb: {$sum: 1}}},
  {$sort: {nb: -1}}
]).toArray());

titre("4.2 Reservations d'un trajet");
printjson(db.bookings.find({trip_id: "T1025"}, {_id: 0}).toArray());

print("\nFin du script MongoDB.");
