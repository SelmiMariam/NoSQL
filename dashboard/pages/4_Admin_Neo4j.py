import streamlit as st
import plotly.express as px
from pyvis.network import Network
import streamlit.components.v1 as components
import html

from services.neo4j_service import (
    get_driver,
    execute_query
)

# ==========================================
# Configuration de la page
# ==========================================

st.set_page_config(
    page_title="Administration - Neo4j",
    page_icon="📊",
    layout="wide"
)

st.title("Administration - Neo4j")

st.write(
    "Analyse du réseau de covoiturage "
    "et statistiques du graphe."
)

# ==========================================
# Verification de la connexion
# ==========================================

try:
    get_driver().verify_connectivity()
    st.success("Connexion à Neo4j réussie")

except Exception as e:
    st.error(f"Erreur de connexion : {e}")
    st.stop()

# ==========================================
# KPIs - Vue d'ensemble du graphe
# ==========================================

st.divider()
st.header("Vue d'ensemble du graphe")

# Recuperation des statistiques

nb_users = execute_query("""
    MATCH (u:User)
    RETURN count(u) AS total
""").iloc[0]["total"]

nb_trips = execute_query("""
    MATCH (t:Trip)
    RETURN count(t) AS total
""").iloc[0]["total"]

nb_cities = execute_query("""
    MATCH (c:City)
    RETURN count(c) AS total
""").iloc[0]["total"]

nb_bookings = execute_query("""
    MATCH ()-[b:BOOKED]->()
    RETURN count(b) AS total
""").iloc[0]["total"]

nb_reviews = execute_query("""
    MATCH ()-[r:RATED]->()
    RETURN count(r) AS total
""").iloc[0]["total"]

nb_relations = execute_query("""
    MATCH ()-[r]->()
    RETURN count(r) AS total
""").iloc[0]["total"]

nb_nodes = execute_query("""
    MATCH (n)
    RETURN count(n) AS total
""").iloc[0]["total"]

# Affichage des KPIs

col1, col2, col3 = st.columns(3)

col1.metric("Utilisateurs", int(nb_users))
col2.metric("Trajets", int(nb_trips))
col3.metric("Villes", int(nb_cities))

col4, col5, col6 = st.columns(3)

col4.metric("Réservations", int(nb_bookings))
col5.metric("Avis", int(nb_reviews))
col6.metric("Relations", int(nb_relations))

st.metric("Nombre total de nœuds", int(nb_nodes))

# ==========================================
# Distribution des relations
# ==========================================

st.divider()
st.header("Structure du graphe")

relations = execute_query("""
    MATCH ()-[r]->()
    RETURN type(r) AS relation,
           count(r) AS nombre
    ORDER BY nombre DESC
""")

if not relations.empty:

    fig_relations = px.bar(
        relations,
        x="relation",
        y="nombre",
        color="relation",
        text="nombre",
        title="Distribution des relations du graphe",
        labels={
            "relation": "Type de relation",
            "nombre": "Nombre de relations"
        }
    )

    fig_relations.update_layout(
        showlegend=False
    )

    st.plotly_chart(
        fig_relations,
        use_container_width=True
    )

# ==========================================
# Analyse des trajets les plus demandes
# ==========================================

st.divider()
st.header("Trajets les plus demandés")

st.caption(
    "Analyse des itinéraires selon le nombre "
    "de réservations non annulées."
)

trajets_populaires = execute_query("""

    MATCH (origine:City)<-[:FROM]-(t:Trip)
          -[:TO]->(destination:City)

    MATCH (p:User)-[b:BOOKED]->(t)

    WHERE b.status IN ["completed", "pending"]

    RETURN origine.name AS ville_depart,
           destination.name AS ville_arrivee,
           count(DISTINCT t) AS nb_trajets,
           count(DISTINCT p) AS nb_passagers,
           count(b) AS nb_reservations

    ORDER BY nb_reservations DESC,
             ville_depart ASC,
             ville_arrivee ASC

    LIMIT 10

""")

if trajets_populaires.empty:

    st.warning("Aucune donnée disponible.")

else:

    # Creation du nom de chaque itineraire

    trajets_populaires["itineraire"] = (
        trajets_populaires["ville_depart"]
        + " → "
        + trajets_populaires["ville_arrivee"]
    )

    # Recuperation du premier itineraire

    meilleur = trajets_populaires.iloc[0]

    col1, col2 = st.columns(2)

    col1.metric(
        "Itinéraire le plus demandé",
        meilleur["itineraire"]
    )

    col2.metric(
        "Nombre de réservations",
        int(meilleur["nb_reservations"])
    )

    # Graphique des itineraires

    fig_routes = px.bar(
        trajets_populaires,
        x="nb_reservations",
        y="itineraire",
        orientation="h",
        text="nb_reservations",
        hover_data=[
            "nb_trajets",
            "nb_passagers"
        ],
        title="Top 10 des itinéraires les plus demandés",
        labels={
            "nb_reservations": "Nombre de réservations",
            "itineraire": "Itinéraire",
            "nb_trajets": "Trajets réservés",
            "nb_passagers": "Passagers distincts"
        }
    )

    fig_routes.update_yaxes(
        autorange="reversed"
    )

    st.plotly_chart(
        fig_routes,
        use_container_width=True
    )

    # Tableau detaille

    with st.expander("Afficher les données détaillées"):

        st.dataframe(
            trajets_populaires,
            hide_index=True,
            use_container_width=True
        )
# ==========================================
# Exploration interactive du graphe
# ==========================================

st.divider()
st.header("Exploration du réseau de covoiturage")

st.caption(
    "Visualisez les relations entre les passagers, "
    "les conducteurs, les trajets et les villes."
)

# Recuperation des passagers

passagers_graphe = execute_query("""
    MATCH (p:User)-[:BOOKED]->(:Trip)

    RETURN DISTINCT p.user_id AS user_id,
           p.name AS nom

    ORDER BY nom
""")

if not passagers_graphe.empty:

    noms = dict(zip(
        passagers_graphe["user_id"],
        passagers_graphe["nom"]
    ))

    utilisateur_graphe = st.selectbox(
        "Sélectionnez un passager à explorer",
        options=passagers_graphe["user_id"].tolist(),
        format_func=lambda uid: f"{uid} - {noms[uid]}"
    )

    limite = st.slider(
        "Nombre maximum de réservations à visualiser",
        min_value=1,
        max_value=15,
        value=5
    )

    # Recuperation du sous-graphe

    donnees_graphe = execute_query("""

        MATCH (p:User {user_id: $user_id})
              -[b:BOOKED]->(t:Trip)

        MATCH (c:User)-[:DRIVES]->(t)

        MATCH (origine:City)<-[:FROM]-(t)
              -[:TO]->(destination:City)

        WITH p, b, t, c, origine, destination

        ORDER BY t.departure DESC

        LIMIT $limite

        OPTIONAL MATCH (p)-[r:RATED]->(c)

        WHERE r.booking_id = b.booking_id

        RETURN p.user_id AS passager_id,
               p.name AS passager,

               c.user_id AS conducteur_id,
               c.name AS conducteur,

               t.trip_id AS trajet_id,
               t.price_tnd AS prix,
               toString(t.departure) AS date_depart,

               origine.name AS depart,
               destination.name AS arrivee,

               b.booking_id AS reservation_id,
               b.status AS statut,
               r.rating AS note

    """, {
        "user_id": utilisateur_graphe,
        "limite": limite
    })

else:

    st.warning("Aucun passager disponible.")

# ==========================================
# Construction du graphe interactif
# ==========================================

if not passagers_graphe.empty:

    if donnees_graphe.empty:

        st.warning("Aucune relation à afficher.")

    else:

        # Initialisation du graphe

        net = Network(
            height="600px",
            width="100%",
            directed=True,
            bgcolor="#ffffff",
            font_color="#333333"
        )

        # Ajout des noeuds et des relations

        for _, ligne in donnees_graphe.iterrows():

            # Identifiants des noeuds

            p = ligne["passager_id"]
            c = ligne["conducteur_id"]
            t = ligne["trajet_id"]

            depart = "City_" + ligne["depart"]
            arrivee = "City_" + ligne["arrivee"]

            # Noeud passager

            net.add_node(
                p,
                label=ligne["passager"],
                title=(
                    "Passager : " +
                    html.escape(str(ligne["passager"]))
                ),
                color="#3979c9",
                size=28
            )

            # Noeud conducteur

            net.add_node(
                c,
                label=ligne["conducteur"],
                title=(
                    "Conducteur : " +
                    html.escape(str(ligne["conducteur"]))
                ),
                color="#27966b",
                size=24
            )

            # Noeud trajet

            net.add_node(
                t,
                label=t,
                title=(
                    f"Trajet : {t}<br>"
                    f"Date : {ligne['date_depart']}<br>"
                    f"Prix : {ligne['prix']} TND"
                ),
                color="#9366cf",
                size=20
            )

            # Noeuds villes

            net.add_node(
                depart,
                label=ligne["depart"],
                color="#d99a36",
                size=22
            )

            net.add_node(
                arrivee,
                label=ligne["arrivee"],
                color="#d99a36",
                size=22
            )

            # Relation BOOKED

            net.add_edge(
                p,
                t,
                label="BOOKED",
                title=f"Statut : {ligne['statut']}"
            )

            # Relation DRIVES

            net.add_edge(
                c,
                t,
                label="DRIVES"
            )

            # Relations FROM et TO

            net.add_edge(
                t,
                depart,
                label="FROM"
            )

            net.add_edge(
                t,
                arrivee,
                label="TO"
            )

            # Relation RATED

            if ligne["note"] is not None:
                if ligne["note"] == ligne["note"]:

                    net.add_edge(
                        p,
                        c,
                        label="RATED",
                        title=f"Note : {ligne['note']}/5"
                    )

        # Configuration de la disposition

        net.barnes_hut(
            gravity=-8000,
            central_gravity=0.3,
            spring_length=150,
            spring_strength=0.04
        )

        # Affichage dans Streamlit

        components.html(
            net.generate_html(),
            height=620,
            scrolling=False
        )

        # Legende

        st.markdown("""
        **Légende :**

        - 🔵 Passager
        - 🟢 Conducteur
        - 🟣 Trajet
        - 🟠 Ville
        """)

        st.caption(
            "Survolez les nœuds et les relations "
            "pour afficher leurs informations. "
            "Utilisez la souris pour déplacer "
            "les nœuds et zoomer."
        )