
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

from services.cassandra_service import get_session, execute_query


# ==========================================
# Configuration
# ==========================================

st.set_page_config(
    page_title="Administration - Cassandra",
    page_icon="📊",
    layout="wide"
)

st.title("Administration - Cassandra")

st.write(
    "Analyse des événements, des réservations "
    "et des avis de la plateforme de covoiturage."
)


# ==========================================
# Connexion Cassandra
# ==========================================

try:
    get_session()
    st.success("Connexion à Cassandra réussie")

except Exception as e:
    st.error(f"Erreur de connexion à Cassandra : {e}")
    st.stop()


# ==========================================
# Statistiques générales
# ==========================================

st.divider()
st.header("Vue d'ensemble")

@st.cache_data(ttl=300)
def charger_statistiques():

    nb_events = execute_query("""
        SELECT COUNT(*) AS total
        FROM events_by_hour
    """).iloc[0]["total"]

    nb_bookings = execute_query("""
        SELECT COUNT(*) AS total
        FROM bookings_by_trip
    """).iloc[0]["total"]

    nb_reviews = execute_query("""
        SELECT COUNT(*) AS total
        FROM reviews_by_driver
    """).iloc[0]["total"]

    return nb_events, nb_bookings, nb_reviews


try:
    nb_events, nb_bookings, nb_reviews = charger_statistiques()

    col1, col2, col3 = st.columns(3)

    col1.metric("Événements", f"{nb_events:,}")
    col2.metric("Réservations", f"{nb_bookings:,}")
    col3.metric("Avis", f"{nb_reviews:,}")

except Exception as e:
    st.error(f"Erreur lors du chargement des statistiques : {e}")


# ==========================================
# Analyse des événements
# ==========================================

st.divider()
st.header("Analyse des événements")

st.caption(
    "Consultez les événements enregistrés "
    "selon la date et l'heure."
)

col1, col2 = st.columns(2)

with col1:
    date_selectionnee = st.date_input(
        "Date des événements",
        value=date(2026, 9, 7)
    )

with col2:
    heure_selectionnee = st.slider(
        "Heure",
        min_value=0,
        max_value=23,
        value=22
    )

if st.button("Analyser les événements"):

    try:
        evenements = execute_query("""
            SELECT event_id, user_id, event_type,
                   event_time, trip_id
            FROM events_by_hour
            WHERE event_date = %s
            AND event_hour = %s
        """, (date_selectionnee, heure_selectionnee))

        if evenements.empty:
            st.warning("Aucun événement pour cette date et cette heure.")

        else:
            st.success(
                f"{len(evenements)} événements trouvés."
            )

            # Filtrage par type

            types = sorted(
                evenements["event_type"].dropna().unique().tolist()
            )

            type_selectionne = st.selectbox(
                "Filtrer par type d'événement",
                ["Tous"] + types
            )

            if type_selectionne != "Tous":

                evenements = execute_query("""
                    SELECT event_id, user_id, event_type,
                           event_time, trip_id
                    FROM events_by_type_hour
                    WHERE event_date = %s
                    AND event_hour = %s
                    AND event_type = %s
                """, (
                    date_selectionnee,
                    heure_selectionnee,
                    type_selectionne
                ))

            if not evenements.empty:

                # Distribution des événements

                distribution = (
                    evenements["event_type"]
                    .value_counts()
                    .reset_index()
                )

                distribution.columns = ["Type", "Nombre"]

                fig = px.bar(
                    distribution,
                    x="Type",
                    y="Nombre",
                    color="Type",
                    text="Nombre",
                    title="Distribution des événements"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.subheader("Détails des événements")

                st.dataframe(
                    evenements,
                    hide_index=True,
                    use_container_width=True
                )

    except Exception as e:
        st.error(f"Erreur : {e}")


# ==========================================
# Analyse des réservations
# ==========================================

st.divider()
st.header("Analyse des réservations")

st.caption(
    "Consultez les réservations associées à un trajet."
)

trip_id = st.text_input(
    "Identifiant du trajet",
    placeholder="Exemple : T1025"
)

if st.button("Rechercher les réservations"):

    if not trip_id.strip():
        st.warning("Veuillez saisir un identifiant de trajet.")

    else:
        try:
            bookings = execute_query("""
                SELECT booking_id, passenger_id, status, booked_at
                FROM bookings_by_trip
                WHERE trip_id = %s
            """, (trip_id.strip(),))

            if bookings.empty:
                st.warning("Aucune réservation trouvée.")

            else:
                st.success(
                    f"{len(bookings)} réservations trouvées."
                )

                distribution = (
                    bookings["status"]
                    .value_counts()
                    .reset_index()
                )

                distribution.columns = ["Statut", "Nombre"]

                fig = px.pie(
                    distribution,
                    names="Statut",
                    values="Nombre",
                    title="Répartition des réservations"
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.dataframe(
                    bookings,
                    hide_index=True,
                    use_container_width=True
                )

        except Exception as e:
            st.error(f"Erreur : {e}")


# ==========================================
# Analyse des avis
# ==========================================

st.divider()
st.header("Analyse des avis des conducteurs")

driver_id = st.text_input(
    "Identifiant du conducteur",
    placeholder="Exemple : U0063"
)

if st.button("Rechercher les avis"):

    if not driver_id.strip():
        st.warning("Veuillez saisir un identifiant de conducteur.")

    else:
        try:
            reviews = execute_query("""
                SELECT review_id, passenger_id,
                       rating, comment, booking_id
                FROM reviews_by_driver
                WHERE driver_id = %s
            """, (driver_id.strip(),))

            if reviews.empty:
                st.warning("Aucun avis trouvé.")

            else:
                moyenne = reviews["rating"].mean()

                col1, col2 = st.columns(2)

                col1.metric(
                    "Nombre d'avis",
                    len(reviews)
                )

                col2.metric(
                    "Note moyenne",
                    f"{moyenne:.2f} / 5"
                )

                fig = px.histogram(
                    reviews,
                    x="rating",
                    nbins=5,
                    title="Distribution des notes",
                    labels={
                        "rating": "Note sur 5",
                        "count": "Nombre d'avis"
                    }
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.subheader("Détails des avis")

                st.dataframe(
                    reviews,
                    hide_index=True,
                    use_container_width=True
                )

        except Exception as e:
            st.error(f"Erreur : {e}")


# ==========================================
# Pied de page
# ==========================================

st.divider()

st.caption(
    "Cassandra — Analyse des données du projet Covoiturage Tunisie"
)
