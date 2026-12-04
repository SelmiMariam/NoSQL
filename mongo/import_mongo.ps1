# =====================================================================
# Projet NoSQL - Covoiturage etudiant : chargement complet de MongoDB
#
# Usage (depuis n'importe ou) :
#   powershell -ExecutionPolicy Bypass -File mongo\import_mongo.ps1
#
# Ce script :
#   1. demarre les conteneurs Docker
#   2. importe users, trips, bookings, reviews (en remplacant l'existant)
#   3. cree les index, convertit les dates et execute les requetes
# Il peut etre relance autant de fois que necessaire.
# =====================================================================

# Se placer a la racine du projet (dossier parent de mongo\)
Set-Location (Split-Path -Parent $PSScriptRoot)

Write-Host "1/4 Demarrage des conteneurs Docker..."
docker compose up -d

Write-Host "2/4 Attente de MongoDB..."
$pret = $false
for ($i = 0; $i -lt 30; $i++) {
    $r = docker compose exec -T mongo mongosh --quiet --eval "db.runCommand({ping:1}).ok" 2>$null
    if ("$r" -match "1") { $pret = $true; break }
    Start-Sleep -Seconds 2
}
if (-not $pret) {
    Write-Host "MongoDB ne repond pas. Verifiez Docker Desktop puis relancez."
    exit 1
}

Write-Host "3/4 Import des donnees (dossier data\)..."
docker compose exec -T mongo mongoimport --db covoit --collection users    --type csv --headerline --drop --file /data/import/users.csv
docker compose exec -T mongo mongoimport --db covoit --collection trips    --jsonArray --drop --file /data/import/trips.json
docker compose exec -T mongo mongoimport --db covoit --collection bookings --type csv --headerline --drop --file /data/import/bookings.csv
docker compose exec -T mongo mongoimport --db covoit --collection reviews  --type csv --headerline --drop --file /data/import/reviews.csv

Write-Host "4/4 Dates, index et requetes..."
docker compose cp mongo/requetes_mongo.js mongo:/tmp/requetes_mongo.js
docker compose exec -T mongo mongosh covoit /tmp/requetes_mongo.js

Write-Host "Termine."
