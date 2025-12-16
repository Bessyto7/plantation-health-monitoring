/**
 * Module pour garantir l'isolation complète des données entre les parcelles
 * Ce script renforce l'isolation des parcelles pour éviter tout chevauchement de données
 */

(function() {
    console.log('Module d\'isolation des parcelles chargé - Version corrigée');
    
    // Variable pour stocker les données spécifiques à chaque parcelle
    window.parcelSpecificData = {};
    
    // Variable pour suivre la parcelle actuellement sélectionnée
    let currentSelectedParcelId = null;
    
    // Fonction pour extraire l'ID de parcelle depuis l'URL
    function getParcelIdFromUrl() {
        const match = window.location.pathname.match(/\/dashboard\/(\d+)/);
        return match ? match[1] : null;
    }
    
    // Fonction pour charger les données spécifiques à une parcelle
    function loadParcelData(parcelId) {
        if (!parcelId) return;
        
        console.log('Chargement des données pour la parcelle:', parcelId);
        currentSelectedParcelId = parcelId;
        
        // Mettre à jour l'URL si nécessaire pour refléter la parcelle sélectionnée
        const currentUrlParcelId = getParcelIdFromUrl();
        if (currentUrlParcelId !== parcelId) {
            // Changer l'URL sans recharger la page
            const newUrl = window.location.pathname.replace(/\/dashboard\/\d+/, `/dashboard/${parcelId}`);
            window.history.pushState({parcelId: parcelId}, '', newUrl);
        }
        
        // Mettre à jour visuellement la parcelle sélectionnée
        updateSelectedParcelUI(parcelId);
        
        // Forcer une nouvelle requête pour les données de la parcelle
        fetchParcelDetails(parcelId);
    }
    
    // Fonction pour mettre à jour l'UI avec la parcelle sélectionnée
    function updateSelectedParcelUI(parcelId) {
        // Mettre à jour la classe 'active' pour les éléments de la liste
        const parcelItems = document.querySelectorAll('.parcel-item');
        parcelItems.forEach(item => {
            const itemId = item.getAttribute('data-id');
            if (itemId === parcelId) {
                item.classList.add('active');
                // Optionnel: faire défiler jusqu'à l'élément si nécessaire
                item.scrollIntoView({behavior: 'smooth', block: 'nearest'});
            } else {
                item.classList.remove('active');
            }
        });
    }
    
    // Fonction pour récupérer les détails de la parcelle via une requête AJAX
    function fetchParcelDetails(parcelId) {
        // Afficher le loader pendant le chargement
        const loader = document.getElementById('analysis-loader');
        if (loader) loader.style.display = 'flex';
        
        // Construire l'URL pour récupérer les dernières analyses
        // CORRECTION : Utiliser l'URL correcte avec /api/anacarde/
        const analysisUrl = `/api/anacarde/parcels/${parcelId}/latest_analysis`;
        
        // Afficher l'URL pour débogage
        console.log('%c[REQUÊTE API]', 'color: blue; font-weight: bold', `Envoi de requête à: ${analysisUrl}`);
        
        // Effectuer la requête
        fetch(analysisUrl)
            .then(response => {
                console.log('%c[RÉPONSE API]', 'color: green; font-weight: bold', `Statut: ${response.status} ${response.statusText}`);
                
                // Si 404, la parcelle n'a pas encore d'analyse
                if (response.status === 404) {
                    console.warn('Aucune analyse trouvée pour cette parcelle');
                    return { status: 'no_analysis', message: 'Aucune analyse disponible' };
                }
                
                // Vérifier si la requête a réussi
                if (!response.ok) {
                    throw new Error(`Erreur HTTP ${response.status}: ${response.statusText}`);
                }
                
                return response.json();
            })
            .then(data => {
                // S'assurer que l'ID de parcelle correspond toujours à celui actuellement sélectionné
                if (currentSelectedParcelId === parcelId) {
                    console.log('%c[DONNÉES BRUTES]', 'color: purple; font-weight: bold', 'Données reçues pour la parcelle:', parcelId);
                    console.log(data);
                    
                    // Si pas d'analyse, afficher le message approprié
                    if (data.status === 'no_analysis' || data.status === 'error') {
                        showNoAnalysisState(parcelId);
                        return;
                    }
                    
                    // Vérification des valeurs qui nous intéressent
                    console.log('%c[MÉTRIQUES REÇUES]', 'color: orange; font-weight: bold', {
                        'Croissance estimée': data.croissance_estimee !== undefined ? data.croissance_estimee : 'Non disponible',
                        'Santé globale': data.sante_globale !== undefined ? data.sante_globale : 'Non disponible',
                        'Risque anthracnose': data.risque_anthracnose !== undefined ? data.risque_anthracnose : 'Non disponible'
                    });
                    
                    // Mettre à jour l'interface avec les nouvelles données
                    updateInterfaceWithParcelData(parcelId, data);
                } else {
                    console.warn('Requête ignorée: l\'utilisateur a changé de parcelle entre-temps');
                }
            })
            .catch(error => {
                console.error('Erreur lors du chargement des données de parcelle:', error);
                // Afficher l'état sans analyse en cas d'erreur
                if (currentSelectedParcelId === parcelId) {
                    showNoAnalysisState(parcelId);
                }
            })
            .finally(() => {
                // Masquer le loader une fois terminé
                if (loader) loader.style.display = 'none';
                
                // Réafficher le conteneur d'images satellites
                const satelliteContainer = document.querySelector('.satellite-images-container');
                if (satelliteContainer) satelliteContainer.style.display = 'block';
            });
    }
    
    // Fonction pour afficher l'état "pas d'analyse"
    function showNoAnalysisState(parcelId) {
        console.log('%c[PAS D\'ANALYSE]', 'color: red; font-weight: bold', `Aucune analyse pour parcelle ${parcelId}`);
        
        // Afficher le message d'analyse requise
        const analysisRequired = document.querySelector('.analysis-required');
        const analysisComplete = document.querySelector('.analysis-complete');
        
        if (analysisRequired) analysisRequired.style.display = 'block';
        if (analysisComplete) analysisComplete.style.display = 'none';
        
        // Réinitialiser tous les indicateurs
        const indicators = [
            { id: 'ndvi-value', value: '-' },
            { id: 'ndwi-value', value: '-' },
            { id: 'health-status', value: '-' },
            { id: 'growth-percentage', value: '-' },
            { id: 'health-percentage', value: '-' },
            { id: 'risk-percentage', value: '-' }
        ];
        
        indicators.forEach(({ id, value }) => {
            const element = document.getElementById(id);
            if (element) {
                element.textContent = value;
                element.style.color = '#7f8c8d'; // gris
            }
        });
        
        // Réinitialiser les cartes Vue générale
        const growthValue = document.getElementById('anacarde-growth-value');
        const healthValue = document.getElementById('anacarde-health-value');
        const anthracnoseValue = document.getElementById('anthracnose-risk-value');
        if (growthValue) growthValue.textContent = '-';
        if (healthValue) healthValue.textContent = '-';
        if (anthracnoseValue) anthracnoseValue.textContent = '-';
        
        // Vider les graphiques météo
        console.log('Réinitialisation des graphiques...');
        
        // Détruire les graphiques Chart.js existants
        if (window.weatherTempChart) {
            window.weatherTempChart.destroy();
            window.weatherTempChart = null;
        }
        if (window.anthracnoseConditionsChart) {
            window.anthracnoseConditionsChart.destroy();
            window.anthracnoseConditionsChart = null;
        }
        if (window.vegetationIndicesChart) {
            window.vegetationIndicesChart.destroy();
            window.vegetationIndicesChart = null;
        }
        if (window.ndviNdwiChart) {
            window.ndviNdwiChart.destroy();
            window.ndviNdwiChart = null;
        }
        
        // Vider les résumés météo
        const tempAvg = document.getElementById('weather-temp');
        const humidityAvg = document.getElementById('weather-humidity');
        const precipTotal = document.getElementById('weather-precipitation');
        if (tempAvg) tempAvg.textContent = '-';
        if (humidityAvg) humidityAvg.textContent = '-';
        if (precipTotal) precipTotal.textContent = '-';
        
        // Vider l'analyse temporelle
        const riskScore = document.getElementById('risk-score-value');
        const ndviTrend = document.getElementById('ndvi-trend-value');
        const ndwiTrend = document.getElementById('ndwi-trend-value');
        const favorableDays = document.getElementById('favorable-days-value');
        const waterStress = document.getElementById('water-stress-value');
        
        if (riskScore) riskScore.textContent = '-';
        if (ndviTrend) ndviTrend.textContent = '-';
        if (ndwiTrend) ndwiTrend.textContent = '-';
        if (favorableDays) favorableDays.textContent = '-';
        if (waterStress) waterStress.textContent = '-';
        
        // Vider les indicateurs textuels
        const ndviIndicator = document.getElementById('ndvi-trend-indicator');
        const ndwiIndicator = document.getElementById('ndwi-trend-indicator');
        const favorableDaysIndicator = document.getElementById('favorable-days-indicator');
        const waterStressIndicator = document.getElementById('water-stress-indicator');
        
        if (ndviIndicator) ndviIndicator.textContent = '';
        if (ndwiIndicator) ndwiIndicator.textContent = '';
        if (favorableDaysIndicator) favorableDaysIndicator.textContent = '';
        if (waterStressIndicator) waterStressIndicator.textContent = '';
        
        // Vider les recommandations
        const temporalRecommendation = document.getElementById('temporal-recommendation');
        const vegetationRecommendation = document.getElementById('vegetation-recommendation');
        const anacardeRecommendation = document.getElementById('anacarde-recommendation');
        
        if (temporalRecommendation) temporalRecommendation.textContent = '';
        if (vegetationRecommendation) vegetationRecommendation.textContent = '';
        if (anacardeRecommendation) anacardeRecommendation.textContent = '';
        
        // Vider les valeurs de végétation (onglet Végétation)
        const vegNdviValue = document.getElementById('vegetation-ndvi-value');
        const vegNdwiValue = document.getElementById('vegetation-ndwi-value');
        const vegNdviStatus = document.getElementById('vegetation-ndvi-status');
        const vegNdwiStatus = document.getElementById('vegetation-ndwi-status');
        const vegNdviDesc = document.getElementById('vegetation-ndvi-description');
        const vegNdwiDesc = document.getElementById('vegetation-ndwi-description');
        
        if (vegNdviValue) vegNdviValue.textContent = '-';
        if (vegNdwiValue) vegNdwiValue.textContent = '-';
        if (vegNdviStatus) vegNdviStatus.textContent = '';
        if (vegNdwiStatus) vegNdwiStatus.textContent = '';
        if (vegNdviDesc) vegNdviDesc.textContent = '';
        if (vegNdwiDesc) vegNdwiDesc.textContent = '';
        
        // AJOUT: Vider aussi les éléments de l'onglet Végétation avec les bons IDs
        const currentNdvi = document.getElementById('current-ndvi');
        const currentNdwi = document.getElementById('current-ndwi');
        const currentEvi = document.getElementById('current-evi');
        if (currentNdvi) currentNdvi.textContent = '-';
        if (currentNdwi) currentNdwi.textContent = '-';
        if (currentEvi) currentEvi.textContent = '-';
        
        // AJOUT: Vider l'état général
        const healthStatusEl = document.getElementById('health-status');
        if (healthStatusEl) {
            healthStatusEl.textContent = 'En attente d\'analyse';
            healthStatusEl.style.color = '#7f8c8d';
        }
        
        // Vider les facteurs de risque (jauges) - utiliser les bons IDs
        const ndviFactorScore = document.getElementById('ndvi-factor-score');
        const ndwiFactorScore = document.getElementById('ndwi-factor-score');
        const weatherFactorScore = document.getElementById('weather-factor-score');
        const trendFactorScore = document.getElementById('trend-factor-score');
        
        if (ndviFactorScore) ndviFactorScore.textContent = '0/3';
        if (ndwiFactorScore) ndwiFactorScore.textContent = '0/3';
        if (weatherFactorScore) weatherFactorScore.textContent = '0/3';
        if (trendFactorScore) trendFactorScore.textContent = '0/3';
        
        // Réinitialiser les jauges visuelles
        const ndviFactorGauge = document.getElementById('ndvi-factor-gauge');
        const ndwiFactorGauge = document.getElementById('ndwi-factor-gauge');
        const weatherFactorGauge = document.getElementById('weather-factor-gauge');
        const trendFactorGauge = document.getElementById('trend-factor-gauge');
        
        if (ndviFactorGauge) ndviFactorGauge.style.width = '0%';
        if (ndwiFactorGauge) ndwiFactorGauge.style.width = '0%';
        if (weatherFactorGauge) weatherFactorGauge.style.width = '0%';
        if (trendFactorGauge) trendFactorGauge.style.width = '0%';
        
        // Détruire les graphiques de l'analyse temporelle
        if (window.temporalAnthracnoseChart) {
            window.temporalAnthracnoseChart.destroy();
            window.temporalAnthracnoseChart = null;
        }
        
        // Vider le score de risque temporel
        const temporalRiskScore = document.getElementById('temporal-risk-score');
        if (temporalRiskScore) temporalRiskScore.textContent = '-';
        
        // Vider le texte de recommandation temporelle
        const temporalRecommendationText = document.getElementById('temporal-recommendation-text');
        if (temporalRecommendationText) temporalRecommendationText.textContent = '';
        
        // Vider le contenu de l'analyse de végétation
        const vegetationAnalysisContent = document.getElementById('vegetation-analysis-content');
        if (vegetationAnalysisContent) {
            vegetationAnalysisContent.innerHTML = '<p>Sélectionnez une parcelle et lancez une analyse pour voir les données de végétation.</p>';
        }
        
        // Réinitialiser la jauge de score de risque d'anthracnose (analyse temporelle)
        const riskGaugeFill = document.getElementById('risk-gauge-fill');
        if (riskGaugeFill) riskGaugeFill.style.width = '0%';
        
        // Réinitialiser les données globales
        window.currentAnalysisData = null;
        window.lastNdviValue = null;
        window.lastNdwiValue = null;
        window.temporalAnalysisData = null;
    }
    
    // Fonction pour mettre à jour l'interface avec les données de la parcelle
    function updateInterfaceWithParcelData(parcelId, data) {
        // Cacher le message d'analyse requise et afficher les données
        const analysisRequired = document.querySelector('.analysis-required');
        const analysisComplete = document.querySelector('.analysis-complete');
        
        if (analysisRequired && analysisComplete) {
            if (data.status === 'success') {
                analysisRequired.style.display = 'none';
                analysisComplete.style.display = 'block';
            } else {
                analysisRequired.style.display = 'block';
                analysisComplete.style.display = 'none';
            }
        }
        
        // Mettre à jour les indicateurs NDVI et NDWI
        updateHealthIndicators(data);
        
        // Mettre à jour les autres éléments de l'interface
        updateOtherInterfaceElements(data);
        
        // ==========================================
        // APPEL DES FONCTIONS DE MISE À JOUR DES GRAPHIQUES
        // ==========================================
        
        // Mettre à jour les données météo si disponibles
        if (data.weather_data && typeof window.updateWeatherData === 'function') {
            console.log('%c[MÉTÉO]', 'color: blue; font-weight: bold', 'Mise à jour des données météo:', data.weather_data);
            window.updateWeatherData(data.weather_data);
        } else {
            console.warn('Données météo non disponibles ou fonction updateWeatherData manquante');
        }
        
        // Mettre à jour les données de végétation si disponibles
        if (data.vegetation_data && typeof window.updateVegetationData === 'function') {
            console.log('%c[VÉGÉTATION]', 'color: green; font-weight: bold', 'Mise à jour des données végétation:', data.vegetation_data);
            window.updateVegetationData(data.vegetation_data);
        } else {
            console.warn('Données végétation non disponibles ou fonction updateVegetationData manquante');
        }
        
        // Mettre à jour les données de risque si disponibles
        if (data.risk_data && typeof window.updateRiskData === 'function') {
            console.log('%c[RISQUE]', 'color: orange; font-weight: bold', 'Mise à jour des données de risque:', data.risk_data);
            window.updateRiskData(data.risk_data);
        }
        
        // Mettre à jour l'analyse temporelle si disponible
        // CORRECTION: Appeler toujours updateTemporalAnalysis si on a des données de végétation et météo
        if (typeof window.updateTemporalAnalysis === 'function') {
            if ((data.vegetation_data && data.weather_data) || data.status === 'success') {
                console.log('%c[TEMPOREL]', 'color: purple; font-weight: bold', 'Mise à jour de l\'analyse temporelle');
                console.log('Données complètes transmises:', {
                    hasVegetation: !!data.vegetation_data,
                    hasWeather: !!data.weather_data,
                    hasTimeSeries: !!(data.vegetation_data?.time_series),
                    timeSeriesLength: data.vegetation_data?.time_series?.length || 0
                });
                window.updateTemporalAnalysis(data);
            } else {
                console.warn('Données insuffisantes pour l\'analyse temporelle');
            }
        } else {
            console.warn('Fonction updateTemporalAnalysis non disponible');
        }
        
        // Déclencher l'événement personnalisé pour d'autres scripts
        const event = new CustomEvent('anacardeAnalysisCompleted', { detail: data });
        document.dispatchEvent(event);
        
        // Stocker les données dans notre cache parcelle-spécifique
        window.parcelSpecificData[parcelId] = data;
        
        // Mettre à jour la variable globale des données d'analyse actuelles
        window.currentAnalysisData = data;
    }
    
    // Mettre à jour les indicateurs de santé NDVI et NDWI
    function updateHealthIndicators(data) {
        // Mettre à jour NDVI
        const ndviElement = document.getElementById('ndvi-value');
        if (ndviElement && data.vegetation_data && data.vegetation_data.ndvi_details && data.vegetation_data.ndvi_details.mean !== null) {
            const ndviValue = data.vegetation_data.ndvi_details.mean;
            ndviElement.textContent = ndviValue.toFixed(2);
            window.lastNdviValue = ndviValue;
        } else if (ndviElement && data.ndvi_mean !== undefined && data.ndvi_mean !== null) {
            // Fallback: utiliser ndvi_mean directement
            ndviElement.textContent = data.ndvi_mean.toFixed(2);
            window.lastNdviValue = data.ndvi_mean;
        }
        
        // Mettre à jour NDWI
        const ndwiElement = document.getElementById('ndwi-value');
        if (ndwiElement && data.vegetation_data && data.vegetation_data.ndwi_details && data.vegetation_data.ndwi_details.mean !== null) {
            const ndwiValue = data.vegetation_data.ndwi_details.mean;
            ndwiElement.textContent = ndwiValue.toFixed(2);
            window.lastNdwiValue = ndwiValue;
        } else if (ndwiElement && data.ndwi_mean !== undefined && data.ndwi_mean !== null) {
            // Fallback: utiliser ndwi_mean directement
            ndwiElement.textContent = data.ndwi_mean.toFixed(2);
            window.lastNdwiValue = data.ndwi_mean;
        }
        
        // Mettre à jour l'état général - texte descriptif basé sur NDVI et NDWI
        const healthStatusElement = document.getElementById('health-status');
        if (healthStatusElement) {
            // PRIORITÉ 1: Utiliser health_status_text du backend (texte descriptif)
            if (data.health_status_text) {
                healthStatusElement.textContent = data.health_status_text;
                console.log('État général depuis health_status_text:', data.health_status_text);
            } else if (data.vegetation_data && data.vegetation_data.health_status_text) {
                healthStatusElement.textContent = data.vegetation_data.health_status_text;
                console.log('État général depuis vegetation_data.health_status_text');
            } else if (data.health_status) {
                healthStatusElement.textContent = data.health_status;
                console.log('État général depuis health_status:', data.health_status);
            } else if (window.lastNdviValue !== null && window.lastNdwiValue !== null) {
                // Calculer localement si pas de texte du backend
                const ndvi = window.lastNdviValue;
                const ndwi = window.lastNdwiValue;
                let vegStatus, stressStatus;
                
                if (ndvi >= 0.7) vegStatus = "Végétation excellente";
                else if (ndvi >= 0.5) vegStatus = "Végétation bonne";
                else if (ndvi >= 0.3) vegStatus = "Végétation moyenne";
                else if (ndvi >= 0.1) vegStatus = "Végétation faible";
                else vegStatus = "Végétation critique";
                
                if (ndwi >= -0.3) stressStatus = "sans stress hydrique";
                else if (ndwi >= -0.5) stressStatus = "stress hydrique modéré";
                else stressStatus = "stress hydrique élevé";
                
                healthStatusElement.textContent = `${vegStatus}, ${stressStatus}`;
                console.log('État général calculé localement:', healthStatusElement.textContent);
            } else {
                healthStatusElement.textContent = '--';
            }
        }
    }
    
    // Mettre à jour les autres éléments de l'interface
    function updateOtherInterfaceElements(data) {
        // Afficher les données reçues dans la console pour le débogage
        console.log('Données reçues pour mise à jour de l\'interface:', data);
        
        if (!data) {
            console.warn('Aucune donnée reçue du backend');
            return;
        }
        
        // Définir les sources de données directement à partir de la réponse du backend
        // UNIQUEMENT les données calculées dans le backend, pas de valeurs par défaut
        const updateConfigs = [
            {
                id: 'growth-percentage',
                // Utiliser UNIQUEMENT les données de croissance estimée calculées dans la fonction analyze_anacarde_parcel
                getValue: () => data.croissance_estimee !== undefined ? data.croissance_estimee : null
            },
            {
                id: 'health-percentage',
                // Utiliser UNIQUEMENT les données de santé globale calculées dans la fonction analyze_anacarde_parcel
                getValue: () => data.sante_globale !== undefined ? data.sante_globale : null
            },
            {
                id: 'risk-percentage',
                // Utiliser UNIQUEMENT les données de risque d'anthracnose calculées dans la fonction analyze_anacarde_parcel
                getValue: () => data.risque_anthracnose !== undefined ? data.risque_anthracnose : null
            }
        ];
        
        // Extraire et journaliser les valeurs pour le débogage
        const extractedValues = updateConfigs.reduce((acc, config) => {
            acc[config.id] = config.getValue();
            return acc;
        }, {});
        
        console.log('Valeurs exactes extraites du backend (sans valeurs par défaut):', extractedValues);
        
        // Mettre à jour chaque élément avec les valeurs du backend
        updateConfigs.forEach(config => {
            const element = document.getElementById(config.id);
            if (!element) return;
            
            const value = config.getValue();
            
            // Si aucune valeur n'est disponible dans le backend, afficher un tiret
            if (value === null || value === undefined || isNaN(Number(value))) {
                console.log(`Aucune valeur calculée pour ${config.id}, affichage d'un tiret`);
                element.textContent = '-';
                element.style.color = '#7f8c8d'; // gris pour les valeurs manquantes
                return;
            }
            
            // Utiliser la valeur exacte calculée par le backend, juste convertir en entier pour l'affichage
            const numValue = Math.round(Number(value));
            element.textContent = `${numValue}%`;
            
            // Définir les couleurs en fonction des valeurs
            if (config.id === 'risk-percentage') {
                // Risque: vert si faible, orange si moyen, rouge si élevé
                if (numValue <= 30) {
                    element.style.color = '#27ae60'; // vert
                } else if (numValue <= 60) {
                    element.style.color = '#f39c12'; // orange
                } else {
                    element.style.color = '#e74c3c'; // rouge
                }
            } else if (config.id === 'health-percentage' || config.id === 'growth-percentage') {
                // Santé et croissance: rouge si faible, orange si moyen, vert si élevé
                if (numValue >= 70) {
                    element.style.color = '#27ae60'; // vert
                } else if (numValue >= 40) {
                    element.style.color = '#f39c12'; // orange
                } else {
                    element.style.color = '#e74c3c'; // rouge
                }
            }
        });
        
        // Mettre à jour les images satellites si présentes dans les données
        updateSatelliteImages(data);
    }
    
    // Fonction pour mettre à jour les images satellites
    function updateSatelliteImages(data) {
        // À implémenter si nécessaire avec les URL des images spécifiques à la parcelle
        console.log('Mise à jour des images satellites à faire si nécessaire');
    }
    
    // Capturer les événements de changement de parcelle
    document.addEventListener('DOMContentLoaded', function() {
        // Observer les changements dans le conteneur de parcelles
        const parcelsContainer = document.getElementById('parcels-container');
        if (parcelsContainer) {
            // Ajouter des gestionnaires d'événements aux parcelles existantes
            updateParcelSwitchListeners();
            
            // Observer les changements dans le DOM pour détecter de nouvelles parcelles
            const observer = new MutationObserver(function(mutations) {
                updateParcelSwitchListeners();
            });
            
            observer.observe(parcelsContainer, { childList: true, subtree: true });
            
            // Charger initialement la bonne parcelle basée sur l'URL
            const initialParcelId = getParcelIdFromUrl();
            if (initialParcelId) {
                setTimeout(() => loadParcelData(initialParcelId), 300);
            }
        }
    });
    
    // Fonction pour mettre à jour les écouteurs d'événements sur les parcelles
    function updateParcelSwitchListeners() {
        const parcelItems = document.querySelectorAll('.parcel-item');
        
        parcelItems.forEach(item => {
            // Éviter les doublons d'écouteurs en vérifiant s'il a déjà été configuré
            if (!item.hasAttribute('data-isolation-configured')) {
                item.setAttribute('data-isolation-configured', 'true');
                
                // Écouter les clics sur les parcelles pour capturer les changements
                item.addEventListener('click', function() {
                    const parcelId = this.getAttribute('data-id');
                    console.log('Parcelle sélectionnée:', parcelId);
                    
                    // Nettoyer l'interface avant de charger les données spécifiques
                    cleanupInterfaceBeforeParcelSwitch();
                    
                    // Charger les données de la parcelle sélectionnée
                    loadParcelData(parcelId);
                });
            }
        });
    }
    
    // Fonction pour nettoyer l'interface lors du changement de parcelle
    function cleanupInterfaceBeforeParcelSwitch() {
        // Masquer momentanément le container d'images satellites
        const satelliteContainer = document.querySelector('.satellite-images-container');
        if (satelliteContainer) {
            satelliteContainer.style.display = 'none';
        }
        
        // Réinitialisation des variables globales qui pourraient causer des conflits
        window.lastNdviValue = null;
        window.lastNdwiValue = null;
        window.currentAnalysisData = null;
    }
    
    // Gérer les événements de navigation dans l'historique
    window.addEventListener('popstate', function(event) {
        const parcelId = event.state?.parcelId || getParcelIdFromUrl();
        if (parcelId && parcelId !== currentSelectedParcelId) {
            loadParcelData(parcelId);
        }
    });
    
    // Intercepter les appels AJAX pour s'assurer que les bonnes données sont utilisées
    const originalFetch = window.fetch;
    window.fetch = function(...args) {
        const url = args[0];
        
        // Si c'est un appel pour récupérer l'analyse d'une parcelle
        if (typeof url === 'string' && url.includes('/anacarde/parcels/') && url.includes('/latest_analysis')) {
            console.log('Interception de l\'appel AJAX pour l\'analyse de parcelle:', url);
            
            // Extraire l'ID de parcelle de l'URL
            const parcelIdMatch = url.match(/\/anacarde\/parcels\/(\d+)\/latest_analysis/);
            if (parcelIdMatch && parcelIdMatch[1]) {
                const parcelId = parcelIdMatch[1];
                console.log('Récupération des données pour la parcelle ID:', parcelId);
                
                // Vérifier si nous avons déjà les données en cache et si c'est la parcelle actuelle
                if (window.parcelSpecificData[parcelId] && currentSelectedParcelId === parcelId) {
                    console.log('Utilisation des données en cache pour la parcelle:', parcelId);
                }
            }
        }
        
        // Procéder avec l'appel AJAX normal
        return originalFetch.apply(this, args);
    };
    
    // Exposer certaines fonctions au scope global pour le débogage
    window.parcelIsolation = {
        loadParcelData,
        updateSelectedParcelUI,
        cleanupInterfaceBeforeParcelSwitch
    };
    
    // Exposer showNoAnalysisState globalement pour app.js
    window.showNoAnalysisState = showNoAnalysisState;
})();
