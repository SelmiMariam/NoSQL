
import streamlit as st
import pandas as pd

from services.cassandra_service import (
    get_session,
    execute_query
)

# ==========================================
# Configuration
# ==========================================

st.set_page_config(
    page_title="Espace Passager - Cassandra",
    page_icon="🚗",
    layout="wide"
)

st.title("Espace Passager - Cassandra")

st.write(
    "Consultez vos réservations et suivez "
    "leur état à partir des données Cassandra."
)

# ==========================================
# Connexion Cassandra
# ==========================================

try:
    get_session()
    st.success("Connexion à Cassandra réussie")

except Exception as e:
    st.error(f"Erreur de connexion : {e}")
    st.stop()


# ==========================================
# Recherche des réservations
# ==========================================

st.divider()
st.header("Consulter mes réservations")

col1, col2 = st.columns(2)

with col1:
    passenger_id = st.text_input(
        "Identifiant du passager",
        placeholder="Exemple : U0001"
    )

with col2:
    trip_id = st.text_input(
        "Identifiant du trajet",
        placeholder="Exemple : T1025"
    )


if st.button("Rechercher mes réservations"):

    if not passenger_id.strip() or not trip_id.strip():

        st.warning(
            "Veuillez saisir votre identifiant "
            "et celui du trajet."
        )

    else:

        try:
            bookings = execute_query("""
                SELECT booking_id,
                       passenger_id,
                       status,
                       booked_at
                FROM bookings_by_trip
                WHERE trip_id = %s
            """, (trip_id.strip(),))

            # Garder uniquement les réservations
            # du passager sélectionné

            if not bookings.empty:

                mes_reservations = bookings[
                    bookings["passenger_id"] == passenger_id.strip()
                ].copy()

            else:
                mes_reservations = pd.DataFrame()

            if mes_reservations.empty:

                st.warning(
                    "Aucune réservation trouvée "
                    "pour ce passager et ce trajet."
                )

            else:

                st.success(
                    f"{len(mes_reservations)} réservation(s) trouvée(s)."
                )

                # Statistiques

                col1, col2 = st.columns(2)

                col1.metric(
                    "Nombre de réservations",
                    len(mes_reservations)
                )

                statut = mes_reservations.iloc[0]["status"]

                col2.metric(
                    "Statut",
                    str(statut)
                )

                st.subheader("Détails de mes réservations")

                st.dataframe(
                    mes_reservations,
                    hide_index=True,
                    use_container_width=True
                )

                # Historique

                st.subheader("Historique des réservations")

                historique = mes_reservations.sort_values(
                    by="booked_at",
                    ascending=False
                )

                for _, reservation in historique.iterrows():

                    with st.container(border=True):

                        st.write(
                            f"**Réservation :** "
                            f"{reservation['booking_id']}"
                        )

                        st.write(
                            f"**Statut :** "
                            f"{reservation['status']}"
                        )

                        st.write(
                            f"**Date :** "
                            f"{reservation['booked_at']}"
                        )

        except Exception as e:

            st.error(
                f"Erreur lors de la recherche : {e}"
            )


# ==========================================
# Informations
# ==========================================

st.divider()

st.caption(
    "Cassandra - Gestion des réservations "
    "du projet Covoiturage Tunisie"
)
