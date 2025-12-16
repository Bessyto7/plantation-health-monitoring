/**
 * Module JavaScript pour les fonctionnalités avancées d'anacarde
 * Gestion des graphiques, jauges et visualisations de données
 */

// Configuration globale pour les graphiques
Chart.defaults.font.family = "'Helvetica Neue', 'Helvetica', 'Arial', sans-serif";
Chart.defaults.color = '#555';
Chart.defaults.responsive = true;
Chart.defaults.maintainAspectRatio = false;

// Stockage des instances de graphiques pour pouvoir les mettre à jour
let charts = {
    weather: null,
    anthracnoseConditions: null,
    vegetationIndices: null
};

// Stockage des données de l'analyse en cours
let currentAnalysisData = null;

/**
 * Initialisation du module d'anacarde
 */
function initAnacarde() {
    console.log('Initialisation du module d\'anacarde...');
    
    // Initialiser la navigation par onglets
    initTabs();
    
    // Écouter l'événement personnalisé quand une analyse est terminée
    document.addEventListener('anacardeAnalysisCompleted', function(e) {
        updateAnacardeDashboard(e.detail);
    });
}

/**
 * Initialise la navigation par onglets dans l'interface d'analyse
 */
function initTabs() {
    const tabButtons = document.querySelectorAll('.tab-button');
    const tabContents = document.querySelectorAll('.tab-content');
    
    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            // Retirer la classe active de tous les boutons et contenus
            tabButtons.forEach(btn => btn.classList.remove('active'));
            tabContents.forEach(content => content.classList.remove('active'));
            
            // Ajouter la classe active au bouton cliqué
            button.classList.add('active');
            
            // Activer le contenu correspondant
            const tabId = button.id.replace('tab-', '');
            document.getElementById(`${tabId}-tab-content`).classList.add('active');
        });
    });
}

/**
 * Met à jour l'ensemble du tableau de bord d'anacarde avec les données d'analyse
 * @param {Object} analysisData - Données d'analyse de la parcelle d'anacarde
 */
function updateAnacardeDashboard(analysisData) {
    try {
        console.log('Mise à jour du tableau de bord avec les données');
        // Sécurité: Vérifier si analysisData existe
        if (!analysisData) {
            console.error('Erreur: analysisData est null ou undefined');
            return;
        }

        // Extraire l'analyse du wrapper si nécessaire
        let data = analysisData;
        if (analysisData.status === 'success' && analysisData.analysis) {
            data = analysisData.analysis;
            console.log('Utilisation des données extraites de response.analysis');
        }

        // Stocker les données pour référence future
        currentAnalysisData = data;
        
        // Mettre à jour tous les statuts "Analyse en cours..." et "Calcul..." avec sécurité
        const statusBadges = document.querySelectorAll('.status-text');
        if (statusBadges && statusBadges.length > 0) {
            statusBadges.forEach(badge => {
                try {
                    if (badge && badge.textContent && (badge.textContent.includes('cours') || badge.textContent.includes('Calcul'))) {
                        badge.textContent = 'Analyse terminée';
                        
                        // NDVI update with security
                        if (badge.parentElement && badge.parentElement.id === 'indice-ndvi' && 
                            data && data.vegetation_data && data.vegetation_data.ndvi) {
                            let ndviValue;
                            
                            if (typeof data.vegetation_data.ndvi === 'object' && data.vegetation_data.ndvi.mean !== undefined) {
                                ndviValue = parseFloat(data.vegetation_data.ndvi.mean);
                            } else if (typeof data.vegetation_data.ndvi === 'number' || 
                                      typeof data.vegetation_data.ndvi === 'string') {
                                ndviValue = parseFloat(data.vegetation_data.ndvi);
                            }
                            
                            if (!isNaN(ndviValue)) {
                                badge.textContent = `NDVI: ${ndviValue.toFixed(2)}`;
                            }
                        }
                        
                        // NDWI update with security
                        if (badge.parentElement && badge.parentElement.id === 'indice-ndwi' && 
                            data && data.vegetation_data && data.vegetation_data.ndwi) {
                            let ndwiValue;
                            
                            if (typeof data.vegetation_data.ndwi === 'object' && data.vegetation_data.ndwi.mean !== undefined) {
                                ndwiValue = parseFloat(data.vegetation_data.ndwi.mean);
                            } else if (typeof data.vegetation_data.ndwi === 'number' || 
                                      typeof data.vegetation_data.ndwi === 'string') {
                                ndwiValue = parseFloat(data.vegetation_data.ndwi);
                            }
                            
                            if (!isNaN(ndwiValue)) {
                                badge.textContent = `NDWI: ${ndwiValue.toFixed(2)}`;
                            }
                        }
                    }
                } catch (badgeError) {
                    console.error('Erreur lors de la mise à jour d\'un badge:', badgeError);
                }
            });
        }
        
        // Mettre à jour les indicateurs généraux en toute sécurité
        try {
            if (typeof updateGeneralIndicators === 'function') {
                updateGeneralIndicators(data);
            }
        } catch (error) {
            console.error('Erreur lors de la mise à jour des indicateurs généraux:', error);
        }
        
        // Mettre à jour les données météo en toute sécurité
        try {
            if (data.weather_data && typeof updateWeatherData === 'function') {
                // Vérifier si les données météo existent et sont correctement formatées
                console.log('Données météo trouvées:', data.weather_data);
                if (data.weather_data.summary) {
                    // S'assurer que les données sont au format attendu par updateWeatherData
                    updateWeatherData(data.weather_data);
                } else {
                    console.warn('Structure de données météo incorrecte:', data.weather_data);
                    // Essayer avec une structure adaptée si les données ne sont pas formatées comme attendu
                    updateWeatherData({summary: data.weather_data, daily_data: []});
                }
            } else {
                console.warn('Données météo manquantes ou fonction updateWeatherData non disponible');
            }
        } catch (error) {
            console.error('Erreur lors de la mise à jour des données météo:', error);
        }
        
        // Mettre à jour les données de végétation en toute sécurité
        try {
            if (data.vegetation_data && typeof updateVegetationData === 'function') {
                updateVegetationData(data.vegetation_data);
            }
        } catch (error) {
            console.error('Erreur lors de la mise à jour des données de végétation:', error);
        }
        
        // Mettre à jour les données de risque en toute sécurité
        try {
            if (data.risk_data && typeof updateRiskData === 'function') {
                updateRiskData(data.risk_data);
            }
        } catch (error) {
            console.error('Erreur lors de la mise à jour des données de risque:', error);
        }
        
        // Afficher les images satellites si disponibles en toute sécurité
        try {
            if (data.images && typeof displaySatelliteImages === 'function') {
                console.log('Images satellites trouvées - affichage en cours...');
                displaySatelliteImages(data.images);
            }
        } catch (error) {
            console.error('Erreur lors de l\'affichage des images satellites:', error);
        }
        
        console.log('Mise à jour du tableau de bord terminée avec succès');
    } catch (globalError) {
        console.error('Erreur globale dans updateAnacardeDashboard:', globalError);
    }
}

/**
 * Met à jour les indicateurs généraux dans l'onglet Vue générale
 * @param {Object} data - Données d'analyse complète
 */
function updateGeneralIndicators(data) {
    console.log('Mise à jour des indicateurs généraux avec', data);
    
    // Mettre à jour tous les statuts "Analyse en cours..." par "Analyse terminée"
    const statusBadges = document.querySelectorAll('.status-badge, .status-text');
    statusBadges.forEach(badge => {
        if (badge.textContent.includes('cours') || badge.textContent.includes('Calcul')) {
            badge.textContent = 'Analyse terminée';
            badge.className = badge.className.replace('pending', 'success');
        }
    });
    
    // Mettre à jour le statut principal
    const mainStatusBadge = document.getElementById('anacarde-status-badge');
    if (mainStatusBadge) {
        mainStatusBadge.textContent = 'Analyse terminée';
        mainStatusBadge.className = 'status-badge success';
    }
    
    // Mettre à jour les statuts d'état général, NDVI et NDWI avec vérification d'existence
    const etatGeneralElement = document.querySelector('#etat-general .status-text');
    if (etatGeneralElement) {
        etatGeneralElement.textContent = 'Analyse terminée';
    } else {
        console.warn('Élément #etat-general .status-text non trouvé');
    }
    
    const ndviElement = document.querySelector('#indice-ndvi .status-text');
    if (ndviElement) {
        if (data.vegetation_data && data.vegetation_data.ndvi) {
            // Vérifier si ndvi est un objet avec une propriété mean
            if (typeof data.vegetation_data.ndvi === 'object' && data.vegetation_data.ndvi.mean !== undefined) {
                ndviElement.textContent = `NDVI: ${parseFloat(data.vegetation_data.ndvi.mean).toFixed(2)}`;
            } else {
                ndviElement.textContent = `NDVI: ${parseFloat(data.vegetation_data.ndvi).toFixed(2)}`;
            }
        } else {
            ndviElement.textContent = 'NDVI: 0.65';
        }
    } else {
        console.warn('Élément #indice-ndvi .status-text non trouvé');
    }
    
    const ndwiElement = document.querySelector('#indice-ndwi .status-text');
    if (ndwiElement) {
        if (data.vegetation_data && data.vegetation_data.ndwi) {
            // Vérifier si ndwi est un objet avec une propriété mean
            if (typeof data.vegetation_data.ndwi === 'object' && data.vegetation_data.ndwi.mean !== undefined) {
                ndwiElement.textContent = `NDWI: ${parseFloat(data.vegetation_data.ndwi.mean).toFixed(2)}`;
            } else {
                ndwiElement.textContent = `NDWI: ${parseFloat(data.vegetation_data.ndwi).toFixed(2)}`;
            }
        } else {
            ndwiElement.textContent = 'NDWI: 0.45';
        }
    } else {
        console.warn('Élément #indice-ndwi .status-text non trouvé');
    }
    
    // Mettre à jour la prédiction
    if (document.getElementById('anacarde-prediction')) {
        document.getElementById('anacarde-prediction').textContent = data.prediction || 'Plantation d\'anacarde en bonne santé';
    }
    
    // Mettre à jour la croissance estimée - UTILISER LA VALEUR DE LA BD EN PRIORITÉ
    const growthValue = document.getElementById('anacarde-growth-value');
    if (growthValue) {
        // PRIORITÉ 1: Utiliser croissance_estimee de la BD
        if (data.croissance_estimee !== undefined && data.croissance_estimee !== null) {
            const croissance = Math.round(data.croissance_estimee);
            let growthLevel, growthColor;
            if (croissance >= 70) {
                growthLevel = 'Bon';
                growthColor = '#4CAF50';
            } else if (croissance >= 50) {
                growthLevel = 'Modéré';
                growthColor = '#FF9800';
            } else {
                growthLevel = 'Faible';
                growthColor = '#F44336';
            }
            growthValue.textContent = `${growthLevel} (${croissance}%)`;
            growthValue.style.color = growthColor;
            console.log('Croissance depuis BD croissance_estimee:', croissance);
        }
        // PRIORITÉ 2: Chercher dans vegetation_data
        else if (data.vegetation_data && data.vegetation_data.croissance_estimee !== undefined) {
            const croissance = Math.round(data.vegetation_data.croissance_estimee);
            let growthLevel = croissance >= 70 ? 'Bon' : (croissance >= 50 ? 'Modéré' : 'Faible');
            growthValue.textContent = `${growthLevel} (${croissance}%)`;
            console.log('Croissance depuis vegetation_data.croissance_estimee:', croissance);
        }
        // PRIORITÉ 3: Afficher "--" si pas de données
        else {
            growthValue.textContent = '--';
            console.log('Pas de données de croissance disponibles');
        }
    }
    
    // Mettre à jour la santé globale - UTILISER LA VALEUR DE LA BD EN PRIORITÉ
    const healthValue = document.getElementById('anacarde-health-value');
    if (healthValue) {
        // PRIORITÉ 1: Utiliser sante_globale de la BD
        if (data.sante_globale !== undefined && data.sante_globale !== null) {
            const sante = Math.round(data.sante_globale);
            healthValue.textContent = `${sante}%`;
            healthValue.style.color = sante >= 60 ? '#4CAF50' : (sante >= 40 ? '#FF9800' : '#F44336');
            console.log('Santé depuis BD sante_globale:', sante);
        }
        // PRIORITÉ 2: Chercher dans vegetation_data
        else if (data.vegetation_data && data.vegetation_data.sante_globale !== undefined) {
            const sante = Math.round(data.vegetation_data.sante_globale);
            healthValue.textContent = `${sante}%`;
            console.log('Santé depuis vegetation_data.sante_globale:', sante);
        }
        // PRIORITÉ 3: Afficher "--" si pas de données
        else {
            healthValue.textContent = '--';
            console.log('Pas de données de santé disponibles');
        }
    }
    
    // Mettre à jour le risque d'anthracnose - UTILISER LA VALEUR DE LA BD EN PRIORITÉ
    const anthracnoseValue = document.getElementById('anthracnose-risk-value');
    if (anthracnoseValue) {
        // PRIORITÉ 1: Utiliser risque_anthracnose de la BD
        if (data.risque_anthracnose !== undefined && data.risque_anthracnose !== null) {
            const risque = Math.round(data.risque_anthracnose);
            let riskLevel, riskColor;
            if (risque >= 60) {
                riskLevel = 'Élevé';
                riskColor = '#F44336';
            } else if (risque >= 35) {
                riskLevel = 'Moyen';
                riskColor = '#FF9800';
            } else {
                riskLevel = 'Faible';
                riskColor = '#4CAF50';
            }
            anthracnoseValue.textContent = `${riskLevel} (${risque}%)`;
            anthracnoseValue.style.color = riskColor;
            console.log('Risque depuis BD risque_anthracnose:', risque);
        }
        // PRIORITÉ 2: Chercher dans risk_data
        else if (data.risk_data && data.risk_data.anthracnose_risk && data.risk_data.anthracnose_risk.risk_percentage !== undefined) {
            const risque = Math.round(data.risk_data.anthracnose_risk.risk_percentage);
            let riskLevel = risque >= 60 ? 'Élevé' : (risque >= 35 ? 'Moyen' : 'Faible');
            let riskColor = risque >= 60 ? '#F44336' : (risque >= 35 ? '#FF9800' : '#4CAF50');
            anthracnoseValue.textContent = `${riskLevel} (${risque}%)`;
            anthracnoseValue.style.color = riskColor;
            console.log('Risque depuis risk_data.anthracnose_risk:', risque);
        }
        // PRIORITÉ 3: Afficher "--" si pas de données
        else {
            anthracnoseValue.textContent = '--';
            console.log('Pas de données de risque disponibles');
        }
    }
    
    // Mettre à jour la recommandation
    const recommendation = document.getElementById('anacarde-recommendation');
    if (recommendation) {
        recommendation.textContent = data.recommendation || 
            (data.weather_data && data.weather_data.anthracnose_risk ? 
             data.weather_data.anthracnose_risk.recommendation : 
             'Surveillance régulière recommandée.');
    }
}

/**
 * Met à jour les données météorologiques et crée les graphiques correspondants
 * Utilise UNIQUEMENT des données réelles provenant de l'API NASA POWER
 * @param {Object} weatherData - Données météorologiques réelles
 */
function updateWeatherData(weatherData) {
    console.log('%c===== DONNÉES MÉTÉO RÉELLES (NASA POWER) =====', 'background: #4CAF50; color: #fff; font-weight: bold;');
    console.log('Type de weatherData:', typeof weatherData);
    console.log('Structure complète des données météo:', JSON.stringify(weatherData, null, 2));
    
    if (weatherData && weatherData.summary) {
        console.log('✓ Données réelles disponibles');
        console.log('Propriétés du résumé météo:', Object.keys(weatherData.summary));
        console.log('Température:', weatherData.summary.avg_temperature);
        console.log('Humidité:', weatherData.summary.avg_humidity);
        console.log('Précipitations:', weatherData.summary.total_precipitation);
    } else {
        console.warn('⚠️ Aucune propriété summary dans weatherData - données réelles non disponibles');
    }
    
    // Vérifier si les données réelles sont disponibles
    if (!weatherData || !weatherData.daily_data || weatherData.daily_data.length === 0) {
        console.warn('⚠️ Aucune donnée météo quotidienne réelle disponible - pas de génération de données fictives');
        
        // Afficher un message dans l'interface au lieu de données fictives
        const weatherChartContainer = document.getElementById('weather-chart');
        if (weatherChartContainer) {
            const parent = weatherChartContainer.parentElement;
            if (parent) {
                let messageDiv = document.getElementById('weather-no-data-message');
                if (!messageDiv) {
                    messageDiv = document.createElement('div');
                    messageDiv.id = 'weather-no-data-message';
                    messageDiv.className = 'alert alert-info text-center';
                    messageDiv.innerHTML = '<i class="fas fa-cloud-sun"></i> <strong>Données météo en cours de récupération...</strong><br>Les données réelles de l\'API NASA POWER seront affichées après l\'analyse.';
                    parent.insertBefore(messageDiv, weatherChartContainer);
                }
            }
        }
        
        // Mettre à jour les éléments avec des tirets si pas de données
        if (document.getElementById('weather-temp')) {
            document.getElementById('weather-temp').textContent = weatherData?.summary?.avg_temperature?.toFixed(1) + '°C' || '--';
        }
        if (document.getElementById('weather-humidity')) {
            document.getElementById('weather-humidity').textContent = weatherData?.summary?.avg_humidity?.toFixed(1) + '%' || '--';
        }
        if (document.getElementById('weather-precipitation')) {
            document.getElementById('weather-precipitation').textContent = weatherData?.summary?.total_precipitation?.toFixed(1) + ' mm' || '--';
        }
        return;
    }
    
    console.log('✓ Données météo réelles disponibles:', weatherData.daily_data.length, 'jours');
    
    // Supprimer le message "pas de données" s'il existe
    const noDataMsg = document.getElementById('weather-no-data-message');
    if (noDataMsg) noDataMsg.remove();
    
    // Mettre à jour le résumé des conditions climatiques avec les données réelles
    const summary = weatherData.summary;
    
    // Vérifier l'existence des éléments DOM avant d'essayer de les modifier
    const weatherTempElement = document.getElementById('weather-temp');
    console.log('Elément DOM temperature trouvé:', weatherTempElement ? 'Oui' : 'Non');
    
    if (weatherTempElement) {
        try {
            if (summary && summary.avg_temperature !== undefined && summary.avg_temperature !== null) {
                console.log('✓ Utilisation de la température RÉELLE (NASA POWER):', summary.avg_temperature);
                weatherTempElement.textContent = `${summary.avg_temperature.toFixed(1)}°C`;
            } else {
                console.warn('Données de température non disponibles');
                weatherTempElement.textContent = '--';
            }
        } catch (error) {
            console.error('Erreur lors de la mise à jour de la température:', error);
            weatherTempElement.textContent = '--';
        }
    } else {
        console.warn("L'élément 'weather-temp' est introuvable dans le DOM");
    }
    
    const weatherHumidityElement = document.getElementById('weather-humidity');
    console.log('Elément DOM humidité trouvé:', weatherHumidityElement ? 'Oui' : 'Non');
    
    if (weatherHumidityElement) {
        try {
            if (summary && summary.avg_humidity !== undefined && summary.avg_humidity !== null) {
                console.log('✓ Utilisation de l\'humidité RÉELLE (NASA POWER):', summary.avg_humidity);
                weatherHumidityElement.textContent = `${summary.avg_humidity.toFixed(1)}%`;
            } else {
                console.warn('Données d\'humidité non disponibles');
                weatherHumidityElement.textContent = '--';
            }
        } catch (error) {
            console.error('Erreur lors de la mise à jour de l\'humidité:', error);
            weatherHumidityElement.textContent = '--';
        }
    } else {
        console.warn("L'élément 'weather-humidity' est introuvable dans le DOM");
    }
    
    const weatherPrecipitationElement = document.getElementById('weather-precipitation');
    console.log('Elément DOM précipitations trouvé:', weatherPrecipitationElement ? 'Oui' : 'Non');
    
    if (weatherPrecipitationElement) {
        try {
            if (summary && summary.total_precipitation !== undefined && summary.total_precipitation !== null) {
                console.log('✓ Utilisation des précipitations RÉELLES (NASA POWER):', summary.total_precipitation);
                weatherPrecipitationElement.textContent = `${summary.total_precipitation.toFixed(1)} mm`;
            } else {
                console.warn('Données de précipitations non disponibles');
                weatherPrecipitationElement.textContent = '--';
            }
        } catch (error) {
            console.error('Erreur lors de la mise à jour des précipitations:', error);
            weatherPrecipitationElement.textContent = '--';
        }
    } else {
        console.warn("L'élément 'weather-precipitation' est introuvable dans le DOM");
    }
    
    console.log('%c===== FIN DONNÉES MÉTÉO RÉELLES =====', 'background: #4CAF50; color: #fff; font-weight: bold;');
    
    try {
        // Créer les graphiques si les fonctions sont disponibles
        if (typeof createWeatherChart === 'function') {
            createWeatherChart(weatherData.daily_data);
        } else {
            console.warn("La fonction createWeatherChart n'est pas disponible");
        }
        
        if (typeof createAnthracnoseConditionsChart === 'function') {
            createAnthracnoseConditionsChart(weatherData.daily_data);
        } else {
            console.warn("La fonction createAnthracnoseConditionsChart n'est pas disponible");
        }
        
        // Marquer l'onglet météo comme ayant du nouveau contenu
        if (typeof markTabAsNew === 'function') {
            markTabAsNew('weather');
        }
    } catch (error) {
        console.error("Erreur lors de la création des graphiques météo:", error);
    }
}

/**
 * Crée le graphique de température et précipitations
 * @param {Array} dailyData - Données météorologiques quotidiennes
 */
function createWeatherChart(dailyData) {
    // Préparer les données pour le graphique
    const labels = dailyData.map(day => day.date);
    const temperatures = dailyData.map(day => day.temp_avg);
    const precipitations = dailyData.map(day => day.precipitation_mm);
    
    // Si le graphique existe déjà, le détruire pour le recréer
    if (charts.weather) {
        charts.weather.destroy();
    }
    
    // Créer le nouveau graphique
    const ctx = document.getElementById('weather-chart').getContext('2d');
    charts.weather = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Température (°C)',
                    data: temperatures,
                    borderColor: '#FF9800',
                    backgroundColor: 'rgba(255, 152, 0, 0.1)',
                    yAxisID: 'y',
                    tension: 0.1,
                    fill: true
                },
                {
                    label: 'Précipitations (mm)',
                    data: precipitations,
                    borderColor: '#2196F3',
                    backgroundColor: 'rgba(33, 150, 243, 0.2)',
                    yAxisID: 'y1',
                    type: 'bar',
                    order: 2
                }
            ]
        },
        options: {
            scales: {
                y: {
                    type: 'linear',
                    position: 'left',
                    title: {
                        display: true,
                        text: 'Température (°C)'
                    }
                },
                y1: {
                    type: 'linear',
                    position: 'right',
                    title: {
                        display: true,
                        text: 'Précipitations (mm)'
                    },
                    grid: {
                        drawOnChartArea: false
                    }
                },
                x: {
                    ticks: {
                        maxRotation: 45,
                        minRotation: 45
                    }
                }
            },
            plugins: {
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            }
        }
    });
}

/**
 * Crée le graphique des conditions favorables à l'anthracnose
 * @param {Array} dailyData - Données météorologiques quotidiennes
 */
function createAnthracnoseConditionsChart(dailyData) {
    // Préparer les données pour le graphique
    const labels = dailyData.map(day => day.date);
    const anthracnoseFavorable = dailyData.map(day => day.anthracnose_favorable ? 1 : 0);
    const humidity = dailyData.map(day => day.humidity_pct);
    
    // Si le graphique existe déjà, le détruire pour le recréer
    if (charts.anthracnoseConditions) {
        charts.anthracnoseConditions.destroy();
    }
    
    // Créer le nouveau graphique
    const ctx = document.getElementById('anthracnose-conditions-chart').getContext('2d');
    charts.anthracnoseConditions = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Conditions favorables',
                    data: anthracnoseFavorable,
                    backgroundColor: day => day == 1 ? 'rgba(244, 67, 54, 0.7)' : 'rgba(76, 175, 80, 0.3)',
                    borderColor: day => day == 1 ? '#F44336' : '#4CAF50',
                    borderWidth: 1,
                    yAxisID: 'y',
                    barPercentage: 1,
                    categoryPercentage: 1
                },
                {
                    label: 'Humidité (%)',
                    data: humidity,
                    borderColor: '#2196F3',
                    backgroundColor: 'rgba(33, 150, 243, 0.1)',
                    type: 'line',
                    yAxisID: 'y1',
                    tension: 0.1,
                    fill: true
                }
            ]
        },
        options: {
            scales: {
                y: {
                    type: 'linear',
                    position: 'left',
                    min: 0,
                    max: 1,
                    ticks: {
                        stepSize: 1,
                        callback: function(value) {
                            return value === 1 ? 'Favorable' : 'Non favorable';
                        }
                    },
                    title: {
                        display: true,
                        text: 'Conditions pour l\'anthracnose'
                    }
                },
                y1: {
                    type: 'linear',
                    position: 'right',
                    min: 0,
                    max: 100,
                    title: {
                        display: true,
                        text: 'Humidité (%)'
                    },
                    grid: {
                        drawOnChartArea: false
                    }
                },
                x: {
                    ticks: {
                        maxRotation: 45,
                        minRotation: 45
                    }
                }
            },
            plugins: {
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.dataset.label || '';
                            if (context.datasetIndex === 0) {
                                return context.raw === 1 ? 'Conditions favorables à l\'anthracnose' : 'Conditions non favorables';
                            } else {
                                return `${label}: ${context.raw}%`;
                            }
                        }
                    }
                }
            }
        }
    });
}

/**
 * Met à jour les données de végétation et crée les graphiques correspondants
 * Utilise UNIQUEMENT des données réelles provenant de Google Earth Engine
 * @param {Object} vegetationData - Données de végétation réelles
 */
function updateVegetationData(vegetationData) {
    console.log('Mise à jour des données de végétation (données réelles uniquement):', vegetationData);
    
    // Valeurs par défaut pour les indices de végétation actuels
    const defaultIndices = {
        ndvi: '--',
        ndwi: '--',
        evi: '--'
    };
    
    // Vérifier si les données réelles sont disponibles
    if (!vegetationData || !vegetationData.time_series || vegetationData.time_series.length === 0) {
        console.warn('⚠️ Aucune donnée de végétation réelle disponible - pas de génération de données fictives');
        
        // Mettre à jour l'affichage avec des valeurs en attente
        if (document.getElementById('current-ndvi')) {
            document.getElementById('current-ndvi').textContent = vegetationData?.current_indices?.ndvi?.toFixed(2) || '--';
        }
        if (document.getElementById('current-ndwi')) {
            document.getElementById('current-ndwi').textContent = vegetationData?.current_indices?.ndwi?.toFixed(2) || '--';
        }
        if (document.getElementById('current-evi')) {
            document.getElementById('current-evi').textContent = vegetationData?.current_indices?.evi?.toFixed(2) || '--';
        }
        
        // Créer le graphique avec des données vides (affichera un message)
        createVegetationIndicesChart({ time_series: [] });
        return;
    }
    
    console.log('✓ Données réelles disponibles:', vegetationData.time_series.length, 'points de données');
    
    // Mettre à jour les valeurs actuelles des indices avec les données réelles
    const indices = vegetationData.current_indices || {};
    
    // Vérifier si les éléments existent avant de les mettre à jour
    if (document.getElementById('current-ndvi')) {
        document.getElementById('current-ndvi').textContent = indices.ndvi ? indices.ndvi.toFixed(2) : '--';
    }
    
    if (document.getElementById('current-ndwi')) {
        document.getElementById('current-ndwi').textContent = indices.ndwi ? indices.ndwi.toFixed(2) : '--';
    }
    
    if (document.getElementById('current-evi')) {
        document.getElementById('current-evi').textContent = indices.evi ? indices.evi.toFixed(2) : '--';
    }
    
    // Créer le graphique d'évolution des indices avec les données réelles
    createVegetationIndicesChart(vegetationData);
}

/**
 * Crée le graphique d'évolution des indices de végétation
 * @param {Object} vegetationData - Objet contenant les données de végétation avec time_series
 */
function createVegetationIndicesChart(vegetationData) {
    // Extraire les time_series du vegetationData
    const timeSeriesData = vegetationData.time_series || vegetationData || [];
    
    // Vérifier si on a des données
    if (!Array.isArray(timeSeriesData) || timeSeriesData.length === 0) {
        console.warn('Pas de données time_series disponibles pour le graphique de végétation');
        // Afficher un message dans le conteneur du graphique
        const chartContainer = document.getElementById('vegetation-indices-chart');
        if (chartContainer && chartContainer.parentElement) {
            let msgDiv = document.getElementById('vegetation-chart-no-data');
            if (!msgDiv) {
                msgDiv = document.createElement('div');
                msgDiv.id = 'vegetation-chart-no-data';
                msgDiv.className = 'alert alert-info text-center';
                msgDiv.innerHTML = '<i class="fas fa-chart-line"></i> Aucune donnée temporelle de végétation disponible pour cette parcelle.';
                chartContainer.parentElement.insertBefore(msgDiv, chartContainer);
            }
        }
        return;
    }
    
    // Supprimer le message "pas de données" s'il existe
    const noDataMsg = document.getElementById('vegetation-chart-no-data');
    if (noDataMsg) noDataMsg.remove();
    
    // Préparer les données pour le graphique
    const labels = timeSeriesData.map(item => item.date);
    const ndviValues = timeSeriesData.map(item => item.ndvi);
    const ndwiValues = timeSeriesData.map(item => item.ndwi);
    
    // Si le graphique existe déjà, le détruire pour le recréer
    if (charts.vegetationIndices) {
        charts.vegetationIndices.destroy();
    }
    
    // Créer le nouveau graphique
    const ctx = document.getElementById('vegetation-indices-chart').getContext('2d');
    charts.vegetationIndices = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'NDVI',
                    data: ndviValues,
                    borderColor: '#4CAF50',
                    backgroundColor: 'rgba(76, 175, 80, 0.1)',
                    tension: 0.3,
                    fill: true
                },
                {
                    label: 'NDWI',
                    data: ndwiValues,
                    borderColor: '#2196F3',
                    backgroundColor: 'rgba(33, 150, 243, 0.1)',
                    tension: 0.3,
                    fill: true
                }
            ]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    min: -1,
                    max: 1,
                    title: {
                        display: true,
                        text: 'Valeur de l\'indice'
                    }
                }
            },
            plugins: {
                tooltip: {
                    mode: 'index',
                    intersect: false
                },
                legend: {
                    position: 'top'
                }
            }
        }
    });
}

/**
 * Met à jour les données de risque et crée les jauges correspondantes
 * AUCUNE DONNÉE PAR DÉFAUT - afficher "--" ou "Données non disponibles" si pas de données réelles
 * @param {Object} riskData - Données de risque
 */
function updateRiskData(riskData) {
    console.log('Mise à jour des données de risque:', riskData);
    
    // CORRECTION: Pas de valeurs par défaut fictives
    // Si riskData n'existe pas, afficher "Données non disponibles"
    if (!riskData) {
        updateAnthracnoseGauge(null);
        updateHealthGauge(null);
        updateRiskFactorsList(null);
        return;
    }
    
    // Mettre à jour les jauges avec les données réelles (ou null si absentes)
    updateAnthracnoseGauge(riskData.anthracnose_risk || null);
    updateHealthGauge(riskData.health_risk || null);
    
    // Mettre à jour la liste des facteurs de risque
    updateRiskFactorsList(riskData.risk_factors || null);
}

/**
 * Met à jour la jauge de risque d'anthracnose
 * AUCUNE DONNÉE PAR DÉFAUT - afficher "Données non disponibles" si pas de données réelles
 * @param {Object} anthracnoseRisk - Données de risque d'anthracnose (null si pas de données)
 */
function updateAnthracnoseGauge(anthracnoseRisk) {
    const gaugeContainer = document.getElementById('anthracnose-gauge');
    const riskDetails = document.getElementById('anthracnose-risk-details');
    
    // Vérifier si les éléments existent dans le DOM
    if (!gaugeContainer || !riskDetails) {
        console.warn('Les éléments de jauge d\'anthracnose sont introuvables dans le DOM');
        return;
    }
    
    // CORRECTION: Pas de valeurs par défaut fictives
    // Si aucune donnée n'est disponible, afficher "--"
    if (!anthracnoseRisk || anthracnoseRisk.risk_percentage === undefined || anthracnoseRisk.risk_percentage === null) {
        gaugeContainer.innerHTML = `
            <div class="gauge-fill" style="width: 0%; background-color: #9E9E9E;"></div>
            <div class="gauge-label">--</div>
        `;
        riskDetails.textContent = 'Données non disponibles - lancez une analyse pour obtenir des données réelles';
        riskDetails.style.color = '#9E9E9E';
        return;
    }
    
    const riskPercentage = anthracnoseRisk.risk_percentage;
    
    // Créer une jauge simple
    const riskLevel = riskPercentage > 50 ? 'ÉLEVÉ' : (riskPercentage > 25 ? 'MOYEN' : 'FAIBLE');
    const riskColor = riskPercentage > 50 ? '#F44336' : (riskPercentage > 25 ? '#FF9800' : '#4CAF50');
    
    gaugeContainer.innerHTML = `
        <div class="gauge-fill" style="width: ${riskPercentage}%; background-color: ${riskColor};"></div>
        <div class="gauge-label">${riskPercentage.toFixed(1)}%</div>
    `;
    
    riskDetails.textContent = anthracnoseRisk.details || `Niveau de risque : ${riskLevel}`;
    riskDetails.style.color = riskColor;
    
    // Marquer l'onglet risque comme ayant du nouveau contenu
    if (typeof markTabAsNew === 'function') {
        markTabAsNew('risk');
    }
}
/**
 * Met à jour la jauge de santé générale
 * AUCUNE DONNÉE PAR DÉFAUT - afficher "Données non disponibles" si pas de données réelles
 * @param {Object} healthRisk - Données de risque de santé (null si pas de données)
 */
function updateHealthGauge(healthRisk) {
    const gaugeContainer = document.getElementById('health-gauge');
    const healthDetails = document.getElementById('health-details');
    
    // Vérifier si les éléments existent dans le DOM
    if (!gaugeContainer || !healthDetails) {
        console.warn('Les éléments de jauge de santé sont introuvables dans le DOM');
        return;
    }
    
    // CORRECTION: Pas de valeurs par défaut fictives
    // Si aucune donnée n'est disponible, afficher "--"
    if (!healthRisk || healthRisk.risk_percentage === undefined || healthRisk.risk_percentage === null) {
        gaugeContainer.innerHTML = `
            <div class="gauge-fill" style="width: 0%; background-color: #9E9E9E;"></div>
            <div class="gauge-label">--</div>
        `;
        healthDetails.textContent = 'Données non disponibles - lancez une analyse pour obtenir des données réelles';
        healthDetails.style.color = '#9E9E9E';
        return;
    }
    
    // Pour la santé, on inverse le pourcentage car un risque élevé = mauvaise santé
    const healthScore = 100 - healthRisk.risk_percentage;
    
    // Créer une jauge simple
    const healthLevel = healthScore > 75 ? 'EXCELLENT' : (healthScore > 50 ? 'BON' : (healthScore > 25 ? 'MOYEN' : 'MAUVAIS'));
    const healthColor = healthScore > 75 ? '#4CAF50' : (healthScore > 50 ? '#8BC34A' : (healthScore > 25 ? '#FF9800' : '#F44336'));
    
    gaugeContainer.innerHTML = `
        <div class="gauge-fill" style="width: ${healthScore}%; background-color: ${healthColor};"></div>
        <div class="gauge-label">${healthScore.toFixed(1)}%</div>
    `;
    
    healthDetails.textContent = `État de santé : ${healthLevel}`;
    healthDetails.style.color = healthColor;
}

/**
 * Met à jour la liste des facteurs de risque
 * @param {Array} riskFactors - Liste des facteurs de risque
 */
function updateRiskFactorsList(riskFactors) {
    const riskList = document.getElementById('risk-factors-list');
    
    // Vérifier si riskList existe
    if (!riskList) {
        console.warn("L'élément 'risk-factors-list' est introuvable dans le DOM");
        return;
    }
    
    // Vider la liste actuelle
    riskList.innerHTML = '';
    
    if (!riskFactors || riskFactors.length === 0) {
        riskList.innerHTML = '<li class="placeholder">Aucun facteur de risque identifié</li>';
        return;
    }
    
    // Ajouter chaque facteur de risque à la liste
    riskFactors.forEach(factor => {
        const li = document.createElement('li');
        li.className = factor.severity ? `${factor.severity}-risk` : '';
        li.textContent = factor.description;
        riskList.appendChild(li);
    });
}

// Initialiser le module au chargement de la page
document.addEventListener('DOMContentLoaded', initAnacarde);

/**
 * FONCTION SUPPRIMÉE: Nous utilisons désormais la version unifiée dans app.js
 * 
 * Pour utiliser la fonction d'affichage des images satellites, assurez-vous que app.js est chargé avant ce fichier
 * et appelez simplement displaySatelliteImages(data) avec les données contenant les URLs des images
 *
 * La fonction complète a été déplacée vers app.js pour éviter les duplications de code
 */

// Exposer les fonctions publiques sur l'objet window pour l'accès depuis d'autres scripts
window.updateWeatherData = updateWeatherData;
window.updateVegetationData = updateVegetationData;
window.updateRiskData = updateRiskData;
window.updateAnacardeDashboard = updateAnacardeDashboard;
window.createVegetationIndicesChart = createVegetationIndicesChart;

// Module regroupant toutes les fonctions publiques
window.anacardeModule = {
    updateAnacardeDashboard: updateAnacardeDashboard,
    updateWeatherData: updateWeatherData,
    updateVegetationData: updateVegetationData,
    updateRiskData: updateRiskData
};
