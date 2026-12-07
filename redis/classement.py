# =====================================================================
# Projet NoSQL - Covoiturage etudiant : Redis (classement des conducteurs)
#
# MongoDB reste la source de verite (collection reviews, base covoit).
# Redis garde une copie calculee pour repondre instantanement :
#   - la note moyenne d'un conducteur      -> HASH   conducteur:<driver_id>
#   - le classement / le Top 10            -> ZSET   classement:conducteurs
#
# Usage (depuis la racine du projet) :
#   py redis\classement.py charger            construit Redis depuis MongoDB
#   py redis\classement.py note U0207         note moyenne d'un conducteur
#   py redis\classement.py top                Top 10 des conducteurs
#   py redis\classement.py rang U0207         position d'un conducteur
#   py redis\classement.py avis B0002 4 "ok"  nouvel avis (MongoDB + Redis)
#   py redis\classement.py verifier           compare Redis et MongoDB
#
# Prerequis : py -m pip install redis pymongo
# =====================================================================

import argparse
import sys

import redis
from pymongo import MongoClient
from pymongo.errors import PyMongoError

MONGO_URI = "mongodb://localhost:27017"
MONGO_DB = "covoit"
REDIS_HOST, REDIS_PORT = "localhost", 6379

CLE_CLASSEMENT = "classement:conducteurs"
PREFIXE_CONDUCTEUR = "conducteur:"

# Meme seuil que la requete MongoDB 3.5 (Top 5 : au moins 5 avis).
MIN_AVIS = 5


# ---------------------------------------------------------------------
# Connexions
# ---------------------------------------------------------------------
def connecter_mongo():
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    client.admin.command("ping")
    return client[MONGO_DB]


def connecter_redis():
    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    r.ping()
    return r


# ---------------------------------------------------------------------
# Score du classement
# ---------------------------------------------------------------------
# Un ZSET trie sur UN seul nombre. Mongo (requete 3.5) trie sur la moyenne
# puis, a egalite, sur le nombre d'avis. On encode les deux dans le score :
#   score = moyenne + nb_avis / 10 000 000
# Le 2e terme est trop petit pour changer l'ordre des moyennes : il ne
# departage que les conducteurs ayant exactement la meme moyenne.
def calculer_score(moyenne, nb_avis):
    return moyenne + nb_avis / 10_000_000


# ---------------------------------------------------------------------
# Mise a jour atomique d'un conducteur apres UN avis (script Lua).
# Redis execute tout le script d'un bloc : pas de situation intermediaire
# ou la somme serait a jour mais pas le classement.
# KEYS[1] = conducteur:<id>   KEYS[2] = classement:conducteurs
# ARGV    = driver_id, note, MIN_AVIS, nom
# ---------------------------------------------------------------------
SCRIPT_NOUVEL_AVIS = """
local somme = redis.call('HINCRBY', KEYS[1], 'somme', ARGV[2])
local nb    = redis.call('HINCRBY', KEYS[1], 'nb_avis', 1)
local moyenne = somme / nb
redis.call('HSETNX', KEYS[1], 'nom', ARGV[4])
redis.call('HSET', KEYS[1], 'moyenne', string.format('%.4f', moyenne))
if nb >= tonumber(ARGV[3]) then
  redis.call('ZADD', KEYS[2], moyenne + nb / 10000000, ARGV[1])
end
return {nb, string.format('%.4f', moyenne)}
"""


# ---------------------------------------------------------------------
# Fonctionnalite 0 : construire / reconstruire Redis depuis MongoDB
# ---------------------------------------------------------------------
def stats_depuis_mongo(db):
    """Somme et nombre d'avis par conducteur (meme logique que Mongo 3.4/3.5)."""
    return list(db.reviews.aggregate([
        {"$group": {"_id": "$driver_id",
                    "somme": {"$sum": "$rating"},
                    "nb_avis": {"$sum": 1}}}
    ]))


def charger(db, r):
    # Repartir de zero : evite les valeurs perimees, relancable a volonte.
    for cle in r.scan_iter(PREFIXE_CONDUCTEUR + "*"):
        r.unlink(cle)
    r.delete(CLE_CLASSEMENT)

    noms = {u["user_id"]: u["name"]
            for u in db.users.find({}, {"_id": 0, "user_id": 1, "name": 1})}

    stats = stats_depuis_mongo(db)
    pipe = r.pipeline()
    for s in stats:
        driver_id, somme, nb = s["_id"], int(s["somme"]), s["nb_avis"]
        moyenne = somme / nb
        pipe.hset(PREFIXE_CONDUCTEUR + driver_id, mapping={
            "nom": noms.get(driver_id, ""),
            "somme": somme,
            "nb_avis": nb,
            "moyenne": f"{moyenne:.4f}",
        })
        if nb >= MIN_AVIS:
            pipe.zadd(CLE_CLASSEMENT, {driver_id: calculer_score(moyenne, nb)})
    pipe.execute()
    return len(stats), r.zcard(CLE_CLASSEMENT)


# ---------------------------------------------------------------------
# Fonctionnalite 1 : note moyenne d'un conducteur
# ---------------------------------------------------------------------
def note_conducteur(r, driver_id):
    d = r.hgetall(PREFIXE_CONDUCTEUR + driver_id)
    return d or None


# ---------------------------------------------------------------------
# Fonctionnalite 2 : Top N des conducteurs
# ---------------------------------------------------------------------
def top_n(r, n=10):
    ids = r.zrevrange(CLE_CLASSEMENT, 0, n - 1)
    pipe = r.pipeline()
    for driver_id in ids:
        pipe.hgetall(PREFIXE_CONDUCTEUR + driver_id)
    fiches = pipe.execute()
    return [dict(f, driver_id=i) for i, f in zip(ids, fiches)]


# ---------------------------------------------------------------------
# Fonctionnalite 3 : classement temps reel
# ---------------------------------------------------------------------
def rang_conducteur(r, driver_id):
    """Position (1 = meilleur) ou None si le conducteur n'est pas classe."""
    pos = r.zrevrank(CLE_CLASSEMENT, driver_id)
    return None if pos is None else pos + 1


def prochain_review_id(db):
    # Tri numerique (un tri texte placerait R9999 apres R10000).
    ids = [int(d["review_id"][1:])
           for d in db.reviews.find({}, {"_id": 0, "review_id": 1})]
    return f"R{max(ids, default=0) + 1:04d}"


def ajouter_avis(db, r, booking_id, note, commentaire=""):
    """Enregistre un avis dans MongoDB puis met Redis a jour.

    Meme logique que la requete MongoDB 3.1 : le conducteur est celui du
    trajet associe a la reservation.
    """
    if note not in (1, 2, 3, 4, 5):
        raise ValueError("La note doit etre un entier de 1 a 5.")
    b = db.bookings.find_one({"booking_id": booking_id})
    if b is None:
        raise ValueError(f"Reservation {booking_id} introuvable.")
    if b["status"] != "completed":
        raise ValueError(f"Reservation {booking_id} non terminee (statut : {b['status']}).")
    if db.reviews.find_one({"booking_id": booking_id}):
        raise ValueError(f"La reservation {booking_id} a deja un avis.")
    t = db.trips.find_one({"trip_id": b["trip_id"]})
    driver_id = t["driver_id"]

    # 1) MongoDB : source de verite
    review_id = prochain_review_id(db)
    db.reviews.insert_one({
        "review_id": review_id, "booking_id": booking_id,
        "passenger_id": b["passenger_id"], "driver_id": driver_id,
        "rating": note, "comment": commentaire,
    })

    # 2) Redis : mise a jour atomique de la moyenne et du classement
    nom = (db.users.find_one({"user_id": driver_id}) or {}).get("name", "")
    try:
        nb, moyenne = r.eval(SCRIPT_NOUVEL_AVIS, 2,
                             PREFIXE_CONDUCTEUR + driver_id, CLE_CLASSEMENT,
                             driver_id, note, MIN_AVIS, nom)
    except redis.RedisError as e:
        print(f"ATTENTION : avis {review_id} enregistre dans MongoDB mais Redis "
              f"n'a pas pu etre mis a jour ({e}).\n"
              f"Lancez : py redis\\classement.py charger")
        return review_id, driver_id, None, None
    return review_id, driver_id, nb, moyenne


# ---------------------------------------------------------------------
# Controle de coherence MongoDB <-> Redis
# ---------------------------------------------------------------------
def verifier(db, r):
    erreurs = []
    attendu = {s["_id"]: (int(s["somme"]), s["nb_avis"]) for s in stats_depuis_mongo(db)}

    for driver_id, (somme, nb) in attendu.items():
        d = note_conducteur(r, driver_id)
        if d is None:
            erreurs.append(f"{driver_id} : absent de Redis")
        elif int(d["somme"]) != somme or int(d["nb_avis"]) != nb:
            erreurs.append(f"{driver_id} : Mongo=({somme},{nb}) Redis=({d['somme']},{d['nb_avis']})")
        elif abs(float(d["moyenne"]) - somme / nb) > 0.0001:
            erreurs.append(f"{driver_id} : moyenne Redis {d['moyenne']} != {somme / nb:.4f}")

    classes_attendus = {i for i, (_, nb) in attendu.items() if nb >= MIN_AVIS}
    classes_redis = set(r.zrange(CLE_CLASSEMENT, 0, -1))
    if classes_attendus != classes_redis:
        erreurs.append(f"classement : {len(classes_attendus ^ classes_redis)} conducteur(s) en trop ou manquant(s)")

    # Meme ordre que Mongo (moyenne puis nb d'avis) sur le Top 10
    ordre_mongo = sorted(classes_attendus,
                         key=lambda i: (-attendu[i][0] / attendu[i][1], -attendu[i][1]))[:10]
    cles = lambda ids: [(round(attendu[i][0] / attendu[i][1], 4), attendu[i][1]) for i in ids]
    if cles(ordre_mongo) != cles(r.zrevrange(CLE_CLASSEMENT, 0, 9)):
        erreurs.append("Top 10 : l'ordre differe de celui calcule depuis MongoDB")
    return erreurs, len(attendu), len(classes_attendus)


# ---------------------------------------------------------------------
# Ligne de commande
# ---------------------------------------------------------------------
def afficher_top(lignes):
    print(f"{'Rang':<5}{'Conducteur':<12}{'Nom':<28}{'Moyenne':<9}{'Avis':<5}")
    for i, d in enumerate(lignes, start=1):
        print(f"{i:<5}{d['driver_id']:<12}{d['nom'][:26]:<28}{d['moyenne']:<9}{d['nb_avis']:<5}")


def main():
    p = argparse.ArgumentParser(description="Classement des conducteurs avec Redis")
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("charger", help="construit Redis depuis MongoDB")
    c = sp.add_parser("note", help="note moyenne d'un conducteur");  c.add_argument("driver_id")
    c = sp.add_parser("top", help="Top N des conducteurs");          c.add_argument("--n", type=int, default=10)
    c = sp.add_parser("rang", help="position d'un conducteur");      c.add_argument("driver_id")
    c = sp.add_parser("avis", help="ajoute un avis (Mongo + Redis)")
    c.add_argument("booking_id"); c.add_argument("note", type=int); c.add_argument("commentaire", nargs="?", default="")
    sp.add_parser("verifier", help="compare Redis et MongoDB")
    a = p.parse_args()

    try:
        r = connecter_redis()
        db = connecter_mongo() if a.cmd in ("charger", "avis", "verifier") else None
    except redis.RedisError:
        sys.exit("Redis ne repond pas. Lancez : docker compose up -d redis")
    except PyMongoError:
        sys.exit("MongoDB ne repond pas. Lancez : docker compose up -d mongo "
                 "(puis mongo\\import_mongo.ps1 si la base est vide)")

    if a.cmd == "charger":
        nb_cond, nb_classes = charger(db, r)
        print(f"Redis charge : {nb_cond} conducteurs, {nb_classes} classes (au moins {MIN_AVIS} avis).")
    elif a.cmd == "note":
        d = note_conducteur(r, a.driver_id)
        print(f"{a.driver_id} : aucun avis." if d is None else
              f"{a.driver_id} ({d['nom']}) : moyenne {d['moyenne']} sur {d['nb_avis']} avis.")
    elif a.cmd == "top":
        afficher_top(top_n(r, a.n))
    elif a.cmd == "rang":
        pos, d = rang_conducteur(r, a.driver_id), note_conducteur(r, a.driver_id)
        if d is None:
            print(f"{a.driver_id} : aucun avis.")
        elif pos is None:
            print(f"{a.driver_id} : {d['nb_avis']} avis, pas encore classe (minimum {MIN_AVIS}).")
        else:
            print(f"{a.driver_id} ({d['nom']}) : rang {pos} sur {r.zcard(CLE_CLASSEMENT)}, moyenne {d['moyenne']}.")
    elif a.cmd == "avis":
        try:
            rid, driver_id, nb, moyenne = ajouter_avis(db, r, a.booking_id, a.note, a.commentaire)
        except ValueError as e:
            sys.exit(f"Erreur : {e}")
        print(f"Avis {rid} enregistre pour {driver_id}.")
        if nb is not None:
            print(f"Nouvelle moyenne : {moyenne} sur {nb} avis. Rang : {rang_conducteur(r, driver_id) or 'non classe'}")
    elif a.cmd == "verifier":
        erreurs, nb_cond, nb_classes = verifier(db, r)
        if erreurs:
            print("INCOHERENCES :"); [print(" -", e) for e in erreurs[:20]]
            sys.exit(1)
        print(f"OK : Redis est coherent avec MongoDB ({nb_cond} conducteurs, {nb_classes} classes).")


if __name__ == "__main__":
    main()
