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
    page_title="Espace conducteur - MongoDB",
    page_icon="🚘",
    layout="wide"
)

st.title("Espace conducteur - MongoDB")

st.write(
    "Consultez vos trajets, leur taux de remplissage "
    "et les avis reçus."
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
# Selection du conducteur
# ==========================================

st.divider()
st.header("Mon profil")

conducteurs = list(db.users.find(
    {"role": {"$in": ["driver", "both"]}},
    {"_id": 0, "user_id": 1, "name": 1}
).sort("name", 1))

if not conducteurs:
    st.warning("Aucun conducteur disponible.")
    st.stop()

noms = {c["user_id"]: c["name"] for c in conducteurs}

conducteur_id = st.selectbox(
    "Sélectionnez un conducteur",
    options=list(noms.keys()),
    format_func=lambda uid: f"{uid} - {noms[uid]}"
)

profil = db.users.find_one({"user_id": conducteur_id}, {"_id": 0})

col1, col2, col3 = st.columns(3)

col1.metric("Nom", profil["name"])
col2.metric("Ville", profil["city"])
col3.metric("Rôle", profil["role"])

# ==========================================
# Mes trajets
# ==========================================

st.divider()
st.header("Mes trajets")

trajets = aggregate("trips", [
    {"$match": {"driver_id": conducteur_id}},
    {"$lookup": {
        "from": "bookings",
        "localField": "trip_id",
        "foreignField": "trip_id",
        "as": "b"
    }},
    {"$project": {
        "_id": 0,
        "trip_id": 1,
        "origin": 1,
        "destination": 1,
        "departure": 1,
        "seats": 1,
        "price_tnd": 1,
        "reservees": {"$size": {"$filter": {
            "input": "$b",
            "cond": {"$ne": ["$$this.status", "cancelled"]}
        }}},
        "annulees": {"$size": {"$filter": {
            "input": "$b",
            "cond": {"$eq": ["$$this.status", "cancelled"]}
        }}}
    }},
    {"$sort": {"departure": -1}}
])

if trajets.empty:

    st.info("Ce conducteur n'a proposé aucun trajet.")

else:

    trajets["taux"] = (
        100 * trajets["reservees"] / trajets["seats"]
    ).round(1)

    trajets["itineraire"] = (
        trajets["origin"] + " → " + trajets["destination"]
    )

    places_offertes = int(trajets["seats"].sum())
    places_reservees = int(trajets["reservees"].sum())

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Trajets proposés", len(trajets))
    col2.metric("Places offertes", places_offertes)
    col3.metric("Places réservées", places_reservees)
    col4.metric(
        "Taux de remplissage",
        f"{100 * places_reservees / places_offertes:.1f} %"
    )

    st.dataframe(
        trajets[[
            "trip_id", "itineraire", "departure", "seats",
            "reservees", "annulees", "taux", "price_tnd"
        ]],
        hide_index=True,
        use_container_width=True,
        column_config={
            "trip_id": "Trajet",
            "itineraire": "Itinéraire",
            "departure": "Date de départ",
            "seats": "Places",
            "reservees": "Réservées",
            "annulees": "Annulées",
            "taux": "Remplissage (%)",
            "price_tnd": "Prix (TND)"
        }
    )

# ==========================================
# Avis recus
# ==========================================

st.divider()
st.header("Avis reçus")

avis = aggregate("reviews", [
    {"$match": {"driver_id": conducteur_id}},
    {"$lookup": {
        "from": "users",
        "localField": "passenger_id",
        "foreignField": "user_id",
        "as": "p"
    }},
    {"$unwind": "$p"},
    {"$project": {
        "_id": 0,
        "review_id": 1,
        "passager": "$p.name",
        "note": "$rating",
        "commentaire": "$comment"
    }},
    {"$sort": {"review_id": 1}}
])

if avis.empty:

    st.info("Ce conducteur n'a reçu aucun avis.")

else:

    col1, col2 = st.columns(2)

    col1.metric("Note moyenne", f"{avis['note'].mean():.2f}/5")
    col2.metric("Nombre d'avis", len(avis))

    repartition = (
        avis["note"]
        .value_counts()
        .reindex([1, 2, 3, 4, 5], fill_value=0)
        .rename_axis("note")
        .reset_index(name="nombre")
    )

    fig_notes = px.bar(
        repartition,
        x="note",
        y="nombre",
        text="nombre",
        title="Répartition des notes reçues",
        labels={"note": "Note", "nombre": "Nombre d'avis"}
    )

    fig_notes.update_xaxes(dtick=1)

    st.plotly_chart(fig_notes, use_container_width=True)

    st.dataframe(
        avis,
        hide_index=True,
        use_container_width=True,
        column_config={
            "review_id": "Avis",
            "passager": "Passager",
            "note": "Note",
            "commentaire": "Commentaire"
        }
    )
