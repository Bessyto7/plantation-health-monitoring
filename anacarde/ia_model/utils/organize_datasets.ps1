# Script pour organiser le dataset d'images d'anacardier new-aug-data
# Utilise des liens symboliques pour économiser de l'espace disque

# Chemin source vers le dataset
$sourceDataset = "D:\Downloads\new-aug-data"

# Chemin cible pour la structure organisée
$targetDir = "D:\bessy\mass_hackathon\modele\anacarde\ia_model\data\raw"

# Créer les dossiers cibles s'ils n'existent pas
$healthyDir = Join-Path $targetDir "healthy"
$diseaseDir = Join-Path $targetDir "anthracnose"

New-Item -ItemType Directory -Force -Path $healthyDir | Out-Null
New-Item -ItemType Directory -Force -Path $diseaseDir | Out-Null

Write-Host "Dossiers cibles créés:"
Write-Host "- $healthyDir"
Write-Host "- $diseaseDir"
Write-Host ""

# ---------------------------
# Traiter le dataset new-aug-data (déjà bien organisé)
# ---------------------------
Write-Host "Traitement de new-aug-data..." -ForegroundColor Cyan

# Sous-dossiers training et testing distincts pour éviter les conflits de noms
$healthyTrainDir = Join-Path $healthyDir "training"
$diseaseTrainDir = Join-Path $diseaseDir "training"
$healthyTestDir = Join-Path $healthyDir "testing"
$diseaseTestDir = Join-Path $diseaseDir "testing"

New-Item -ItemType Directory -Force -Path $healthyTrainDir | Out-Null
New-Item -ItemType Directory -Force -Path $diseaseTrainDir | Out-Null
New-Item -ItemType Directory -Force -Path $healthyTestDir | Out-Null
New-Item -ItemType Directory -Force -Path $diseaseTestDir | Out-Null

# Parcourir les fichiers d'images saines d'entraînement
$srcHealthyTrainDir = Join-Path $sourceDataset "new cashew data\training\healthy"
if (Test-Path $srcHealthyTrainDir) {
    $healthyTrainFiles = Get-ChildItem -Path $srcHealthyTrainDir -File -Filter "*.jpg" -Recurse
    Write-Host "Création de liens pour $($healthyTrainFiles.Count) images saines d'entraînement..."
    
    foreach ($file in $healthyTrainFiles) {
        $targetPath = Join-Path $healthyTrainDir $file.Name
        New-Item -ItemType SymbolicLink -Path $targetPath -Target $file.FullName -Force | Out-Null
    }
} else {
    Write-Host "Répertoire $srcHealthyTrainDir non trouvé" -ForegroundColor Yellow
}

# Parcourir les fichiers d'images d'anthracnose d'entraînement
$srcDiseaseTrainDir = Join-Path $sourceDataset "new cashew data\training\anthracnose"
if (Test-Path $srcDiseaseTrainDir) {
    $diseaseTrainFiles = Get-ChildItem -Path $srcDiseaseTrainDir -File -Filter "*.jpg" -Recurse
    Write-Host "Création de liens pour $($diseaseTrainFiles.Count) images d'anthracnose d'entraînement..."
    
    foreach ($file in $diseaseTrainFiles) {
        $targetPath = Join-Path $diseaseTrainDir $file.Name
        New-Item -ItemType SymbolicLink -Path $targetPath -Target $file.FullName -Force | Out-Null
    }
} else {
    Write-Host "Répertoire $srcDiseaseTrainDir non trouvé" -ForegroundColor Yellow
}

# Parcourir les fichiers d'images saines de test
$srcHealthyTestDir = Join-Path $sourceDataset "new cashew data\testing\healthy"
if (Test-Path $srcHealthyTestDir) {
    $healthyTestFiles = Get-ChildItem -Path $srcHealthyTestDir -File -Filter "*.jpg" -Recurse
    Write-Host "Création de liens pour $($healthyTestFiles.Count) images saines de test..."
    
    foreach ($file in $healthyTestFiles) {
        $targetPath = Join-Path $healthyTestDir $file.Name
        New-Item -ItemType SymbolicLink -Path $targetPath -Target $file.FullName -Force | Out-Null
    }
} else {
    Write-Host "Répertoire $srcHealthyTestDir non trouvé" -ForegroundColor Yellow
}

# Parcourir les fichiers d'images d'anthracnose de test
$srcDiseaseTestDir = Join-Path $sourceDataset "new cashew data\testing\anthracnose"
if (Test-Path $srcDiseaseTestDir) {
    $diseaseTestFiles = Get-ChildItem -Path $srcDiseaseTestDir -File -Filter "*.jpg" -Recurse
    Write-Host "Création de liens pour $($diseaseTestFiles.Count) images d'anthracnose de test..."
    
    foreach ($file in $diseaseTestFiles) {
        $targetPath = Join-Path $diseaseTestDir $file.Name
        New-Item -ItemType SymbolicLink -Path $targetPath -Target $file.FullName -Force | Out-Null
    }
} else {
    Write-Host "Répertoire $srcDiseaseTestDir non trouvé" -ForegroundColor Yellow
}

# Statistiques finales
$totalHealthyTrain = (Get-ChildItem -Path $healthyTrainDir -File -Recurse).Count
$totalDiseaseTrain = (Get-ChildItem -Path $diseaseTrainDir -File -Recurse).Count
$totalHealthyTest = (Get-ChildItem -Path $healthyTestDir -File -Recurse).Count
$totalDiseaseTest = (Get-ChildItem -Path $diseaseTestDir -File -Recurse).Count

Write-Host ""
Write-Host "Organisation terminée!" -ForegroundColor Green
Write-Host "Total d'images organisées:" -ForegroundColor Green
Write-Host "- Entraînement: $totalHealthyTrain images saines et $totalDiseaseTrain images d'anthracnose" -ForegroundColor Green
Write-Host "- Test: $totalHealthyTest images saines et $totalDiseaseTest images d'anthracnose" -ForegroundColor Green
Write-Host ""
Write-Host "Les liens symboliques ont été créés avec succès. Ces liens pointent vers les fichiers originaux," -ForegroundColor Green
Write-Host "ce qui économise de l'espace disque tout en permettant à notre modèle d'accéder aux données." -ForegroundColor Green
