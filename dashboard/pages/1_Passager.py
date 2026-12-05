import streamlit as st
import pandas as pd

from services.neo4j_service import (
    get_driver,
    execute_query
)

# ==========================================
# Configuration de la page
# ==========================================

st.set_page_config(
    page_title="Espace passager",
    page_icon="🚗",
    layout="wide"
)

st.title("Espace passager")

st.write(
    "Trouvez un trajet adapté à vos besoins "
    "et découvrez vos conducteurs recommandés."
)

# ==========================================
# Verification de la connexion
# ==========================================

try:
    get_driver().verify_connectivity()

except Exception as e:
    st.error(f"Erreur de connexion : {e}")
    st.stop()

# ==========================================
# Selection du passager
# ==========================================

st.divider()
st.header("Rechercher un trajet")

passagers = execute_query("""
    MATCH (p:User)
    WHERE p.role IN ["passenger", "both"]
    RETURN p.user_id AS user_id,
           p.name AS name
    ORDER BY p.name
""")

if passagers.empty:
    st.warning("Aucun passager disponible.")
    st.stop()

passager_id = st.selectbox(
    "Sélectionnez un passager",
    options=passagers["user_id"].tolist(),
    format_func=lambda uid: (
        uid + " - " +
        passagers.loc[
            passagers["user_id"] == uid, "name"
        ].iloc[0]
    )
)

# ==========================================
# Recuperation des villes
# ==========================================

villes = execute_query("""
    MATCH (c:City)
    RETURN c.name AS ville
    ORDER BY c.name
""")

if len(villes) < 2:
    st.warning("Nombre de villes insuffisant.")
    st.stop()

liste_villes = villes["ville"].tolist()

# ==========================================
# Filtres de recherche
# ==========================================

col_depart, col_arrivee = st.columns(2)

with col_depart:
    ville_depart = st.selectbox(
        "Ville de départ",
        options=liste_villes
    )

with col_arrivee:
    ville_arrivee = st.selectbox(
        "Ville d'arrivée",
        options=[
            v for v in liste_villes
            if v != ville_depart
        ]
    )

st.write(
    f"Trajet recherché : {ville_depart} → {ville_arrivee}"
)

# ==========================================
# Recommandations personnalisees
# ==========================================

recommandations = execute_query("""

    // 1. Identifier le passager selectionne

    MATCH (p:User {user_id: $user_id})

    // 2. Rechercher les trajets disponibles

    MATCH (origine:City {name: $depart})
          <-[:FROM]-(t:Trip)
          -[:TO]->(destination:City {name: $arrivee})

    MATCH (c:User)-[:DRIVES]->(t)

    WHERE t.departure > localdatetime()
    AND p <> c

    // 3. Calculer les places disponibles

    OPTIONAL MATCH (:User)-[b:BOOKED]->(t)
    WHERE b.status IN ["completed", "pending"]

    WITH p, c, t,
         t.seats - count(b) AS places_disponibles

    WHERE places_disponibles > 0

    // 4. Identifier les anciens conducteurs

    OPTIONAL MATCH
        (p)-[b1:BOOKED]->(:Trip)
        <-[:DRIVES]-(commun:User)

    WHERE b1.status = "completed"

    // 5. Identifier les passagers similaires

    OPTIONAL MATCH
        (commun)-[:DRIVES]->(:Trip)
        <-[b2:BOOKED]-(autre:User)
        -[b3:BOOKED]->(:Trip)
        <-[:DRIVES]-(c)

    WHERE p <> autre
    AND b2.status = "completed"
    AND b3.status = "completed"

    WITH c, t, places_disponibles,
         count(DISTINCT autre) AS passagers_en_commun

    // 6. Recuperer les avis du conducteur

    OPTIONAL MATCH (:User)-[r:RATED]->(c)

    RETURN c.user_id AS conducteur_id,
           c.name AS conducteur,
           t.trip_id AS trajet_id,
           toString(t.departure) AS date_depart,
           t.price_tnd AS prix,
           places_disponibles,
           passagers_en_commun,
           round(avg(r.rating), 2) AS note_moyenne,
           count(r) AS nombre_avis

    ORDER BY passagers_en_commun DESC,
             note_moyenne IS NULL ASC,
             note_moyenne DESC,
             date_depart ASC,
             trajet_id ASC

    LIMIT 10

""", {
    "user_id": passager_id,
    "depart": ville_depart,
    "arrivee": ville_arrivee
})

# ==========================================
# Affichage des recommandations
# ==========================================

st.divider()
st.header("Trajets disponibles et recommandés")

st.caption(
    "Les recommandations sont basées sur votre "
    "historique et les expériences de passagers similaires."
)

if recommandations.empty:

    st.warning(
        "Aucun trajet disponible pour cet itinéraire."
    )

else:

    nb_recommandations = int(
        (recommandations["passagers_en_commun"] > 0).sum()
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Trajets affichés",
        len(recommandations)
    )

    col2.metric(
        "Recommandations personnalisées",
        nb_recommandations
    )

    for _, trajet in recommandations.iterrows():

        with st.container(border=True):

            # Type de recommandation

            if trajet["passagers_en_commun"] > 0:
                st.success(
                    "Recommandation personnalisée"
                )
            else:
                st.caption("Autre trajet disponible")

            # Informations du conducteur

            col1, col2 = st.columns([3, 1])

            with col1:

                st.subheader(trajet["conducteur"])

                st.caption(
                    f"Conducteur : "
                    f"{trajet['conducteur_id']}"
                )

                st.caption(
                    f"Trajet : {trajet['trajet_id']}"
                )

            with col2:

                if pd.notna(trajet["note_moyenne"]):

                    st.metric(
                        "Note moyenne",
                        f"{trajet['note_moyenne']:.2f}/5"
                    )

                else:

                    st.write("Non noté")

                st.caption(
                    f"{trajet['nombre_avis']} avis"
                )

            st.divider()

            # Informations du trajet

            st.markdown(
                f"**Itinéraire :** "
                f"{ville_depart} → {ville_arrivee}"
            )

            date_depart = pd.to_datetime(
                trajet["date_depart"]
            )

            st.write(
                "**Date de départ :**",
                date_depart.strftime("%d/%m/%Y à %H:%M")
            )

            st.write(
                "**Passagers similaires :**",
                int(trajet["passagers_en_commun"])
            )

            # Prix et disponibilite

            col3, col4 = st.columns(2)

            col3.metric(
                "Places disponibles",
                int(trajet["places_disponibles"])
            )

            col4.metric(
                "Prix par place",
                f"{trajet['prix']} TND"
            )
