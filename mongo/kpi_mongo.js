// KPI MongoDB du projet (covoiturage etudiant)
// Lance par mongo/import_mongo.ps1 ou seul (voir README).
// Peut etre relance plusieurs fois : il ne modifie pas les donnees.

use("covoit");

function titre(t) { print("\n=== " + t + " ==="); }

// ---------------------------------------------------------------
// 0. Preparation (au cas ou les dates seraient encore du texte)
// ---------------------------------------------------------------
db.trips.find({departure: {$type: "string"}}).forEach(d =>
  db.trips.updateOne({_id: d._id}, {$set: {departure: new Date(d.departure)}}));
db.bookings.find({booked_at: {$type: "string"}}).forEach(d =>
  db.bookings.updateOne({_id: d._id}, {$set: {booked_at: new Date(d.booked_at)}}));
db.trips.createIndex({trip_id: 1}, {unique: true});
db.bookings.createIndex({trip_id: 1});
db.users.createIndex({user_id: 1}, {unique: true});

// ---------------------------------------------------------------
// KPI 1 : trajets et reservations par ville et par mois
// ---------------------------------------------------------------
titre("KPI 1a - Nombre de trajets par ville de depart et par mois (mois | ville | nb)");
db.trips.aggregate([
  {$group: {
    _id: {ville: "$origin", mois: {$dateToString: {format: "%Y-%m", date: "$departure"}}},
    nb_trajets: {$sum: 1}
  }},
  {$sort: {"_id.mois": 1, "_id.ville": 1}}
]).forEach(r => print(r._id.mois + " | " + r._id.ville + " | " + r.nb_trajets));

titre("KPI 1b - Nombre de reservations par ville de depart et par mois (mois | ville | nb)");
db.bookings.aggregate([
  {$lookup: {from: "trips", localField: "trip_id", foreignField: "trip_id", as: "trip"}},
  {$unwind: "$trip"},
  {$group: {
    _id: {ville: "$trip.origin", mois: {$dateToString: {format: "%Y-%m", date: "$booked_at"}}},
    nb_reservations: {$sum: 1}
  }},
  {$sort: {"_id.mois": 1, "_id.ville": 1}}
]).forEach(r => print(r._id.mois + " | " + r._id.ville + " | " + r.nb_reservations));

// ---------------------------------------------------------------
// KPI 2 : note moyenne des conducteurs, top 10
// ---------------------------------------------------------------
titre("KPI 2 - Top 10 des conducteurs (note moyenne, au moins 5 avis)");
printjson(db.reviews.aggregate([
  {$group: {_id: "$driver_id", moyenne: {$avg: "$rating"}, nb_avis: {$sum: 1}}},
  {$match: {nb_avis: {$gte: 5}}},
  {$sort: {moyenne: -1, nb_avis: -1, _id: 1}},
  {$limit: 10},
  {$lookup: {from: "users", localField: "_id", foreignField: "user_id", as: "u"}},
  {$unwind: "$u"},
  {$project: {_id: 0, driver_id: "$_id", nom: "$u.name", ville: "$u.city",
              moyenne: {$round: ["$moyenne", 2]}, nb_avis: 1}}
]).toArray());

// ---------------------------------------------------------------
// KPI 3 : taux de remplissage (places reservees / places offertes)
// Place reservee = reservation non annulee (completed ou pending), 1 place par reservation.
// ---------------------------------------------------------------
titre("KPI 3a - Taux de remplissage global");
const offertes = db.trips.aggregate([{$group: {_id: null, n: {$sum: "$seats"}}}]).toArray()[0].n;
const reservees = db.bookings.countDocuments({status: {$ne: "cancelled"}});
print("Places offertes  : " + offertes);
print("Places reservees : " + reservees);
print("Taux de remplissage : " + (100 * reservees / offertes).toFixed(2) + " %");

titre("KPI 3b - Taux de remplissage par ville de depart");
db.trips.aggregate([
  {$lookup: {from: "bookings", localField: "trip_id", foreignField: "trip_id", as: "b"}},
  {$project: {origin: 1, seats: 1,
    reserved: {$size: {$filter: {input: "$b", cond: {$ne: ["$$this.status", "cancelled"]}}}}}},
  {$group: {_id: "$origin", places_offertes: {$sum: "$seats"}, places_reservees: {$sum: "$reserved"}}},
  {$project: {places_offertes: 1, places_reservees: 1,
    taux_pct: {$round: [{$multiply: [{$divide: ["$places_reservees", "$places_offertes"]}, 100]}, 2]}}},
  {$sort: {taux_pct: -1}}
]).forEach(r => print(r._id + " | offertes " + r.places_offertes +
                      " | reservees " + r.places_reservees + " | " + r.taux_pct + " %"));

// ---------------------------------------------------------------
// KPI 4 : taux d'annulation
// ---------------------------------------------------------------
titre("KPI 4a - Taux d'annulation global");
const total = db.bookings.countDocuments();
const annulees = db.bookings.countDocuments({status: "cancelled"});
print("Reservations      : " + total);
print("Reservations annulees : " + annulees);
print("Taux d'annulation : " + (100 * annulees / total).toFixed(2) + " %");

titre("KPI 4b - Taux d'annulation par mois de reservation (mois | total | annulees | taux)");
db.bookings.aggregate([
  {$group: {
    _id: {$dateToString: {format: "%Y-%m", date: "$booked_at"}},
    total: {$sum: 1},
    annulees: {$sum: {$cond: [{$eq: ["$status", "cancelled"]}, 1, 0]}}
  }},
  {$sort: {_id: 1}}
]).forEach(r => print(r._id + " | " + r.total + " | " + r.annulees + " | " +
                      (100 * r.annulees / r.total).toFixed(2) + " %"));

print("\nFin des KPI MongoDB.");
