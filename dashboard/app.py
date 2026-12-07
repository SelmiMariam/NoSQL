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

# Pages enregistrees et navigation par espace
PAGES = {}
GROUPES = {'Passager': [('5_Passager_Mongo.py', 'Passager MongoDB'),
              ('1_Passager.py', 'Passager Neo4j'),
              ('9_Passager_Cassandra.py', 'Passager Cassandra')],
 'Conducteur': [('6_Conducteur_Mongo.py', 'Conducteur MongoDB'),
                ('2_Conducteur.py', 'Conducteur Neo4j'),
                ('10_Conducteur_Cassandra.py', 'Conducteur Cassandra')],
 'Administrateur': [('3_Admin_Mongo.py', 'Admin MongoDB'),
                    ('7_Gestion_Mongo.py', 'Gestion MongoDB'),
                    ('4_Admin_Neo4j.py', 'Admin Neo4j'),
                    ('8_Admin_Cassandra.py', 'Admin Cassandra'),
                    ('8_Admin_Redis.py', 'Admin Redis')]}

def afficher_lien(fichier, titre, icone):
    page = PAGES.get(fichier)
    if page is not None:
        st.page_link(page, label=titre, icon=icone)
    else:
        st.caption(f"Page indisponible : {fichier}")

def accueil():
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
            st.write("Recherchez, réservez et découvrez vos recommandations.")
            afficher_lien("5_Passager_Mongo.py", "MongoDB — Recherche et réservations", "📄")
            afficher_lien("1_Passager.py", "Neo4j — Recommandations", "🔗")
            afficher_lien("9_Passager_Cassandra.py", "Cassandra — Espace passager", "📊")

    # Espace conducteur
    with col2:
        with st.container(border=True):
            st.subheader("🚘 Conducteur")
            st.write("Gérez vos trajets et analysez la demande.")
            afficher_lien("6_Conducteur_Mongo.py", "MongoDB — Espace conducteur", "📄")
            afficher_lien("2_Conducteur.py", "Neo4j — Itinéraires populaires", "🔗")
            afficher_lien("10_Conducteur_Cassandra.py", "Cassandra — Espace conducteur", "📊")

    # Espace administrateur
    with col3:
        with st.container(border=True):
            st.subheader("🛡️ Administrateur")
            st.write("Consultez les statistiques et gérez les données.")
            afficher_lien("3_Admin_Mongo.py", "MongoDB — Statistiques", "📄")
            afficher_lien("7_Gestion_Mongo.py", "MongoDB — Gestion", "📄")
            afficher_lien("4_Admin_Neo4j.py", "Neo4j — Analyse du graphe", "🔗")
            afficher_lien("8_Admin_Redis.py", "Redis — Classement en temps réel", "⚡")
            afficher_lien("8_Admin_Cassandra.py", "Cassandra — Analyse des événements", "📊")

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
            - Notes moyennes des conducteurs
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

# Enregistrement des pages existantes
navigation = {"": [st.Page(accueil, title="Accueil", icon="🏠", default=True)]}
for groupe, fichiers in GROUPES.items():
    pages = []
    for fichier, titre in fichiers:
        if (BASE_DIR / "pages" / fichier).is_file():
            page = st.Page(f"pages/{fichier}", title=titre)
            PAGES[fichier] = page
            pages.append(page)
    if pages:
        navigation[groupe] = pages

page_active = st.navigation(navigation)

with st.sidebar:
    st.divider()
    st.caption("Architecture polyglotte")
    st.caption("MongoDB | Neo4j | Redis | Cassandra")

page_active.run()
