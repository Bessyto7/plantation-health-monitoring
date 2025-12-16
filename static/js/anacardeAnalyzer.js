/**
 * Module d'analyse des parcelles d'anacarde
 * Ce module gère l'analyse des parcelles d'anacarde et l'affichage des résultats
 */

// Fonction principale pour analyser une parcelle
async function analyzeAnacardeParcel(parcelId) {
    console.log(`Début de l'analyse pour la parcelle d'anacarde ${parcelId}`);
    
    // Afficher le spinner de chargement
    showLoader(true);
    
    try {
        // Appel à l'API d'analyse
        const response = await fetch(`/api/anacarde/parcels/${parcelId}/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            }
        });
        
        // Conversion de la réponse en JSON
        const data = await response.json();
        console.log('Réponse du serveur:', data);
        
        // Traiter les résultats
        processAnalysisResults(data);
        
        return data;
    } catch (error) {
        console.error('Erreur lors de l\'analyse de la parcelle:', error);
        alert('Erreur lors de l\'analyse. Veuillez réessayer.');
    } finally {
        // Cacher le spinner quoi qu'il arrive
        showLoader(false);
    }
}

// Afficher ou cacher le spinner de chargement
function showLoader(show) {
    const loader = document.getElementById('analysis-loader');
    if (loader) {
        loader.style.display = show ? 'block' : 'none';
    }
}

// Traiter les résultats de l'analyse
function processAnalysisResults(response) {
    // Vérifier si l'analyse a réussi
    if (!response) {
        console.error('Réponse d\'analyse vide ou nulle');
        alert('Erreur lors de l\'analyse. Veuillez réessayer.');
        return;
    }
    
    console.log('Traitement des résultats d\'analyse:', response);
    
    // Déterminer la structure de la réponse
    let analysisData;
    if (response.status === 'success' && response.analysis) {
        // Structure avec wrapper
        analysisData = response.analysis;
        console.log('Utilisation des données depuis response.analysis');
    } else {
        // La réponse est directement les données d'analyse
        analysisData = response;
        console.log('Utilisation directe des données de réponse');
    }
    
    // Mise à jour des indicateurs NDVI et NDWI
    updateVegetationIndicators(analysisData);
    
    // Mise à jour des graphiques de végétation
    updateVegetationCharts(analysisData);
    
    // Mise à jour des données météo
    updateWeatherData(analysisData);
    
    // Mise à jour des indicateurs de risque
    updateRiskIndicators(analysisData);
    
    // Affichage des images satellites
    updateSatelliteImages(analysisData);
    
    // Activation de l'onglet "Vue générale"
    activateOverviewTab();
    
    // Indication de nouvelle analyse dans les onglets
    markTabsWithNewContent();
    
    console.log('Traitement des résultats d\'analyse terminé');
}

// Mise à jour des indicateurs de végétation
function updateVegetationIndicators(data) {
    console.log('Mise à jour des indicateurs de végétation avec:', data);
    
    // Extraire les valeurs NDVI et NDWI avec prise en compte de toutes les structures possibles
    let ndviValue = null;
    if (data.ndvi_mean !== undefined) {
        ndviValue = data.ndvi_mean;
    } else if (data.ndvi) {
        ndviValue = typeof data.ndvi === 'object' ? data.ndvi.mean : data.ndvi;
    }
    
    let ndwiValue = null;
    if (data.ndwi_mean !== undefined) {
        ndwiValue = data.ndwi_mean;
    } else if (data.ndwi) {
        ndwiValue = typeof data.ndwi === 'object' ? data.ndwi.mean : data.ndwi;
    }
    
    // Mise à jour des éléments dans le DOM
    updateElementValue('ndvi-value', ndviValue ? ndviValue.toFixed(2) : '-');
    updateElementValue('ndwi-value', ndwiValue ? ndwiValue.toFixed(2) : '-');
    
    // Détermination de l'état de santé
    let healthStatus = 'Bon';
    if (ndviValue && ndwiValue) {
        if (ndviValue < 0.3 || ndwiValue < -0.6) {
            healthStatus = 'Critique';
        } else if (ndviValue < 0.5 || ndwiValue < -0.4) {
            healthStatus = 'Attention';
        }
    }
    
    // Mise à jour de l'indicateur de santé
    updateElementValue('health-status', data.health_status || healthStatus);
}

// Mise à jour des graphiques de végétation
function updateVegetationCharts(data) {
    if (typeof createVegetationIndicesChart === 'function') {
        // Préparation des données pour le graphique - sans valeurs par défaut
        const vegetationData = {
            ndvi: { mean: data.ndvi_mean || (data.ndvi ? (typeof data.ndvi === 'object' ? data.ndvi.mean : data.ndvi) : null) },
            ndwi: { mean: data.ndwi_mean || (data.ndwi ? (typeof data.ndwi === 'object' ? data.ndwi.mean : data.ndwi) : null) },
            time_series: []
        };
        
        // N'appeler la fonction que si les données sont valides
        if (vegetationData.ndvi.mean !== null || vegetationData.ndwi.mean !== null) {
            createVegetationIndicesChart(vegetationData);
        }
    }
}

// Mise à jour des données météo
function updateWeatherData(data) {
    if (typeof updateWeatherSection === 'function' && data.weather_data) {
        // Utiliser les données météo réelles si disponibles
        updateWeatherSection(data.weather_data);
    } else if (typeof updateWeatherSection === 'function' && data.weather) {
        // Alternative si structure différente
        updateWeatherSection(data.weather);
    } else {
        console.log('Données météo non disponibles ou format non reconnu');
    }
}

// Mise à jour des indicateurs de risque
function updateRiskIndicators(data) {
    console.log('Données reçues pour mise à jour des indicateurs:', data);
    
    // Extraire les vraies données de risque d'anthracnose directement du serveur
    const anthracnoseRisk = {};
    
    // Identifier le risque d'anthracnose en cherchant dans toutes les structures possibles
    if (data.anthracnose_risk) {
        console.log('Données de risque trouvées dans data.anthracnose_risk:', data.anthracnose_risk);
        // Structure des données d'API renvoyées par le serveur
        anthracnoseRisk.risk_percentage = data.anthracnose_risk.risk_percentage;
        anthracnoseRisk.risk_level = data.anthracnose_risk.risk_level;
        anthracnoseRisk.details = `Niveau de risque d'anthracnose: ${data.anthracnose_risk.risk_level}`;
        
        // Actualiser aussi l'élément dans le DOM directement
        const riskElement = document.querySelector('.info-card:nth-child(3) .card-value');
        if (riskElement) {
            riskElement.textContent = `${anthracnoseRisk.risk_percentage}%`;
            console.log('Risque d\'anthracnose mis à jour avec la valeur réelle:', anthracnoseRisk.risk_percentage + '%');
        }
    } else {
        console.log('Recherche de données de risque dans d\'autres structures');
        // CORRECTION: Pas de valeurs par défaut fictives
        // Chercher dans d'autres structures possibles
        if (data.anthracnose_risk_percentage !== undefined && data.anthracnose_risk_percentage !== null) {
            anthracnoseRisk.risk_percentage = data.anthracnose_risk_percentage;
            anthracnoseRisk.risk_level = data.anthracnose_risk_level || 'INCONNU';
            anthracnoseRisk.details = `Niveau de risque d'anthracnose: ${data.anthracnose_risk_level || 'Inconnu'}`;
        } else {
            // Pas de données disponibles
            anthracnoseRisk.risk_percentage = null;
            anthracnoseRisk.risk_level = 'INCONNU';
            anthracnoseRisk.details = 'Données non disponibles - lancez une analyse';
        }
    }
    
    // Extraire les vraies données de santé - CORRECTION: Pas de valeurs par défaut fictives
    const healthRisk = {
        health_percentage: (data.health_score !== undefined && data.health_score !== null) ? data.health_score : null,
        health_level: data.health_status || 'unknown',
        details: data.health_score !== null ? `État de santé général: ${data.health_status || 'Bon'}` : 'Données non disponibles'
    };
    
    // Mise à jour des cartes d'information de la vue générale
    updateInfoCards(data);
    
    // Mise à jour des jauges
    if (typeof updateAnthracnoseGauge === 'function') {
        updateAnthracnoseGauge(anthracnoseRisk);
    }
    
    if (typeof updateHealthGauge === 'function') {
        updateHealthGauge(healthRisk);
    }
    
    // Mise à jour de la liste des facteurs de risque
    updateRiskFactorsList();
}

// Mise à jour de la liste des facteurs de risque
function updateRiskFactorsList() {
    const risksList = document.getElementById('risks-list');
    if (risksList) {
        risksList.innerHTML = '<li class="no-risk">Aucun facteur de risque détecté</li>';
    }
}

// Mise à jour des cartes d'information dans la vue générale
// UTILISER LES VALEURS CALCULÉES DE LA BD: croissance_estimee, sante_globale, risque_anthracnose
function updateInfoCards(data) {
    console.log('Mise à jour des cartes d\'information avec:', data);
    
    // Mise à jour de la carte de croissance estimée (première carte)
    const growthCard = document.querySelector('.info-card:nth-child(1) .card-value');
    if (growthCard) {
        let growthValue = null;
        let growthLevel = '';
        let growthColor = '#4CAF50';
        
        // PRIORITÉ 1: Utiliser croissance_estimee de la BD
        if (data.croissance_estimee !== undefined && data.croissance_estimee !== null) {
            growthValue = data.croissance_estimee;
            console.log('Croissance depuis croissance_estimee:', growthValue);
        } 
        // PRIORITÉ 2: Chercher dans vegetation_data
        else if (data.vegetation_data && data.vegetation_data.croissance_estimee !== undefined) {
            growthValue = data.vegetation_data.croissance_estimee;
            console.log('Croissance depuis vegetation_data.croissance_estimee:', growthValue);
        }
        
        if (growthValue !== null) {
            growthValue = Math.round(growthValue);
            // Déterminer le niveau
            if (growthValue >= 70) {
                growthLevel = 'Bon';
                growthColor = '#4CAF50';
            } else if (growthValue >= 50) {
                growthLevel = 'Modéré';
                growthColor = '#FF9800';
            } else {
                growthLevel = 'Faible';
                growthColor = '#F44336';
            }
            growthCard.textContent = `${growthLevel} (${growthValue}%)`;
            growthCard.style.color = growthColor;
            console.log('Croissance estimée mise à jour avec:', growthLevel + ' (' + growthValue + '%)');
        } else {
            growthCard.textContent = '--';
            console.log('Croissance estimée: données non disponibles');
        }
    }
    
    // Mise à jour de la carte de santé globale (deuxième carte)
    const healthCard = document.querySelector('.info-card:nth-child(2) .card-value');
    if (healthCard) {
        let healthValue = null;
        
        // PRIORITÉ 1: Utiliser sante_globale de la BD
        if (data.sante_globale !== undefined && data.sante_globale !== null) {
            healthValue = data.sante_globale;
            console.log('Santé depuis sante_globale:', healthValue);
        }
        // PRIORITÉ 2: Chercher dans vegetation_data
        else if (data.vegetation_data && data.vegetation_data.sante_globale !== undefined) {
            healthValue = data.vegetation_data.sante_globale;
            console.log('Santé depuis vegetation_data.sante_globale:', healthValue);
        }
        
        if (healthValue !== null) {
            healthValue = Math.round(healthValue);
            healthCard.textContent = `${healthValue}%`;
            healthCard.style.color = healthValue >= 60 ? '#4CAF50' : (healthValue >= 40 ? '#FF9800' : '#F44336');
            console.log('Santé globale mise à jour avec:', healthValue + '%');
        } else {
            healthCard.textContent = '--';
            console.log('Santé globale: données non disponibles');
        }
    }
    
    // Mise à jour de la carte de risque d'anthracnose (troisième carte)
    const riskCard = document.querySelector('.info-card:nth-child(3) .card-value');
    if (riskCard) {
        let riskValue = null;
        let riskLevel = '';
        let riskColor = '#4CAF50';
        
        // PRIORITÉ 1: Utiliser risque_anthracnose de la BD
        if (data.risque_anthracnose !== undefined && data.risque_anthracnose !== null) {
            riskValue = data.risque_anthracnose;
            console.log('Risque depuis risque_anthracnose:', riskValue);
        }
        // PRIORITÉ 2: Chercher dans risk_data
        else if (data.risk_data && data.risk_data.anthracnose_risk && data.risk_data.anthracnose_risk.risk_percentage !== undefined) {
            riskValue = data.risk_data.anthracnose_risk.risk_percentage;
            console.log('Risque depuis risk_data.anthracnose_risk.risk_percentage:', riskValue);
        }
        
        if (riskValue !== null) {
            riskValue = Math.round(riskValue);
            // Déterminer le niveau
            if (riskValue >= 60) {
                riskLevel = 'Élevé';
                riskColor = '#F44336';
            } else if (riskValue >= 35) {
                riskLevel = 'Moyen';
                riskColor = '#FF9800';
            } else {
                riskLevel = 'Faible';
                riskColor = '#4CAF50';
            }
            riskCard.textContent = `${riskLevel} (${riskValue}%)`;
            riskCard.style.color = riskColor;
            console.log('Risque d\'anthracnose mis à jour avec:', riskLevel + ' (' + riskValue + '%)');
        } else {
            riskCard.textContent = '--';
            console.log('Risque d\'anthracnose: données non disponibles');
        }
    }
}

// Mise à jour des images satellites
function updateSatelliteImages(data) {
    if (typeof displaySatelliteImages === 'function') {
        // Préparation des données d'images
        const imageData = {
            satellite_images: data.satellite_images || {
                rgb: '',
                ndvi: ''
            }
        };
        
        displaySatelliteImages(imageData);
    }
}

// Activation de l'onglet "Vue générale"
function activateOverviewTab() {
    const overviewTab = document.getElementById('tab-overview-link');
    if (overviewTab && typeof showTab === 'function') {
        showTab('overview');
    }
}

// Indication de nouvelle analyse dans les onglets
function markTabsWithNewContent() {
    if (typeof markTabWithNewContent === 'function') {
        markTabWithNewContent('weather');
        markTabWithNewContent('vegetation');
        markTabWithNewContent('risks');
    }
}

// Utilitaire pour mettre à jour un élément DOM de manière sécurisée
function updateElementValue(id, value, property = 'textContent') {
    const element = document.getElementById(id);
    if (element) {
        if (property === 'textContent') {
            element.textContent = value;
        } else if (property === 'className') {
            element.className = value;
        } else if (property === 'innerHTML') {
            element.innerHTML = value;
        }
        return true;
    } else {
        console.warn(`Élément ${id} non trouvé dans le DOM`);
        return false;
    }
}
