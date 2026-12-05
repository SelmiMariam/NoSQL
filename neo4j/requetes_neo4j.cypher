// ==========================================
// Requetes analytiques - Neo4j
// ==========================================

// Q1 : Top 10 des conducteurs les plus populaires

MATCH (p:User)-[b:BOOKED]->(t:Trip)
      <-[:DRIVES]-(c:User)

WHERE b.status = "completed"

RETURN c.user_id AS conducteur_id,
       c.name AS conducteur,
       count(DISTINCT p) AS nb_passagers,
       count(DISTINCT t) AS nb_trajets,
       count(b) AS nb_reservations

ORDER BY nb_passagers DESC

LIMIT 10;

// Q2 : Identification des passagers similaires

MATCH (p:User {user_id: "U0008"})
      -[b1:BOOKED]->(t1:Trip)
      <-[:DRIVES]-(c:User)

MATCH (c)-[:DRIVES]->(t2:Trip)
      <-[b2:BOOKED]-(autre:User)

WHERE p <> autre
AND b1.status = "completed"
AND b2.status = "completed"

RETURN autre.user_id AS passager_id,
       autre.name AS passager,
       count(DISTINCT c) AS conducteurs_communs,
       collect(DISTINCT c.name) AS liste_conducteurs

ORDER BY conducteurs_communs DESC
LIMIT 10;

// Q3 : Recommandation personnalisee de conducteurs

// Identifier les conducteurs connus
MATCH (p:User {user_id: "U0008"})
      -[b1:BOOKED]->(t1:Trip)
      <-[:DRIVES]-(c:User)

// Identifier les passagers similaires
MATCH (c)-[:DRIVES]->(t2:Trip)
      <-[b2:BOOKED]-(autre:User)

// Identifier de nouveaux conducteurs
MATCH (autre)-[b3:BOOKED]->(t3:Trip)
      <-[:DRIVES]-(recommande:User)

WHERE p <> autre
AND p <> recommande
AND b1.status = "completed"
AND b2.status = "completed"
AND b3.status = "completed"

// Exclure les conducteurs deja connus
AND NOT EXISTS {
    MATCH (p)-[b:BOOKED]->(:Trip)
          <-[:DRIVES]-(recommande)
    WHERE b.status = "completed"
}

RETURN recommande.user_id AS conducteur_id,
       recommande.name AS conducteur,
       count(DISTINCT autre) AS passagers_en_commun

ORDER BY passagers_en_commun DESC
LIMIT 10;

MATCH chemin1 =
(p:User {user_id: "U0008"})
-[b1:BOOKED]->(t1:Trip)
<-[:DRIVES]-(c:User)

MATCH chemin2 =
(c)-[:DRIVES]->(t2:Trip)
<-[b2:BOOKED]-(autre:User)

MATCH chemin3 =
(autre)-[b3:BOOKED]->(t3:Trip)
<-[:DRIVES]-(recommande:User)

WHERE p <> autre
AND p <> recommande
AND b1.status = "completed"
AND b2.status = "completed"
AND b3.status = "completed"

AND NOT EXISTS {
    MATCH (p)-[b:BOOKED]->(:Trip)
          <-[:DRIVES]-(recommande)
    WHERE b.status = "completed"
}

RETURN chemin1, chemin2, chemin3
LIMIT 5;

// Q4 : Classement avance des recommandations

MATCH (p:User {user_id: "U0008"})
      -[b1:BOOKED]->(t1:Trip)
      <-[:DRIVES]-(c:User)

MATCH (c)-[:DRIVES]->(t2:Trip)
      <-[b2:BOOKED]-(autre:User)

MATCH (autre)-[b3:BOOKED]->(t3:Trip)
      <-[:DRIVES]-(recommande:User)

WHERE p <> autre
AND p <> recommande
AND b1.status = "completed"
AND b2.status = "completed"
AND b3.status = "completed"

AND NOT EXISTS {
    MATCH (p)-[b:BOOKED]->(:Trip)
          <-[:DRIVES]-(recommande)
    WHERE b.status = "completed"
}

// Calculer le nombre de passagers similaires
WITH recommande,
     count(DISTINCT autre) AS passagers_en_commun

// Recuperer les avis du conducteur
OPTIONAL MATCH (:User)-[r:RATED]->(recommande)

RETURN recommande.user_id AS conducteur_id,
       recommande.name AS conducteur,
       passagers_en_commun,
       round(avg(r.rating), 2) AS note_moyenne,
       count(r) AS nombre_avis

ORDER BY passagers_en_commun DESC,
         note_moyenne IS NULL ASC,
         note_moyenne DESC,
         conducteur_id ASC

LIMIT 10;

// Q5 : Top 10 des trajets les plus demandes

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

LIMIT 10;

// Q6 : Analyse du reseau des villes

MATCH (ville:City)<-[:FROM|TO]-(t:Trip)
      -[:FROM|TO]->(autre:City)

WHERE ville <> autre

RETURN ville.name AS ville,
       count(DISTINCT autre) AS villes_connectees,
       count(DISTINCT t) AS total_trajets,
       collect(DISTINCT autre.name) AS destinations_connectees

ORDER BY villes_connectees DESC,
         total_trajets DESC,
         ville ASC;

// Q6.1 : Nombre de departs et arrivees par ville

MATCH (ville:City)

OPTIONAL MATCH (ville)<-[:FROM]-(depart:Trip)

WITH ville, count(depart) AS nb_departs

OPTIONAL MATCH (ville)<-[:TO]-(arrivee:Trip)

WITH ville,
     nb_departs,
     count(arrivee) AS nb_arrivees

RETURN ville.name AS ville,
       nb_departs,
       nb_arrivees,
       nb_departs + nb_arrivees AS total_trajets

ORDER BY total_trajets DESC;

