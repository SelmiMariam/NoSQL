import pandas as pd
import plotly.express as px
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
    page_title="Administration - MongoDB",
    page_icon="🍃",
    layout="wide"
)

st.title("Administration - MongoDB")

st.write(
    "Indicateurs calculés à partir des utilisateurs, "
    "des trajets, des réservations et des avis "
    "stockés dans MongoDB."
)

# ==========================================
# Verification de la connexion
# ==========================================

try:
    get_client().admin.command("ping")
    st.success("Connexion à MongoDB réussie")

except Exception as e:
    st.error(f"Erreur de connexion : {e}")
    st.stop()

db = get_db()

# ==========================================
# Vue d'ensemble
# ==========================================

st.divider()
st.header("Vue d'ensemble")

nb_users = db.users.count_documents({})
nb_trips = db.trips.count_documents({})
nb_bookings = db.bookings.count_documents({})
nb_reviews = db.reviews.count_documents({})

nb_annulees = db.bookings.count_documents({"status": "cancelled"})
nb_reservees = db.bookings.count_documents(
    {"status": {"$ne": "cancelled"}}
)

places = aggregate("trips", [
    {"$group": {"_id": None, "total": {"$sum": "$seats"}}}
])
places_offertes = int(places.iloc[0]["total"]) if not places.empty else 0

taux_annulation = (
    100 * nb_annulees / nb_bookings if nb_bookings else 0
)
taux_remplissage = (
    100 * nb_reservees / places_offertes if places_offertes else 0
)

col1, col2, col3, col4 = st.columns(4)

col1.metric("Utilisateurs", nb_users)
col2.metric("Trajets", nb_trips)
col3.metric("Réservations", nb_bookings)
col4.metric("Avis", nb_reviews)

col5, col6 = st.columns(2)

col5.metric(
    "Taux de remplissage",
    f"{taux_remplissage:.2f} %",
    help="Places réservées (non annulées) / places offertes"
)

col6.metric(
    "Taux d'annulation",
    f"{taux_annulation:.2f} %",
    help="Réservations annulées / réservations totales"
)

# ==========================================
# KPI 1 - Trajets et reservations par ville et par mois
# ==========================================

st.divider()
st.header("Trajets et réservations par ville et par mois")

st.caption(
    "La ville est la ville de départ du trajet. "
    "Les trajets sont comptés selon leur mois de départ, "
    "les réservations selon leur mois de réservation."
)

trajets_mois = aggregate("trips", [
    {"$group": {
        "_id": {
            "ville": "$origin",
            "mois": {"$dateToString": {
                "format": "%Y-%m", "date": "$departure"
            }}
        },
        "nb_trajets": {"$sum": 1}
    }},
    {"$project": {
        "_id": 0,
        "ville": "$_id.ville",
        "mois": "$_id.mois",
        "nb_trajets": 1
    }}
])

reservations_mois = aggregate("bookings", [
    {"$lookup": {
        "from": "trips",
        "localField": "trip_id",
        "foreignField": "trip_id",
        "as": "trip"
    }},
    {"$unwind": "$trip"},
    {"$group": {
        "_id": {
            "ville": "$trip.origin",
            "mois": {"$dateToString": {
                "format": "%Y-%m", "date": "$booked_at"
            }}
        },
        "nb_reservations": {"$sum": 1}
    }},
    {"$project": {
        "_id": 0,
        "ville": "$_id.ville",
        "mois": "$_id.mois",
        "nb_reservations": 1
    }}
])

if trajets_mois.empty or reservations_mois.empty:

    st.warning("Aucune donnée disponible.")

else:

    activite = (
        trajets_mois
        .merge(reservations_mois, on=["ville", "mois"], how="outer")
        .fillna(0)
        .sort_values(["mois", "ville"])
    )

    villes = ["Toutes les villes"] + sorted(
        activite["ville"].unique().tolist()
    )

    ville_choisie = st.selectbox("Ville de départ", options=villes)

    if ville_choisie != "Toutes les villes":
        activite_filtre = activite[activite["ville"] == ville_choisie]
    else:
        activite_filtre = activite

    par_mois = (
        activite_filtre
        .groupby("mois")[["nb_trajets", "nb_reservations"]]
        .sum()
        .reset_index()
        .melt(
            id_vars="mois",
            var_name="indicateur",
            value_name="nombre"
        )
    )

    par_mois["indicateur"] = par_mois["indicateur"].map({
        "nb_trajets": "Trajets",
        "nb_reservations": "Réservations"
    })

    fig_activite = px.bar(
        par_mois,
        x="mois",
        y="nombre",
        color="indicateur",
        barmode="group",
        text="nombre",
        title=f"Activité par mois - {ville_choisie}",
        labels={
            "mois": "Mois",
            "nombre": "Nombre",
            "indicateur": "Indicateur"
        }
    )

    st.plotly_chart(fig_activite, use_container_width=True)

    with st.expander("Afficher les données détaillées"):

        st.dataframe(
            activite_filtre.astype({
                "nb_trajets": int,
                "nb_reservations": int
            }),
            hide_index=True,
            use_container_width=True,
            column_config={
                "ville": "Ville de départ",
                "mois": "Mois",
                "nb_trajets": "Trajets",
                "nb_reservations": "Réservations"
            }
        )

# ==========================================
# KPI 2 - Top 10 des conducteurs
# ==========================================

st.divider()
st.header("Top 10 des conducteurs")

min_avis = st.slider(
    "Nombre minimum d'avis",
    min_value=1,
    max_value=15,
    value=5
)

top_conducteurs = aggregate("reviews", [
    {"$group": {
        "_id": "$driver_id",
        "moyenne": {"$avg": "$rating"},
        "nb_avis": {"$sum": 1}
    }},
    {"$match": {"nb_avis": {"$gte": min_avis}}},
    {"$sort": {"moyenne": -1, "nb_avis": -1, "_id": 1}},
    {"$limit": 10},
    {"$lookup": {
        "from": "users",
        "localField": "_id",
        "foreignField": "user_id",
        "as": "u"
    }},
    {"$unwind": "$u"},
    {"$project": {
        "_id": 0,
        "driver_id": "$_id",
        "nom": "$u.name",
        "ville": "$u.city",
        "moyenne": {"$round": ["$moyenne", 2]},
        "nb_avis": 1
    }}
])

if top_conducteurs.empty:

    st.warning("Aucun conducteur ne correspond à ce critère.")

else:

    meilleur = top_conducteurs.iloc[0]

    col1, col2, col3 = st.columns(3)

    col1.metric("Meilleur conducteur", meilleur["nom"])
    col2.metric("Note moyenne", f"{meilleur['moyenne']:.2f}/5")
    col3.metric("Nombre d'avis", int(meilleur["nb_avis"]))

    top_conducteurs["conducteur"] = (
        top_conducteurs["nom"]
        + " ("
        + top_conducteurs["driver_id"]
        + ")"
    )

    fig_top = px.bar(
        top_conducteurs,
        x="moyenne",
        y="conducteur",
        orientation="h",
        text="moyenne",
        hover_data=["nb_avis", "ville"],
        title="Conducteurs les mieux notés",
        labels={
            "moyenne": "Note moyenne",
            "conducteur": "Conducteur",
            "nb_avis": "Nombre d'avis",
            "ville": "Ville"
        }
    )

    fig_top.update_yaxes(autorange="reversed")
    fig_top.update_xaxes(range=[0, 5])

    st.plotly_chart(fig_top, use_container_width=True)

    st.dataframe(
        top_conducteurs[
            ["driver_id", "nom", "ville", "moyenne", "nb_avis"]
        ],
        hide_index=True,
        use_container_width=True,
        column_config={
            "driver_id": "Identifiant",
            "nom": "Nom",
            "ville": "Ville",
            "moyenne": "Note moyenne",
            "nb_avis": "Avis"
        }
    )

# ==========================================
# KPI 3 - Taux de remplissage par ville
# ==========================================

st.divider()
st.header("Taux de remplissage des trajets")

st.caption(
    "Taux = places réservées (réservations non annulées) "
    "divisées par les places offertes, par ville de départ."
)

remplissage = aggregate("trips", [
    {"$lookup": {
        "from": "bookings",
        "localField": "trip_id",
        "foreignField": "trip_id",
        "as": "b"
    }},
    {"$project": {
        "origin": 1,
        "seats": 1,
        "reserved": {"$size": {"$filter": {
            "input": "$b",
            "cond": {"$ne": ["$$this.status", "cancelled"]}
        }}}
    }},
    {"$group": {
        "_id": "$origin",
        "places_offertes": {"$sum": "$seats"},
        "places_reservees": {"$sum": "$reserved"}
    }},
    {"$project": {
        "_id": 0,
        "ville": "$_id",
        "places_offertes": 1,
        "places_reservees": 1,
        "taux": {"$round": [{"$multiply": [
            {"$divide": ["$places_reservees", "$places_offertes"]},
            100
        ]}, 2]}
    }},
    {"$sort": {"taux": -1}}
])

if remplissage.empty:

    st.warning("Aucune donnée disponible.")

else:

    fig_remplissage = px.bar(
        remplissage,
        x="ville",
        y="taux",
        text="taux",
        hover_data=["places_offertes", "places_reservees"],
        title="Taux de remplissage par ville de départ (%)",
        labels={
            "ville": "Ville de départ",
            "taux": "Taux de remplissage (%)",
            "places_offertes": "Places offertes",
            "places_reservees": "Places réservées"
        }
    )

    fig_remplissage.update_yaxes(range=[0, 100])

    st.plotly_chart(fig_remplissage, use_container_width=True)

# ==========================================
# KPI 4 - Taux d'annulation par mois
# ==========================================

st.divider()
st.header("Taux d'annulation")

annulation = aggregate("bookings", [
    {"$group": {
        "_id": {"$dateToString": {
            "format": "%Y-%m", "date": "$booked_at"
        }},
        "total": {"$sum": 1},
        "annulees": {"$sum": {
            "$cond": [{"$eq": ["$status", "cancelled"]}, 1, 0]
        }}
    }},
    {"$project": {
        "_id": 0,
        "mois": "$_id",
        "total": 1,
        "annulees": 1,
        "taux": {"$round": [{"$multiply": [
            {"$divide": ["$annulees", "$total"]}, 100
        ]}, 2]}
    }},
    {"$sort": {"mois": 1}}
])

if annulation.empty:

    st.warning("Aucune donnée disponible.")

else:

    fig_annulation = px.line(
        annulation,
        x="mois",
        y="taux",
        markers=True,
        text="taux",
        hover_data=["total", "annulees"],
        title="Taux d'annulation par mois de réservation (%)",
        labels={
            "mois": "Mois",
            "taux": "Taux d'annulation (%)",
            "total": "Réservations",
            "annulees": "Annulées"
        }
    )

    fig_annulation.update_traces(textposition="top center")

    st.plotly_chart(fig_annulation, use_container_width=True)
