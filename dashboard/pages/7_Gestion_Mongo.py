import plotly.express as px
import streamlit as st

from services.mongo_service import (
    get_client,
    get_db,
    aggregate,
    find
)

# ==========================================
# Configuration de la page
# ==========================================

st.set_page_config(
    page_title="Gestion - MongoDB",
    page_icon="🗂️",
    layout="wide"
)

st.title("Gestion des données - MongoDB")

st.write(
    "Gérez les utilisateurs, le catalogue de trajets, "
    "les avis et les réservations."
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

VILLES = sorted(db.users.distinct("city"))
ROLES = ["passenger", "driver", "both"]


def prochain_id(valeurs, prefixe, largeur):
    numeros = [int(v[1:]) for v in valeurs if v[1:].isdigit()]
    return f"{prefixe}{max(numeros, default=0) + 1:0{largeur}d}"


onglet_users, onglet_trajets, onglet_avis, onglet_res = st.tabs([
    "Utilisateurs", "Catalogue de trajets", "Avis", "Réservations"
])

# ==========================================
# Utilisateurs
# ==========================================

with onglet_users:

    st.subheader("Consulter et modifier un utilisateur")

    uid = st.text_input(
        "Identifiant utilisateur",
        value="U0001"
    ).strip().upper()

    utilisateur = db.users.find_one({"user_id": uid}, {"_id": 0})

    if utilisateur is None:

        st.warning("Utilisateur introuvable.")

    else:

        st.json(utilisateur, expanded=False)

        with st.form("modification_utilisateur"):

            ville_actuelle = utilisateur["city"]
            role_actuel = utilisateur["role"]

            nouvelle_ville = st.selectbox(
                "Ville",
                options=VILLES,
                index=VILLES.index(ville_actuelle)
                if ville_actuelle in VILLES else 0
            )

            nouveau_role = st.selectbox(
                "Rôle",
                options=ROLES,
                index=ROLES.index(role_actuel)
                if role_actuel in ROLES else 0
            )

            if st.form_submit_button("Enregistrer les modifications"):

                db.users.update_one(
                    {"user_id": uid},
                    {"$set": {
                        "city": nouvelle_ville,
                        "role": nouveau_role
                    }}
                )

                st.success(f"Utilisateur {uid} mis à jour.")

    st.divider()
    st.subheader("Créer un utilisateur")

    with st.form("creation_utilisateur"):

        nom = st.text_input("Nom")
        email = st.text_input("Email")

        col1, col2 = st.columns(2)

        with col1:
            ville = st.selectbox("Ville", options=VILLES, key="ville_new")

        with col2:
            role = st.selectbox("Rôle", options=ROLES, key="role_new")

        if st.form_submit_button("Créer l'utilisateur"):

            if not nom.strip() or not email.strip():

                st.error("Le nom et l'email sont obligatoires.")

            elif db.users.find_one({"email": email.strip()}):

                st.error("Cet email existe déjà.")

            else:

                nouvel_id = prochain_id(
                    db.users.distinct("user_id"), "U", 4
                )

                from datetime import datetime

                db.users.insert_one({
                    "user_id": nouvel_id,
                    "name": nom.strip(),
                    "email": email.strip(),
                    "city": ville,
                    "role": role,
                    "created_at": datetime.now()
                })

                st.success(f"Utilisateur {nouvel_id} créé.")

# ==========================================
# Catalogue de trajets
# ==========================================

with onglet_trajets:

    st.subheader("Consulter le catalogue")

    nombre = st.slider(
        "Nombre de trajets à afficher",
        min_value=5,
        max_value=50,
        value=10
    )

    catalogue = find(
        "trips",
        sort=[("trip_id", 1)],
        limit=nombre
    )

    st.dataframe(
        catalogue,
        hide_index=True,
        use_container_width=True
    )

    st.divider()
    st.subheader("Rechercher un trajet")

    villes_depart = sorted(db.trips.distinct("origin"))
    villes_arrivee = sorted(db.trips.distinct("destination"))

    col1, col2, col3 = st.columns(3)

    with col1:
        origine = st.selectbox("Départ", options=villes_depart)

    with col2:
        destination = st.selectbox(
            "Arrivée",
            options=[v for v in villes_arrivee if v != origine]
        )

    with col3:
        prix_max = st.slider(
            "Prix maximum (TND)",
            min_value=5,
            max_value=40,
            value=20
        )

    resultats = find(
        "trips",
        {
            "origin": origine,
            "destination": destination,
            "price_tnd": {"$lt": prix_max}
        },
        sort=[("price_tnd", 1)],
        limit=20
    )

    if resultats.empty:
        st.warning("Aucun trajet ne correspond à la recherche.")
    else:
        st.dataframe(
            resultats,
            hide_index=True,
            use_container_width=True
        )

    st.divider()
    st.subheader("Informations sur un trajet")

    trajet_id = st.text_input(
        "Identifiant trajet",
        value="T1025"
    ).strip().upper()

    trajet = db.trips.find_one({"trip_id": trajet_id}, {"_id": 0})

    if trajet is None:
        st.warning("Trajet introuvable.")
    else:
        st.json(trajet, expanded=True)

# ==========================================
# Avis
# ==========================================

with onglet_avis:

    st.subheader("Enregistrer un avis")

    deja_notees = set(db.reviews.distinct("booking_id"))

    candidates = [
        b for b in db.bookings.find(
            {"status": "completed"},
            {"_id": 0, "booking_id": 1, "passenger_id": 1, "trip_id": 1}
        ).sort("booking_id", 1)
        if b["booking_id"] not in deja_notees
    ][:200]

    if not candidates:

        st.info("Toutes les réservations terminées ont déjà un avis.")

    else:

        with st.form("creation_avis"):

            reservation = st.selectbox(
                "Réservation terminée (sans avis)",
                options=candidates,
                format_func=lambda b: (
                    f"{b['booking_id']} - passager {b['passenger_id']}"
                    f" - trajet {b['trip_id']}"
                )
            )

            note = st.slider("Note", min_value=1, max_value=5, value=5)
            commentaire = st.text_input("Commentaire")

            if st.form_submit_button("Enregistrer l'avis"):

                trajet_avis = db.trips.find_one(
                    {"trip_id": reservation["trip_id"]}
                )

                nouvel_avis = prochain_id(
                    db.reviews.distinct("review_id"), "R", 4
                )

                db.reviews.insert_one({
                    "review_id": nouvel_avis,
                    "booking_id": reservation["booking_id"],
                    "passenger_id": reservation["passenger_id"],
                    "driver_id": trajet_avis["driver_id"],
                    "rating": note,
                    "comment": commentaire.strip()
                })

                st.success(f"Avis {nouvel_avis} enregistré.")

    st.divider()
    st.subheader("Consulter des avis")

    type_recherche = st.radio(
        "Rechercher les avis",
        options=["reçus par un conducteur", "donnés par un passager"],
        horizontal=True
    )

    champ = (
        "driver_id" if type_recherche.startswith("reçus")
        else "passenger_id"
    )

    identifiant = st.text_input(
        "Identifiant utilisateur",
        value="U0207",
        key="id_avis"
    ).strip().upper()

    avis = find(
        "reviews",
        {champ: identifiant},
        sort=[("review_id", 1)]
    )

    if avis.empty:

        st.warning("Aucun avis trouvé.")

    else:

        col1, col2 = st.columns(2)

        col1.metric("Nombre d'avis", len(avis))
        col2.metric("Note moyenne", f"{avis['rating'].mean():.2f}/5")

        st.dataframe(
            avis,
            hide_index=True,
            use_container_width=True
        )

# ==========================================
# Reservations
# ==========================================

with onglet_res:

    st.subheader("Réservations par statut")

    par_statut = aggregate("bookings", [
        {"$group": {"_id": "$status", "nombre": {"$sum": 1}}},
        {"$project": {"_id": 0, "statut": "$_id", "nombre": 1}},
        {"$sort": {"nombre": -1}}
    ])

    if not par_statut.empty:

        fig_statut = px.bar(
            par_statut,
            x="statut",
            y="nombre",
            color="statut",
            text="nombre",
            title="Nombre de réservations par statut",
            labels={"statut": "Statut", "nombre": "Réservations"}
        )

        fig_statut.update_layout(showlegend=False)

        st.plotly_chart(fig_statut, use_container_width=True)

    st.divider()
    st.subheader("Réservations d'un trajet")

    trajet_res = st.text_input(
        "Identifiant trajet",
        value="T1025",
        key="trajet_res"
    ).strip().upper()

    reservations = find(
        "bookings",
        {"trip_id": trajet_res},
        sort=[("booking_id", 1)]
    )

    if reservations.empty:
        st.warning("Aucune réservation pour ce trajet.")
    else:
        st.dataframe(
            reservations,
            hide_index=True,
            use_container_width=True
        )
