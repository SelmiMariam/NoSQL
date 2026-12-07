# =====================================================================
# Projet NoSQL - Covoiturage etudiant
# Chargement automatique de Neo4j
# =====================================================================

$ErrorActionPreference = "Stop"

# Se placer a la racine du projet
Set-Location (Split-Path -Parent $PSScriptRoot)

# Configuration locale
$Neo4jUser = "neo4j"
$Neo4jPassword = $env:NEO4J_PASSWORD

if (-not $Neo4jPassword) {
    $Neo4jPassword = "password123"
}

# 1. Demarrage de Neo4j

Write-Host "1/5 Demarrage de Neo4j..."

docker compose up -d neo4j

if ($LASTEXITCODE -ne 0) {
    throw "Erreur de demarrage de Neo4j."
}

# 2. Attente de Neo4j

Write-Host "2/5 Attente de Neo4j..."

$pret = $false

for ($i = 0; $i -lt 60; $i++) {

    docker compose exec -T neo4j cypher-shell `
        -u $Neo4jUser `
        -p $Neo4jPassword `
        -d neo4j "RETURN 1;" 2>$null | Out-Null

    if ($LASTEXITCODE -eq 0) {
        $pret = $true
        break
    }

    Start-Sleep -Seconds 2
}

if (-not $pret) {
    throw "Neo4j ne repond pas."
}

# 3. Conversion des trajets

Write-Host "3/5 Conversion des trajets JSON en CSV..."

python neo4j/convert_trips.py

if ($LASTEXITCODE -ne 0) {
    throw "Erreur de conversion des trajets."
}

# 4. Creation des contraintes

Write-Host "4/5 Creation des contraintes..."

Get-Content neo4j/contraintes.cypher -Raw |
    docker compose exec -T neo4j cypher-shell `
        -u $Neo4jUser `
        -p $Neo4jPassword `
        -d neo4j

if ($LASTEXITCODE -ne 0) {
    throw "Erreur de creation des contraintes."
}

# 5. Importation des donnees

Write-Host "5/5 Importation des donnees Neo4j..."

Get-Content neo4j/import_neo4j.cypher -Raw |
    docker compose exec -T neo4j cypher-shell `
        -u $Neo4jUser `
        -p $Neo4jPassword `
        -d neo4j

if ($LASTEXITCODE -ne 0) {
    throw "Erreur pendant l'importation."
}

# Verification des noeuds

Write-Host "Verification des noeuds..."

docker compose exec -T neo4j cypher-shell `
    -u $Neo4jUser `
    -p $Neo4jPassword `
    -d neo4j `
    "MATCH (n) RETURN labels(n) AS type, count(n) AS nombre;"

if ($LASTEXITCODE -ne 0) {
    throw "Erreur de verification des noeuds."
}

# Verification des relations

Write-Host "Verification des relations..."

docker compose exec -T neo4j cypher-shell `
    -u $Neo4jUser `
    -p $Neo4jPassword `
    -d neo4j `
    "MATCH ()-[r]->() RETURN type(r) AS relation, count(r) AS nombre;"

if ($LASTEXITCODE -ne 0) {
    throw "Erreur de verification des relations."
}

Write-Host "Importation Neo4j terminee." -ForegroundColor Green
