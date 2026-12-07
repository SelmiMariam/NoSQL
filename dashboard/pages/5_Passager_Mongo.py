from datetime import datetime

import pandas as pd
import streamlit as st

from services.mongo_service import (
    get_client,
    get_db,
    aggregate
)

# ==========================================
# Configuration de la page
# ==========================================

st.set_page_config(
    page_title="Espace passager - MongoDB",
    page_icon="🧑‍🤝‍🧑",
    layout="wide"
)

st.title("Espace passager - MongoDB")

st.write(
    "Consultez vos réservations, vos avis "
    "et recherchez un trajet disponible."
)

# ==========================================
# Verification de la connexion
# ==========================================

try:
    get_client().admin.command("ping")

except Exception as e:
    st.error(f"Erreur de connexion : {e}")
    st.stop()

db = get_db()

# ==========================================
# Selection du passager
# ==========================================

st.divider()
st.header("Mon profil")

passagers = list(db.users.find(
    {"role": {"$in": ["passenger", "both"]}},
    {"_id": 0, "user_id": 1, "name": 1}
).sort("name", 1))

if not passagers:
    st.warning("Aucun passager disponible.")
    st.stop()

noms = {p["user_id"]: p["name"] for p in passagers}

passager_id = st.selectbox(
    "Sélectionnez un passager",
    options=list(noms.keys()),
    format_func=lambda uid: f"{uid} - {noms[uid]}"
)

profil = db.users.find_one({"user_id": passager_id}, {"_id": 0})

col1, col2, col3 = st.columns(3)

col1.metric("Nom", profil["name"])
col2.metric("Ville", profil["city"])
col3.metric("Rôle", profil["role"])

# ==========================================
# Mes reservations
# ==========================================

st.divider()
st.header("Mes réservations")

reservations = aggregate("bookings", [
    {"$match": {"passenger_id": passager_id}},
    {"$lookup": {
        "from": "trips",
        "localField": "trip_id",
        "foreignField": "trip_id",
        "as": "t"
    }},
    {"$unwind": "$t"},
    {"$lookup": {
        "from": "users",
        "localField": "t.driver_id",
        "foreignField": "user_id",
        "as": "c"
    }},
    {"$unwind": "$c"},
    {"$project": {
        "_id": 0,
        "booking_id": 1,
        "statut": "$status",
        "reserve_le": "$booked_at",
        "trajet_id": "$trip_id",
        "depart": "$t.origin",
        "arrivee": "$t.destination",
        "date_depart": "$t.departure",
        "prix": "$t.price_tnd",
        "conducteur": "$c.name"
    }},
    {"$sort": {"reserve_le": -1}}
])

if reservations.empty:

    st.info("Ce passager n'a effectué aucune réservation.")

else:

    nb_total = len(reservations)
    nb_terminees = int((reservations["statut"] == "completed").sum())
    nb_attente = int((reservations["statut"] == "pending").sum())
    nb_annulees = int((reservations["statut"] == "cancelled").sum())

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Réservations", nb_total)
    col2.metric("Terminées", nb_terminees)
    col3.metric("En attente", nb_attente)
    col4.metric("Annulées", nb_annulees)

    libelles = {
        "completed": "Terminée",
        "pending": "En attente",
        "cancelled": "Annulée"
    }

    statuts = st.multiselect(
        "Filtrer par statut",
        options=list(libelles.keys()),
        default=list(libelles.keys()),
        format_func=lambda s: libelles[s]
    )

    affichage = reservations[reservations["statut"].isin(statuts)].copy()
    affichage["statut"] = affichage["statut"].map(libelles)
    affichage["itineraire"] = (
        affichage["depart"] + " → " + affichage["arrivee"]
    )

    st.dataframe(
        affichage[[
            "booking_id", "itineraire", "date_depart", "conducteur",
            "prix", "statut", "reserve_le"
        ]],
        hide_index=True,
        use_container_width=True,
        column_config={
            "booking_id": "Réservation",
            "itineraire": "Itinéraire",
            "date_depart": "Date de départ",
            "conducteur": "Conducteur",
            "prix": "Prix (TND)",
            "statut": "Statut",
            "reserve_le": "Réservé le"
        }
    )

# ==========================================
# Mes avis
# ==========================================

st.divider()
st.header("Mes avis")

avis = aggregate("reviews", [
    {"$match": {"passenger_id": passager_id}},
    {"$lookup": {
        "from": "users",
        "localField": "driver_id",
        "foreignField": "user_id",
        "as": "c"
    }},
    {"$unwind": "$c"},
    {"$project": {
        "_id": 0,
        "review_id": 1,
        "booking_id": 1,
        "conducteur": "$c.name",
        "note": "$rating",
        "commentaire": "$comment"
    }},
    {"$sort": {"review_id": 1}}
])

if avis.empty:

    st.info("Ce passager n'a laissé aucun avis.")

else:

    col1, col2 = st.columns(2)

    col1.metric("Avis donnés", len(avis))
    col2.metric("Note moyenne donnée", f"{avis['note'].mean():.2f}/5")

    st.dataframe(
        avis,
        hide_index=True,
        use_container_width=True,
        column_config={
            "review_id": "Avis",
            "booking_id": "Réservation",
            "conducteur": "Conducteur noté",
            "note": "Note",
            "commentaire": "Commentaire"
        }
    )

# ==========================================
# Rechercher un trajet
# ==========================================

st.divider()
st.header("Rechercher un trajet")

villes_depart = sorted(db.trips.distinct("origin"))
villes_arrivee = sorted(db.trips.distinct("destination"))

col1, col2, col3 = st.columns(3)

with col1:
    ville_depart = st.selectbox("Ville de départ", options=villes_depart)

with col2:
    ville_arrivee = st.selectbox(
        "Ville d'arrivée",
        options=[v for v in villes_arrivee if v != ville_depart]
    )

with col3:
    prix_max = st.slider(
        "Prix maximum (TND)",
        min_value=5,
        max_value=40,
        value=40
    )

a_venir = st.checkbox("Afficher uniquement les trajets à venir")

filtre = {
    "origin": ville_depart,
    "destination": ville_arrivee,
    "price_tnd": {"$lte": prix_max}
}

if a_venir:
    filtre["departure"] = {"$gte": datetime.now()}

trajets = aggregate("trips", [
    {"$match": filtre},
    {"$lookup": {
        "from": "bookings",
        "localField": "trip_id",
        "foreignField": "trip_id",
        "as": "b"
    }},
    {"$addFields": {
        "reserved": {"$size": {"$filter": {
            "input": "$b",
            "cond": {"$ne": ["$$this.status", "cancelled"]}
        }}}
    }},
    {"$addFields": {
        "places_disponibles": {"$subtract": ["$seats", "$reserved"]}
    }},
    {"$match": {"places_disponibles": {"$gt": 0}}},
    {"$lookup": {
        "from": "users",
        "localField": "driver_id",
        "foreignField": "user_id",
        "as": "c"
    }},
    {"$unwind": "$c"},
    {"$lookup": {
        "from": "reviews",
        "localField": "driver_id",
        "foreignField": "driver_id",
        "as": "r"
    }},
    {"$project": {
        "_id": 0,
        "trip_id": 1,
        "conducteur": "$c.name",
        "departure": 1,
        "price_tnd": 1,
        "places_disponibles": 1,
        "note": {"$round": [{"$avg": "$r.rating"}, 2]},
        "nb_avis": {"$size": "$r"}
    }},
    {"$sort": {"price_tnd": 1, "departure": 1}},
    {"$limit": 20}
])

st.write(f"Trajet recherché : {ville_depart} → {ville_arrivee}")

if trajets.empty:

    st.warning("Aucun trajet disponible pour cet itinéraire.")

else:

    st.caption(
        f"{len(trajets)} trajet(s) affiché(s) (20 maximum), "
        "triés par prix."
    )

    st.dataframe(
        trajets,
        hide_index=True,
        use_container_width=True,
        column_config={
            "trip_id": "Trajet",
            "conducteur": "Conducteur",
            "departure": "Date de départ",
            "price_tnd": "Prix (TND)",
            "places_disponibles": "Places disponibles",
            "note": "Note moyenne",
            "nb_avis": "Avis"
        }
    )
