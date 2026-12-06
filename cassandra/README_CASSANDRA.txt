PARTIE CASSANDRA - PROJET COVOITURAGE
=====================================

A placer dans le dossier principal du projet sous le nom :
projet/cassandra/

Structure attendue :
projet/
  data/
    events.csv
    bookings.csv
    reviews.csv
    events_prepared.csv          (genere par le script)
    bookings_prepared.csv        (genere par le script)
    reviews_prepared.csv         (genere par le script)
    reviews_export.csv           (exporte depuis Cassandra)
    bookings_export.csv          (exporte depuis Cassandra)
  cassandra/
    README_CASSANDRA.txt
    schema_et_requetes.cql
    preparer_events.py
    preparer_bookings.py
    preparer_reviews.py
    analyser_events_final.py
    analyser_reviews.py
    analyser_bookings.py

IMPORTANT :
- Ne pas déplacer les fichiers CSV originaux du dossier data.
- Les scripts Python doivent être lancés depuis le dossier principal projet.
- Exemple : py -3.12 cassandra/analyser_reviews.py
- Le dossier data doit être monté dans Docker sous /data/import.
- Les fichiers *_prepared.csv sont générés par les scripts de préparation.
- Les fichiers *_export.csv sont générés par les commandes COPY TO dans Cassandra.

COMMANDES DE PREPARATION (depuis le dossier projet) :
  py -3.12 cassandra/preparer_events.py
  py -3.12 cassandra/preparer_bookings.py
  py -3.12 cassandra/preparer_reviews.py

COMMANDES D'ANALYSE (depuis le dossier projet) :
  py -3.12 cassandra/analyser_events_final.py
  py -3.12 cassandra/analyser_reviews.py
  py -3.12 cassandra/analyser_bookings.py

Pour partager le travail, envoyer ce dossier cassandra/ aux coéquipiers.
Pour reproduire l'importation, ils auront également besoin des CSV originaux
dans le dossier data/ commun du projet et du docker-compose.yml du projet.

CONTENU ET TRAVAIL REALISE :
- Keyspace covoiturage
- 4 tables Cassandra orientées requêtes
- Importation des événements, réservations et avis
- Vérification par SELECT
- Tests CRUD
- Export CSV et analyses Python
- Analyse de 50 000 événements, 4 981 réservations et 2 044 avis

Les deux tables Events représentent les mêmes 50 000 événements, organisés
selon deux besoins de requêtes différents. Elles ne représentent pas
100 000 événements distincts.
