import streamlit as st
import plotly.express as px

from services.neo4j_service import (
    get_driver,
    execute_query
)

# ==========================================
# Configuration de la page
# ==========================================

st.set_page_config(
    page_title="Espace conducteur",
    page_icon="🚘",
    layout="wide"
)

st.title("Espace conducteur")

st.write(
    "Identifiez les destinations les plus demandées "
    "pour planifier vos prochains trajets."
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
# Selection de la ville de depart
# ==========================================

st.divider()
st.header("Analyse de la demande")

villes = execute_query("""
    MATCH (c:City)
    RETURN c.name AS ville
    ORDER BY c.name
""")

if villes.empty:
    st.warning("Aucune ville disponible.")
    st.stop()

ville_depart = st.selectbox(
    "Votre ville de départ",
    options=villes["ville"].tolist()
)

# ==========================================
# Analyse des destinations populaires
# ==========================================

destinations = execute_query("""

    MATCH (origine:City {name: $depart})
          <-[:FROM]-(t:Trip)
          -[:TO]->(destination:City)

    MATCH (p:User)-[b:BOOKED]->(t)

    WHERE b.status IN ["completed", "pending"]

    RETURN destination.name AS destination,
           count(DISTINCT t) AS nb_trajets,
           count(DISTINCT p) AS nb_passagers,
           count(b) AS nb_reservations,

           round(
               toFloat(count(b)) /
               count(DISTINCT t),
               2
           ) AS reservations_par_trajet

    ORDER BY nb_reservations DESC,
             destination ASC

""", {
    "depart": ville_depart
})

# ==========================================
# Affichage des resultats
# ==========================================

if destinations.empty:

    st.warning(
        "Aucune réservation enregistrée "
        "depuis cette ville."
    )

else:

    # Destination la plus demandee

    meilleure = destinations.iloc[0]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Destination la plus demandée",
        meilleure["destination"]
    )

    col2.metric(
        "Réservations sur cet itinéraire",
        int(meilleure["nb_reservations"])
    )

    col3.metric(
        "Total des réservations au départ",
        int(destinations["nb_reservations"].sum())
    )

    # Graphique des destinations

    fig = px.bar(
        destinations,
        x="nb_reservations",
        y="destination",
        orientation="h",
        color="nb_reservations",
        color_continuous_scale="Blues",
        text="nb_reservations",

        hover_data=[
            "nb_trajets",
            "nb_passagers",
            "reservations_par_trajet"
        ],

        title=f"Destinations populaires depuis {ville_depart}",

        labels={
            "destination": "Destination",
            "nb_reservations": "Réservations",
            "nb_trajets": "Trajets réservés",
            "nb_passagers": "Passagers distincts",
            "reservations_par_trajet":
                "Réservations par trajet réservé"
        }
    )

    fig.update_yaxes(
        autorange="reversed"
    )

    fig.update_layout(
        coloraxis_showscale=False
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Tableau detaille

    st.subheader("Analyse détaillée des destinations")

    st.dataframe(
        destinations,
        hide_index=True,
        use_container_width=True,

        column_config={
            "destination": "Destination",
            "nb_trajets": "Trajets réservés",
            "nb_passagers": "Passagers distincts",
            "nb_reservations": "Réservations",
            "reservations_par_trajet":
                "Réservations / trajet réservé"
        }
    )

    # Aide a la decision

    st.info(
        f"La destination la plus demandée depuis "
        f"{ville_depart} est "
        f"{meilleure['destination']}, avec "
        f"{int(meilleure['nb_reservations'])} "
        f"réservations non annulées."
    )

    st.caption(
        "Cette analyse repose sur les réservations "
        "enregistrées dans Neo4j. Elle ne constitue "
        "pas une prévision de la demande future."
    )
