
# =====================================================================
# Projet NoSQL - Covoiturage etudiant : chargement complet de Cassandra
#
# Usage (depuis n'importe ou) :
#   powershell -ExecutionPolicy Bypass -File cassandra\import_cassandra.ps1
#
# Ce script :
#   1. demarre les conteneurs Docker
#   2. attend que Cassandra soit prete
#   3. cree le Keyspace et les tables
#   4. prepare les fichiers CSV avec Python
#   5. importe events, bookings et reviews
#   6. verifie les donnees importees
#
# Il peut etre relance autant de fois que necessaire.
# Les anciennes donnees des 4 tables sont remplacees.
# =====================================================================

$ErrorActionPreference = "Stop"

# Se placer a la racine du projet
Set-Location (Split-Path -Parent $PSScriptRoot)

# Fonction pour verifier les commandes externes
function Verifier-Commande {
    param (
        [string]$Description
    )

    if ($LASTEXITCODE -ne 0) {
        throw "Erreur : $Description"
    }
}

Write-Host ""
Write-Host "=============================================="
Write-Host "     CHARGEMENT COMPLET DE CASSANDRA"
Write-Host "=============================================="

# 1. Demarrage de Docker
Write-Host ""
Write-Host "1/6 Demarrage des conteneurs Docker..."

docker compose up -d
Verifier-Commande "Demarrage de Docker"

# 2. Attente de Cassandra
Write-Host ""
Write-Host "2/6 Attente de Cassandra..."

$pret = $false

for ($i = 0; $i -lt 60; $i++) {

    docker compose exec -T cassandra cqlsh -e "DESCRIBE CLUSTER" 2>$null | Out-Null

    if ($LASTEXITCODE -eq 0) {
        $pret = $true
        break
    }

    Start-Sleep -Seconds 5
}

if (-not $pret) {
    throw "Cassandra ne repond pas. Verifiez Docker Desktop puis relancez."
}

Write-Host "Cassandra est prete."

# 3. Creation du Keyspace et des tables
Write-Host ""
Write-Host "3/6 Creation du Keyspace et des tables..."

docker compose cp cassandra/schema_et_requetes.cql cassandra:/tmp/schema_et_requetes.cql
Verifier-Commande "Copie du schema"

docker compose exec -T cassandra cqlsh -f /tmp/schema_et_requetes.cql
Verifier-Commande "Creation du schema Cassandra"

# 4. Preparation des fichiers CSV
Write-Host ""
Write-Host "4/6 Preparation des fichiers CSV..."

if (Get-Command python -ErrorAction SilentlyContinue) {
    $Python = "python"
}
elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $Python = "py"
}
else {
    throw "Python est introuvable. Installez Python 3."
}

if ($Python -eq "py") {
    & py -3 cassandra/preparer_events.py
}
else {
    & python cassandra/preparer_events.py
}
Verifier-Commande "Preparation des events"

if ($Python -eq "py") {
    & py -3 cassandra/preparer_bookings.py
}
else {
    & python cassandra/preparer_bookings.py
}
Verifier-Commande "Preparation des bookings"

if ($Python -eq "py") {
    & py -3 cassandra/preparer_reviews.py
}
else {
    & python cassandra/preparer_reviews.py
}
Verifier-Commande "Preparation des reviews"

# 5. Importation des donnees
Write-Host ""
Write-Host "5/6 Importation des donnees dans Cassandra..."

# Copier les fichiers prepares dans le conteneur
docker compose cp data/events_prepared.csv cassandra:/tmp/events_prepared.csv
Verifier-Commande "Copie events"

docker compose cp data/bookings_prepared.csv cassandra:/tmp/bookings_prepared.csv
Verifier-Commande "Copie bookings"

docker compose cp data/reviews_prepared.csv cassandra:/tmp/reviews_prepared.csv
Verifier-Commande "Copie reviews"

# Creer le fichier CQL d'importation
$ImportFile = Join-Path $env:TEMP "import_cassandra.cql"

@"
USE covoiturage;

TRUNCATE events_by_hour;
TRUNCATE events_by_type_hour;
TRUNCATE bookings_by_trip;
TRUNCATE reviews_by_driver;

COPY events_by_hour (event_date,event_hour,event_type,event_time,event_id,user_id,trip_id)
FROM '/tmp/events_prepared.csv' WITH HEADER = TRUE;

COPY events_by_type_hour (event_date,event_hour,event_type,event_time,event_id,user_id,trip_id)
FROM '/tmp/events_prepared.csv' WITH HEADER = TRUE;

COPY bookings_by_trip (trip_id,booked_at,booking_id,passenger_id,status)
FROM '/tmp/bookings_prepared.csv' WITH HEADER = TRUE;

COPY reviews_by_driver (driver_id,review_id,booking_id,passenger_id,rating,comment)
FROM '/tmp/reviews_prepared.csv' WITH HEADER = TRUE;
"@ | Set-Content -Path $ImportFile -Encoding ASCII

docker compose cp $ImportFile cassandra:/tmp/import_cassandra.cql
Verifier-Commande "Copie du fichier CQL d'importation"

docker compose exec -T cassandra cqlsh -f /tmp/import_cassandra.cql
Verifier-Commande "Importation des donnees"

# 6. Verification
Write-Host ""
Write-Host "6/6 Verification des donnees..."

docker compose exec -T cassandra cqlsh -k covoiturage -e "SELECT COUNT(*) FROM events_by_hour;"
docker compose exec -T cassandra cqlsh -k covoiturage -e "SELECT COUNT(*) FROM events_by_type_hour;"
docker compose exec -T cassandra cqlsh -k covoiturage -e "SELECT COUNT(*) FROM bookings_by_trip;"
docker compose exec -T cassandra cqlsh -k covoiturage -e "SELECT COUNT(*) FROM reviews_by_driver;"

Write-Host ""
Write-Host "=============================================="
Write-Host " IMPORTATION CASSANDRA TERMINEE AVEC SUCCES !"
Write-Host "=============================================="
