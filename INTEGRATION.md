# Guide d'intégration — Projet NoSQL

## 1. Objectif

Centraliser les fonctionnalités des quatre SGBD dans une application Streamlit commune basée sur la persistance polyglotte.

## 2. Organisation du dashboard

L'application contient trois espaces :

- Espace passager
- Espace conducteur
- Espace administrateur

Chaque membre développe indépendamment les fonctionnalités de son SGBD.

## 3. Fichiers à créer

| SGBD | Page | Service |
|---|---|---|
| MongoDB | pages/3_Admin_MongoDB.py | services/mongodb_service.py |
| Neo4j | pages/4_Admin_Neo4j.py | services/neo4j_service.py |
| Redis | pages/5_Admin_Redis.py | services/redis_service.py |
| Cassandra | pages/6_Admin_Cassandra.py | services/cassandra_service.py |

Tous ces fichiers doivent être placés dans le dossier dashboard.

La page d'accueil détecte automatiquement les pages portant les noms indiqués.

## 4. Installation et exécution

Depuis la racine du projet :

```cmd
docker compose up -d
```

Installer les dépendances Python :

```cmd
python -m pip install -r dashboard/requirements.txt
```

Lancer l'application :

```cmd
python -m streamlit run dashboard/app.py
```

Adresse de l'application : http://localhost:8501

Chaque membre doit également exécuter les scripts d'initialisation et d'importation propres à son SGBD.

## 5. Règles d'intégration

- Utiliser le même dataset pour les quatre SGBD.
- Conserver les identifiants user_id, trip_id, booking_id et review_id.
- Centraliser les connexions et les requêtes réutilisables dans le dossier services.
- Ajouter les nouvelles dépendances dans requirements.txt.
- Ne pas modifier les fichiers des autres membres sans coordination.
- Ne pas régénérer les données sans l'accord du groupe.
- Ne pas publier de véritables mots de passe ou tokens sur GitHub.

## 6. Organisation Git

Chaque membre travaille sur une branche dédiée :

- feature/mongodb
- feature/neo4j
- feature/redis
- feature/cassandra

Après validation des fonctionnalités, chaque branche sera intégrée à main à l'aide d'une Pull Request.

## 7. Synchronisation des données

MongoDB est proposé comme source principale des données métier.

Neo4j exploite les relations entre les utilisateurs, les conducteurs et les trajets.

Redis gère les données nécessitant un accès rapide.

Cassandra conserve les événements et les données d'activité.

La synchronisation des quatre bases doit être assurée par la couche applicative. Elle n'est pas automatique.

Les opérations d'écriture communes nécessitent une coordination entre les membres du groupe.

## 8. État actuel de l'intégration Neo4j

- Modélisation du graphe
- Contraintes d'unicité
- Importation des données
- Opérations CRUD
- Recommandations personnalisées
- Recherche de trajets disponibles
- Analyse des itinéraires populaires
- Visualisation interactive du graphe
- Interface Streamlit

Les espaces utilisateurs sont actuellement des interfaces de démonstration sans authentification réelle. La synchronisation dynamique entre les SGBD reste à intégrer.