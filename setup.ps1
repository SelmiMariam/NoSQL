# Projet NoSQL - Covoiturage etudiant
# -Reimport : recharge les donnees de demonstration (Mongo/Cassandra remplaces).
# Sans -Reimport : verifie les bases existantes et reconstruit le cache Redis.
param([switch]$Reimport, [switch]$LaunchDashboard)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Check-Exit([string]$Etape) {
    if ($LASTEXITCODE -ne 0) { throw "Echec : $Etape (code $LASTEXITCODE)" }
}
function Run-Import([string]$Fichier) {
    & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $Fichier
    Check-Exit $Fichier
}
function Wait-Database([string]$Service, [string[]]$Arguments) {
    for ($i = 0; $i -lt 60; $i++) {
        # Les erreurs de connexion sont normales pendant le demarrage.
        $ancien = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            & docker compose exec -T $Service @Arguments 2>$null | Out-Null
            $code = $LASTEXITCODE
        } finally { $ErrorActionPreference = $ancien }
        if ($code -eq 0) { return }
        Start-Sleep -Seconds 3
    }
    throw "$Service ne repond pas."
}

foreach ($f in @('dashboard/requirements.txt','mongo/import_mongo.ps1','neo4j/import_neo4j.ps1','cassandra/import_cassandra.ps1','redis/classement.py','redis/requirements.txt')) {
    if (-not (Test-Path $f -PathType Leaf)) { throw "Fichier manquant : $f" }
}
if ($Reimport) {
    Write-Warning 'MongoDB et Cassandra seront reinitialises. Les modifications locales de ces bases seront perdues. Neo4j fusionne les donnees existantes.'
}
Write-Host '1/6 Installation des dependances...'
python -m pip install -r dashboard/requirements.txt -r redis/requirements.txt
Check-Exit 'Installation Python'
Write-Host '2/6 Demarrage des quatre SGBD...'
docker compose up -d
Check-Exit 'Docker Compose'
$pass = $env:NEO4J_PASSWORD
if (-not $pass) { $pass = 'password123' }
Wait-Database 'mongo' @('mongosh','--quiet','--eval','db.adminCommand({ping:1}).ok')
Wait-Database 'neo4j' @('cypher-shell','-u','neo4j','-p',$pass,'RETURN 1;')
Wait-Database 'cassandra' @('cqlsh','-e','DESCRIBE KEYSPACES;')
Wait-Database 'redis' @('redis-cli','ping')

Write-Host '3/6 MongoDB...'
if ($Reimport) { Run-Import 'mongo/import_mongo.ps1' }
# Le script Mongo existant ne controle pas chaque code retour : verifier les donnees.
$mongoCheck = @'
const counts = {users:db.users.countDocuments(),trips:db.trips.countDocuments(),bookings:db.bookings.countDocuments(),reviews:db.reviews.countDocuments()}; printjson(counts); if(counts.users<500 || counts.trips<2000 || counts.bookings<4981 || counts.reviews<2044 || db.reviews.countDocuments({rating:{$type:'number'}})!==counts.reviews) quit(1);
'@
docker compose exec -T mongo mongosh covoit --quiet --eval $mongoCheck
Check-Exit 'Verification MongoDB (donnees manquantes ou notes non numeriques)'

Write-Host '4/6 Neo4j...'
if ($Reimport) { Run-Import 'neo4j/import_neo4j.ps1' }
# Verification avec le pilote deja utilise par le dashboard.
@'
import os
from neo4j import GraphDatabase
with GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', os.getenv('NEO4J_PASSWORD') or 'password123')) as driver:
    with driver.session(database='neo4j') as session:
        for label, minimum in [('User',500),('Trip',2000),('City',8)]:
            n=session.run(f'MATCH (n:{label}) RETURN count(n) AS n').single()['n']
            print(label,n)
            if n<minimum: raise RuntimeError(f'{label}: donnees manquantes')
        for rel, minimum in [('DRIVES',2000),('FROM',2000),('TO',2000),('BOOKED',4981),('RATED',2044)]:
            n=session.run(f'MATCH ()-[r:{rel}]->() RETURN count(r) AS n').single()['n']
            print(rel,n)
            if n<minimum: raise RuntimeError(f'{rel}: donnees manquantes')
'@ | python -
Check-Exit 'Verification Neo4j'

Write-Host '5/6 Cassandra...'
if ($Reimport) { Run-Import 'cassandra/import_cassandra.ps1' }
$attendu = [ordered]@{events_by_hour=50000;events_by_type_hour=50000;bookings_by_trip=4981;reviews_by_driver=2044}
foreach ($table in $attendu.Keys) {
    $resultat = docker compose exec -T cassandra cqlsh -k covoiturage -e "SELECT COUNT(*) FROM $table;"
    Check-Exit "Lecture Cassandra : $table"
    $lignes = @($resultat | Where-Object { $_ -match '^\s*\d+\s*$' })
    if ($lignes.Count -ne 1) { throw "Compteur illisible : $table" }
    $nombre = [int]($lignes[0].Trim())
    Write-Host "${table}: $nombre"
    if ($nombre -lt $attendu[$table] -or ($Reimport -and $nombre -ne $attendu[$table])) { throw "Nombre inattendu : $table" }
}

Write-Host '6/6 Redis - reconstruction depuis MongoDB...'
python redis/classement.py charger
Check-Exit 'Chargement Redis'
python redis/classement.py verifier
Check-Exit 'Coherence Redis/MongoDB'
Write-Host 'Les quatre SGBD ont passe les controles.' -ForegroundColor Green
if ($LaunchDashboard) {
    python -m streamlit run dashboard/app.py
    Check-Exit 'Streamlit'
} else {
    Write-Host 'Dashboard : python -m streamlit run dashboard/app.py'
}
