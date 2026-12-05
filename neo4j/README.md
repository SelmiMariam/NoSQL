# Neo4j — Plateforme de covoiturage étudiant

## 1. Présentation

Dans le cadre de notre projet NoSQL, nous utilisons une architecture basée sur la persistance polyglotte, combinant quatre systèmes de gestion de bases de données :

- MongoDB : stockage des données métier.
- Neo4j : gestion et analyse des relations.
- Redis : cache et classements en temps réel.
- Cassandra : stockage et analyse des événements.

Neo4j est principalement utilisé pour les recommandations personnalisées de conducteurs, l'analyse des itinéraires les plus demandés et l'exploration du réseau de covoiturage.

## 2. Justification du choix de Neo4j

Neo4j est une base de données NoSQL orientée graphe qui représente les données sous forme de nœuds, de relations et de propriétés.

Ce modèle est particulièrement adapté à notre application, car les recommandations nécessitent l'exploration de plusieurs relations entre les passagers, les conducteurs et les trajets.

Les principaux avantages sont :

- Représentation naturelle des relations entre les entités.
- Exploration des connexions directes et indirectes.
- Requêtes de recommandation avec le langage Cypher.
- Visualisation interactive du réseau.
- Utilisation de contraintes d'unicité pour garantir l'intégrité des identifiants.

## 3. Modélisation des données

### 3.1. Les nœuds

| Label | Description | Propriétés |
|---|---|---|
| User | Utilisateur de la plateforme | user_id, name, email, city, role, created_at |
| Trip | Trajet proposé | trip_id, departure, seats, price_tnd |
| City | Ville desservie | name |

Un utilisateur peut être passager, conducteur ou les deux.

### 3.2. Les relations

| Relation | Nœud source | Nœud destination | Description |
|---|---|---|---|
| DRIVES | User | Trip | Un conducteur propose un trajet |
| BOOKED | User | Trip | Un passager réserve un trajet |
| FROM | Trip | City | Ville de départ |
| TO | Trip | City | Ville d'arrivée |
| RATED | User | User | Un passager évalue un conducteur |

La relation BOOKED contient les propriétés booking_id, status et booked_at.

La relation RATED contient les propriétés review_id, booking_id, rating et comment.

## 4. Volumétrie des données

### Nœuds

| Type | Nombre |
|---|---:|
| User | 500 |
| Trip | 2 000 |
| City | 8 |
| Total | 2 508 |

### Relations

| Type | Nombre |
|---|---:|
| DRIVES | 2 000 |
| BOOKED | 4 981 |
| FROM | 2 000 |
| TO | 2 000 |
| RATED | 2 044 |
| Total | 13 025 |

Ces valeurs correspondent au dataset initial importé dans Neo4j.

## 5. Organisation des fichiers

```text
neo4j/
├── convert_trips.py
├── contraintes.cypher
├── import_neo4j.cypher
├── crud.cypher
├── requetes_neo4j.cypher
└── README.md
```

| Fichier | Rôle |
|---|---|
| convert_trips.py | Conversion des trajets JSON en CSV |
| contraintes.cypher | Création des contraintes d'unicité |
| import_neo4j.cypher | Importation des nœuds et relations |
| crud.cypher | Démonstration des opérations CRUD |
| requetes_neo4j.cypher | Requêtes analytiques et recommandations |

## 6. Installation et configuration

### 6.1. Prérequis

- Docker Desktop
- Docker Compose
- Python
- Git

### 6.2. Démarrage de Neo4j

Depuis la racine du projet :

```bash
docker compose up -d neo4j
```

Vérifier l'état du conteneur :

```bash
docker compose ps
```

### 6.3. Accès à Neo4j Browser

- Interface : http://localhost:7474
- Protocole Bolt : bolt://localhost:7687
- Utilisateur : neo4j
- Mot de passe : selon la configuration Docker Compose

## 7. Importation des données

### 7.1. Conversion des trajets

```bash
python neo4j/convert_trips.py
```

Cette opération permet de convertir les données de trips.json au format CSV exploitable par LOAD CSV.

### 7.2. Création des contraintes

Depuis l'invite de commandes Windows (CMD) :

```cmd
docker compose exec -T neo4j cypher-shell -u neo4j -p password123 -d neo4j < neo4j\contraintes.cypher
```

Les contraintes garantissent l'unicité des propriétés suivantes :

- User.user_id
- Trip.trip_id
- City.name

### 7.3. Importation du dataset

```cmd
docker compose exec -T neo4j cypher-shell -u neo4j -p password123 -d neo4j < neo4j\import_neo4j.cypher
```

Le mot de passe indiqué correspond uniquement à la configuration locale de démonstration.

Les données proviennent du dataset commun utilisé par les quatre SGBD.

L'instruction MERGE permet de limiter la création de doublons lors des importations successives.

### 7.4. Vérification

```cypher
MATCH (n)
RETURN labels(n) AS type, count(n) AS nombre;
```

```cypher
MATCH ()-[r]->()
RETURN type(r) AS relation, count(r) AS nombre;
```

### 7.5. Vérification des contraintes

```cypher
SHOW CONSTRAINTS;
```

## 8. Opérations CRUD

Les opérations CRUD sont disponibles dans le fichier crud.cypher.

| Opération | Instruction Cypher |
|---|---|
| Create | CREATE / MERGE |
| Read | MATCH / RETURN |
| Update | SET |
| Delete | DELETE / DETACH DELETE |

Les démonstrations utilisent des données temporaires afin de préserver le dataset initial.

Exemple de création :

```cypher
CREATE (:User {
    user_id: "TEST_U001",
    name: "Utilisateur Test",
    role: "passenger"
});
```

Lecture :

```cypher
MATCH (u:User {user_id: "TEST_U001"})
RETURN u;
```

Modification :

```cypher
MATCH (u:User {user_id: "TEST_U001"})
SET u.name = "Utilisateur Modifie"
RETURN u;
```

Suppression :

```cypher
MATCH (u:User {user_id: "TEST_U001"})
DETACH DELETE u;
```

Ces opérations concernent uniquement Neo4j et ne déclenchent pas automatiquement une synchronisation avec les autres SGBD.

## 9. Requêtes analytiques

### 9.1. Identification des conducteurs connus

Identifier les conducteurs avec lesquels un passager a déjà effectué des trajets.

### 9.2. Identification des passagers similaires

Identifier les passagers ayant effectué des trajets avec au moins un conducteur commun.

### 9.3. Recommandations personnalisées

Le système repose sur une approche de filtrage collaboratif utilisant les relations du graphe.

Principe :

1. Identifier les anciens conducteurs du passager.
2. Identifier les autres passagers ayant voyagé avec ces conducteurs.
3. Explorer les conducteurs avec lesquels ces passagers ont voyagé.
4. Calculer un score selon le nombre de passagers similaires distincts.
5. Classer les conducteurs selon leur score et leur note moyenne.

Seules les réservations terminées sont utilisées pour déterminer la similarité entre les passagers.

### 9.4. Recherche de trajets disponibles

L'interface passager améliore les recommandations en appliquant les critères suivants :

- Ville de départ.
- Ville d'arrivée.
- Date de départ future.
- Nombre de places disponibles.
- Score de recommandation.
- Note moyenne du conducteur.

Calcul des places disponibles :

Places disponibles = Capacité du trajet − Nombre de réservations non annulées.

Les réservations pending et completed sont considérées comme occupant une place.

Les trajets sans score de recommandation positif restent accessibles en tant que trajets disponibles non personnalisés.

### 9.5. Analyse des itinéraires populaires

Les itinéraires sont classés selon le nombre de réservations non annulées.

```cypher
MATCH (origine:City)<-[:FROM]-(t:Trip)
      -[:TO]->(destination:City)

MATCH (p:User)-[b:BOOKED]->(t)

WHERE b.status IN ["completed", "pending"]

RETURN origine.name AS ville_depart,
       destination.name AS ville_arrivee,
       count(DISTINCT t) AS nb_trajets,
       count(DISTINCT p) AS nb_passagers,
       count(b) AS nb_reservations

ORDER BY nb_reservations DESC

LIMIT 10;
```

## 10. Interface Streamlit

### 10.1. Architecture

```text
dashboard/
├── app.py
├── requirements.txt
├── services/
│   ├── __init__.py
│   └── neo4j_service.py
└── pages/
    ├── 1_Passager.py
    ├── 2_Conducteur.py
    └── 4_Admin_Neo4j.py
```

Le fichier neo4j_service.py centralise la connexion à Neo4j et l'exécution des requêtes Cypher.

### 10.2. Installation

```bash
python -m pip install -r dashboard/requirements.txt
```

### 10.3. Exécution

```bash
python -m streamlit run dashboard/app.py
```

Adresse : http://localhost:8501

### 10.4. Espace passager

- Sélection d'un passager.
- Recherche par ville de départ et destination.
- Recommandations personnalisées.
- Consultation des notes des conducteurs.
- Affichage des prix et places disponibles.
- Présentation des trajets sous forme de cartes.

### 10.5. Espace conducteur

- Analyse de la demande par ville de départ.
- Classement des destinations populaires.
- Nombre de réservations.
- Nombre de passagers distincts.
- Nombre moyen de réservations par trajet réservé.

### 10.6. Espace administrateur

- Statistiques globales du graphe.
- Nombre de nœuds et de relations.
- Distribution des types de relations.
- Classement des itinéraires populaires.
- Exploration interactive du graphe avec PyVis.

## 11. Technologies utilisées

| Technologie | Utilisation |
|---|---|
| Neo4j 5 | Base de données orientée graphe |
| Cypher | Langage de requêtes |
| Docker | Conteneurisation |
| Python | Couche applicative |
| Streamlit | Interface utilisateur |
| Pandas | Manipulation des résultats |
| Plotly | Visualisation des statistiques |
| PyVis | Visualisation interactive du graphe |
| Git et GitHub | Gestion des versions et collaboration |

## 12. Limites et perspectives

- Synchronisation dynamique avec MongoDB, Redis et Cassandra à intégrer.
- Authentification et contrôle d'accès à implémenter.
- Disponibilité des places calculée à partir des données locales de Neo4j.
- Système de recommandation dépendant de l'historique des passagers.
- Analyse de la demande descriptive et non prédictive.
- Interface actuellement dédiée à la consultation des données.
- Dates des trajets dépendantes de la période couverte par le dataset.

## 13. Conclusion

Neo4j apporte une valeur complémentaire aux autres SGBD grâce à sa capacité à représenter et explorer les relations entre les utilisateurs.

Son utilisation permet de proposer des recommandations personnalisées, d'analyser les itinéraires les plus demandés et de visualiser le réseau de covoiturage.

Cette approche illustre les avantages de la persistance polyglotte, dans laquelle chaque SGBD est choisi en fonction des besoins spécifiques de l'application.

## 14. Références

- Neo4j Documentation : https://neo4j.com/docs/
- Cypher Manual : https://neo4j.com/docs/cypher-manual/5/
- Neo4j Python Driver : https://neo4j.com/docs/python-manual/current/
- Streamlit : https://docs.streamlit.io/
- PyVis : https://pyvis.readthedocs.io/
- Plotly : https://plotly.com/python/
- Docker : https://docs.docker.com/
- Polyglot Persistence : https://martinfowler.com/bliki/PolyglotPersistence.html
