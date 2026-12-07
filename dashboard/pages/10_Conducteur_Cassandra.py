
import streamlit as st
import pandas as pd

from services.cassandra_service import get_session, execute_query

# ==========================================
# Configuration
# ==========================================

st.set_page_config(
    page_title="Espace Conducteur - Cassandra",
    page_icon="🚗",
    layout="wide"
)

st.title("Espace Conducteur - Cassandra")

st.write(
    "Consultez vos avis et vos évaluations "
    "à partir des données Cassandra."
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
# Recherche des avis
# ==========================================

st.divider()
st.header("Consulter mes évaluations")

driver_id = st.text_input(
    "Identifiant du conducteur",
    placeholder="Exemple : U0001"
)

if st.button("Rechercher mes avis"):

    if not driver_id.strip():

        st.warning("Veuillez saisir votre identifiant.")

    else:

        try:
            avis = execute_query("""
                SELECT review_id, booking_id, passenger_id,
                       rating, comment
                FROM reviews_by_driver
                WHERE driver_id = %s
            """, (driver_id.strip(),))

            if avis.empty:

                st.warning("Aucun avis trouvé pour ce conducteur.")

            else:

                st.success(f"{len(avis)} avis trouvé(s).")

                # Statistiques

                moyenne = avis["rating"].mean()

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Nombre d'avis",
                    len(avis)
                )

                col2.metric(
                    "Note moyenne",
                    f"{moyenne:.2f}/5"
                )

                col3.metric(
                    "Note maximale",
                    f"{avis['rating'].max()}/5"
                )

                # Distribution des notes

                st.divider()
                st.subheader("Distribution des notes")

                distribution = (
                    avis["rating"]
                    .value_counts()
                    .sort_index()
                )

                st.bar_chart(distribution)

                # Liste des avis

                st.divider()
                st.subheader("Détail des avis")

                st.dataframe(
                    avis,
                    hide_index=True,
                    width="stretch"
                )

                # Affichage individuel

                st.subheader("Commentaires des passagers")

                for _, review in avis.iterrows():

                    with st.container(border=True):

                        st.write(
                            f"**Note :** {review['rating']}/5"
                        )

                        st.write(
                            f"**Passager :** {review['passenger_id']}"
                        )

                        st.write(
                            f"**Réservation :** {review['booking_id']}"
                        )

                        st.write(
                            f"**Commentaire :** {review['comment']}"
                        )

        except Exception as e:

            st.error(f"Erreur lors de la recherche : {e}")

st.divider()

st.caption(
    "Cassandra - Espace Conducteur du projet Covoiturage Tunisie"
)
