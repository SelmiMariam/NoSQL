import streamlit as st
from pathlib import Path

# ==========================================
# Configuration de la page
# ==========================================

st.set_page_config(
    page_title="Covoiturage Tunisie",
    page_icon="🚗",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent

# ==========================================
# Fonction de navigation
# ==========================================

def afficher_lien(fichier, titre, icone):

    chemin = BASE_DIR / "pages" / fichier

    if chemin.is_file():

        st.page_link(
            f"pages/{fichier}",
            label=titre,
            icon=icone
        )

    else:

        st.caption("Module en cours d'intégration")

# ==========================================
# Page d'accueil
# ==========================================

st.title("🚗 Covoiturage Tunisie")

st.subheader(
    "Plateforme intelligente de covoiturage étudiant"
)

st.write(
    "Voyagez ensemble, partagez vos trajets "
    "et réduisez vos dépenses."
)

st.divider()

# ==========================================
# Espaces utilisateurs
# ==========================================

st.header("Choisissez votre espace")

col1, col2, col3 = st.columns(3)

# Espace passager

with col1:

    with st.container(border=True):

        st.subheader("👤 Passager")

        st.write(
            "Recherchez un trajet adapté à vos besoins "
            "et découvrez vos conducteurs recommandés."
        )

        afficher_lien(
            "1_Passager.py",
            "Accéder à l'espace passager",
            "👤"
        )

# Espace conducteur

with col2:

    with st.container(border=True):

        st.subheader("🚘 Conducteur")

        st.write(
            "Analysez la demande et identifiez "
            "les destinations les plus populaires."
        )

        afficher_lien(
            "2_Conducteur.py",
            "Accéder à l'espace conducteur",
            "🚘"
        )

# Espace administrateur

with col3:

    with st.container(border=True):

        st.subheader("🛡️ Administrateur")

        st.write(
            "Consultez les statistiques et analysez "
            "les données de la plateforme."
        )

        afficher_lien(
            "3_Admin_MongoDB.py",
            "Dashboard MongoDB",
            "📄"
        )

        afficher_lien(
            "4_Admin_Neo4j.py",
            "Dashboard Neo4j",
            "🔗"
        )

        afficher_lien(
            "5_Admin_Redis.py",
            "Dashboard Redis",
            "⚡"
        )

        afficher_lien(
            "6_Admin_Cassandra.py",
            "Dashboard Cassandra",
            "📊"
        )

# ==========================================
# Architecture technique
# ==========================================

st.divider()

st.header("Architecture technique")

st.write(
    "Notre application repose sur la persistance "
    "polyglotte : chaque système de gestion de "
    "bases de données répond à des besoins spécifiques."
)

col1, col2 = st.columns(2)

with col1:

    with st.container(border=True):

        st.subheader("MongoDB")
        st.caption("Base de données documentaire")

        st.markdown("""
        - Gestion des utilisateurs
        - Gestion des trajets
        - Gestion des réservations
        - Stockage des avis
        """)

    with st.container(border=True):

        st.subheader("Redis")
        st.caption("Base de données clé-valeur")

        st.markdown("""
        - Mise en cache
        - Classements en temps réel
        - Gestion rapide de la disponibilité
        """)

with col2:

    with st.container(border=True):

        st.subheader("Neo4j")
        st.caption("Base de données orientée graphe")

        st.markdown("""
        - Recommandations personnalisées
        - Analyse des itinéraires populaires
        - Exploration des relations
        """)

    with st.container(border=True):

        st.subheader("Cassandra")
        st.caption("Base de données orientée colonnes")

        st.markdown("""
        - Historique des événements
        - Analyse de l'activité
        - Statistiques de recherche
        """)

# ==========================================
# Informations sur le projet
# ==========================================

st.divider()

st.markdown(
    "**Projet NoSQL — Génie Informatique SDIA**"
)

st.caption(
    "Institut International de Technologie (IIT) — "
    "Année universitaire 2026/2027"
)

# ==========================================
# Barre laterale
# ==========================================

with st.sidebar:

    st.title("Covoiturage Tunisie")

    st.caption(
        "Plateforme de covoiturage étudiant"
    )

    st.divider()

    st.write("Architecture polyglotte")

    st.caption(
        "MongoDB | Neo4j | Redis | Cassandra"
    )
