/**
 * Module d'analyse temporelle pour la détection de l'anthracnose sur l'anacardier
 * Ce module permet d'analyser l'évolution des indices NDVI/NDWI sur une période
 * et de calculer un score de risque basé sur l'analyse multi-factorielle
 */

(function() {
    // Configuration 
    const DEFAULT_ANALYSIS_DAYS = 45; // Période préférée par l'utilisateur (45 jours)
    const MIN_ANALYSIS_DAYS = 10; // Période minimale requise
    
    // Cache des données
    let temporalAnalysisData = null;
    let temporalCharts = {};
    
    // Initialiser les dates par défaut au chargement de la page
    document.addEventListener('DOMContentLoaded', initDateSelectors);
    
    /**
     * Initialise les sélecteurs de dates avec des valeurs par défaut
     */
    function initDateSelectors() {
        const startDateInput = document.getElementById('analysis-start-date');
        const endDateInput = document.getElementById('analysis-end-date');
        
        if (!startDateInput || !endDateInput) {
            console.warn("Sélecteurs de dates non trouvés dans le DOM");
            return;
        }
        
        // Définir la date de fin par défaut à aujourd'hui
        const endDate = new Date();
        
        // Définir la date de début par défaut à 45 jours avant aujourd'hui
        const startDate = new Date();
        startDate.setDate(startDate.getDate() - DEFAULT_ANALYSIS_DAYS);
        
        // Formater les dates au format YYYY-MM-DD pour les input date
        const formatDate = (date) => {
            const year = date.getFullYear();
            const month = String(date.getMonth() + 1).padStart(2, '0');
            const day = String(date.getDate()).padStart(2, '0');
            return `${year}-${month}-${day}`;
        };
        
        // Appliquer les valeurs aux champs de saisie
        startDateInput.value = formatDate(startDate);
        endDateInput.value = formatDate(endDate);
        
        // Ajouter des écouteurs d'événements pour valider les sélections
        startDateInput.addEventListener('change', validateDateRange);
        endDateInput.addEventListener('change', validateDateRange);
        
        console.log("Sélecteurs de dates initialisés avec succès");
    }
    
    /**
     * Valide que la plage de dates sélectionnée est valide
     */
    function validateDateRange() {
        const startDateInput = document.getElementById('analysis-start-date');
        const endDateInput = document.getElementById('analysis-end-date');
        
        if (!startDateInput || !endDateInput || !startDateInput.value || !endDateInput.value) {
            return;
        }
        
        const startDate = new Date(startDateInput.value);
        const endDate = new Date(endDateInput.value);
        
        // Vérifier que la date de début est avant la date de fin
        if (startDate > endDate) {
            alert("La date de début doit être antérieure à la date de fin");
            startDateInput.value = endDateInput.value;
            return;
        }
        
        // Calculer la différence en jours
        const diffTime = Math.abs(endDate - startDate);
        const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
        
        // Vérifier que la période est d'au moins 10 jours
        if (diffDays < MIN_ANALYSIS_DAYS) {
            alert(`La période d'analyse doit être d'au moins ${MIN_ANALYSIS_DAYS} jours pour des résultats fiables.`);
            
            // Ajuster la date de début pour respecter la période minimale
            startDate.setDate(endDate.getDate() - MIN_ANALYSIS_DAYS);
            startDateInput.value = startDate.toISOString().split('T')[0];
        }
    }
    
    /**
     * Initialise la gestion de l'onglet d'analyse temporelle
     */
    function initTemporalTab() {
        // Ajouter un écouteur d'événement pour le bouton d'onglet
        const temporalTabButton = document.getElementById('tab-temporal');
        if (temporalTabButton) {
            temporalTabButton.addEventListener('click', function() {
                // Masquer tous les contenus d'onglets
                const tabContents = document.querySelectorAll('.tab-content');
                tabContents.forEach(content => {
                    content.classList.remove('active');
                });
                
                // Retirer la classe active de tous les boutons d'onglets
                const tabButtons = document.querySelectorAll('.tab-button');
                tabButtons.forEach(button => {
                    button.classList.remove('active');
                });
                
                // Activer l'onglet d'analyse temporelle
                const temporalContent = document.getElementById('temporal-tab-content');
                if (temporalContent) {
                    temporalContent.classList.add('active');
                }
                
                // Marquer le bouton comme actif
                temporalTabButton.classList.add('active');
                
                // Note: Les graphiques seront mis à jour automatiquement
                // lorsque l'utilisateur cliquera sur une parcelle analysée
                console.log('Onglet Analyse temporelle activé - En attente de sélection de parcelle');
            });
        }
    }
    
    /**
     * Modifie le comportement du bouton d'analyse pour prendre en compte la période sélectionnée
     */
    function extendAnalyzeButton() {
        console.log("Début de l'extension du bouton d'analyse");
        // Trouver le bouton d'analyse existant
        const analyzeButton = document.getElementById('analyze-parcel-button');
        
        if (analyzeButton) {
            console.log("Bouton d'analyse trouvé, ajout du gestionnaire");
            // Sauvegarder la fonction originale
            const originalClickHandler = analyzeButton.onclick;
            
            // Remplacer par notre fonction étendue
            analyzeButton.onclick = function(event) {
                console.log("Clic sur le bouton d'analyse détecté");
                event.preventDefault(); // Empêcher la soumission du formulaire
                
                // Récupérer la période sélectionnée
                const startDateInput = document.getElementById('analysis-start-date');
                const endDateInput = document.getElementById('analysis-end-date');
                
                if (startDateInput && endDateInput && startDateInput.value && endDateInput.value) {
                    // Stocker la période dans une variable globale ou un attribut de données
                    window.selectedAnalysisPeriod = {
                        startDate: startDateInput.value,
                        endDate: endDateInput.value
                    };
                    
                    console.log("Période d'analyse détectée:", window.selectedAnalysisPeriod);
                } else {
                    console.error("Erreur: les champs de date sont manquants ou vides");
                }
                
                // Récupérer l'ID de la parcelle actuellement sélectionnée
                // Vérifier toutes les sources possibles pour l'ID de parcelle
                let parcelId = null;
                
                // Vérifier d'abord dans les variables globales
                if (window.currentParcelId) {
                    parcelId = window.currentParcelId;
                    console.log("ID de parcelle trouvé dans currentParcelId:", parcelId);
                } else if (window.selectedParcelId) {
                    parcelId = window.selectedParcelId;
                    console.log("ID de parcelle trouvé dans selectedParcelId:", parcelId);
                }
                
                // Si toujours pas trouvé, vérifier dans le formulaire
                if (!parcelId) {
                    const parcelForm = document.getElementById('parcel-analysis-form');
                    if (parcelForm && parcelForm.dataset && parcelForm.dataset.parcelId) {
                        parcelId = parcelForm.dataset.parcelId;
                        console.log("ID de parcelle trouvé dans le formulaire:", parcelId);
                    } else {
                        // Essayer de le trouver dans l'URL
                        const urlParams = new URLSearchParams(window.location.search);
                        if (urlParams.has('parcel_id')) {
                            parcelId = urlParams.get('parcel_id');
                            console.log("ID de parcelle trouvé dans l'URL:", parcelId);
                        }
                    }
                }
                
                // Détection ultime: rechercher sur toute la page
                if (!parcelId) {
                    const allElements = document.querySelectorAll('[data-parcel-id]');
                    if (allElements.length > 0) {
                        parcelId = allElements[0].dataset.parcelId;
                        console.log("ID de parcelle trouvé dans un élément avec attribut data-parcel-id:", parcelId);
                    }
                }
                
                // Exécuter le gestionnaire d'événement original (s'il existe)
                if (typeof originalClickHandler === 'function') {
                    console.log("Exécution du gestionnaire d'événement original");
                    originalClickHandler.call(this, event);
                }
                
                if (parcelId && window.selectedAnalysisPeriod) {
                    console.log(`Lancement de l'analyse temporelle pour la parcelle ${parcelId}`);
                    // Lancer l'analyse temporelle après l'analyse régulière
                    setTimeout(() => {
                        performTemporalAnalysis(parcelId, window.selectedAnalysisPeriod.startDate, window.selectedAnalysisPeriod.endDate);
                    }, 1000); // Attendre 1 seconde pour s'assurer que l'analyse régulière est terminée
                } else {
                    console.error("Impossible de lancer l'analyse temporelle: ID de parcelle ou période manquante", 
                                "Parcelle ID:", parcelId, "Période:", window.selectedAnalysisPeriod);
                }
            };
            console.log("Gestionnaire d'événements pour le bouton d'analyse remplacé avec succès");
        } else {
            console.error("Bouton d'analyse non trouvé! Vérifiez l'ID 'analyze-parcel-button'");
        }
    }
    
    /**
     * Effectue une analyse temporelle via l'API
     */
    function performTemporalAnalysis(parcelId, startDate, endDate) {
        // Afficher un indicateur de chargement
        document.getElementById('temporal-tab-content').innerHTML += '<div id="temporal-loading" class="loading-indicator">Analyse temporelle en cours...</div>';
        
        console.log(`Lancement de l'analyse temporelle pour la parcelle ${parcelId} du ${startDate} au ${endDate}`);
        
        // Appeler l'API d'analyse temporelle
        fetch('/api/temporal-analysis', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                parcel_id: parcelId,
                start_date: startDate,
                end_date: endDate
            })
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`Erreur HTTP: ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            console.log('Résultats analyse temporelle:', data);
            
            // Supprimer l'indicateur de chargement
            const loadingElem = document.getElementById('temporal-loading');
            if (loadingElem) loadingElem.remove();
            
            // Stocker les données pour utilisation ultérieure
            window.temporalAnalysisData = data;
            
            // Activer l'onglet d'analyse temporelle
            const temporalTabButton = document.getElementById('tab-temporal');
            if (temporalTabButton) {
                temporalTabButton.style.display = 'inline-block';
            }
            
            // Mettre à jour les graphiques avec les données réelles de l'analyse
            if (window.temporalCharts && typeof window.temporalCharts.updateTemporalCharts === 'function') {
                console.log('Mise à jour des graphiques temporels avec les données d\'analyse');
                window.temporalCharts.updateTemporalCharts(data);
            } else {
                console.error('updateTemporalCharts non disponible');
            }
            
            // Activer automatiquement l'onglet d'analyse temporelle
            document.getElementById('tab-temporal').click();
        })
        .catch(error => {
            console.error('Erreur lors de l\'analyse temporelle:', error);
            
            // Supprimer l'indicateur de chargement et afficher une erreur
            const loadingElem = document.getElementById('temporal-loading');
            if (loadingElem) {
                loadingElem.innerHTML = `<div class="error-message">Erreur: ${error.message}</div>`;
            }
        });
    }
    
    /**
     * Met à jour l'onglet Analyse temporelle avec les données d'analyse existantes
     * Appelée quand l'utilisateur clique sur une parcelle déjà analysée
     * @param {Object} data - Données d'analyse de la parcelle
     */
    function updateTemporalAnalysis(data) {
        console.log('%c[ANALYSE TEMPORELLE]', 'color: purple; font-weight: bold', 'Mise à jour avec données existantes');
        console.log('Données reçues:', data);
        console.log('Structure des données:', {
            hasData: !!data,
            hasVegetationData: !!data?.vegetation_data,
            hasWeatherData: !!data?.weather_data,
            vegetationKeys: data?.vegetation_data ? Object.keys(data.vegetation_data) : [],
            weatherKeys: data?.weather_data ? Object.keys(data.weather_data) : []
        });
        
        // Vérifier que nous avons les données nécessaires
        if (!data || !data.vegetation_data || !data.weather_data) {
            console.error('❌ Données incomplètes pour l\'analyse temporelle:', {
                hasData: !!data,
                hasVegetation: !!data?.vegetation_data,
                hasWeather: !!data?.weather_data
            });
            return;
        }
        
        console.log('✅ Données complètes détectées, stockage et mise à jour...');
        
        // Stocker les données
        temporalAnalysisData = data;
        
        // Mettre à jour les graphiques si le module est disponible
        if (window.temporalCharts && typeof window.temporalCharts.updateTemporalCharts === 'function') {
            console.log('🔧 Appel de window.temporalCharts.updateTemporalCharts...');
            window.temporalCharts.updateTemporalCharts(data);
        } else {
            console.error('❌ window.temporalCharts.updateTemporalCharts non disponible:', {
                hasTemporalCharts: !!window.temporalCharts,
                hasUpdateFunction: !!(window.temporalCharts?.updateTemporalCharts),
                type: typeof window.temporalCharts?.updateTemporalCharts
            });
            console.warn('Module temporalCharts non disponible');
        }
        
        // Mettre à jour le score de risque d'anthracnose
        updateTemporalRiskScore(data);
        
        // Mettre à jour la recommandation
        updateTemporalRecommendation(data);
    }
    
    /**
     * Met à jour le score de risque d'anthracnose dans l'interface
     * @param {Object} data - Données d'analyse
     */
    function updateTemporalRiskScore(data) {
        const riskScoreElement = document.getElementById('temporal-risk-score');
        const riskGaugeFillElement = document.getElementById('risk-gauge-fill');
        
        if (data.risk_data && data.risk_data.anthracnose_risk) {
            const risk = data.risk_data.anthracnose_risk;
            const riskPercentage = Math.round(risk.risk_percentage || 0);
            
            if (riskScoreElement) {
                riskScoreElement.textContent = `${riskPercentage}%`;
                
                // Changer la couleur selon le niveau de risque
                if (riskPercentage < 30) {
                    riskScoreElement.style.color = '#4caf50'; // Vert
                } else if (riskPercentage < 60) {
                    riskScoreElement.style.color = '#ff9800'; // Orange
                } else {
                    riskScoreElement.style.color = '#f44336'; // Rouge
                }
            }
            
            // Mettre à jour la jauge de risque
            if (riskGaugeFillElement) {
                riskGaugeFillElement.style.width = `${riskPercentage}%`;
            }
        }
    }
    
    /**
     * Met à jour la recommandation basée sur l'analyse temporelle
     * @param {Object} data - Données d'analyse
     */
    function updateTemporalRecommendation(data) {
        const recommendationElement = document.getElementById('temporal-recommendation-text');
        
        if (!recommendationElement) return;
        
        // Générer une recommandation basée sur les données
        let recommendation = '';
        
        if (data.recommendation) {
            recommendation = data.recommendation;
        } else if (data.risk_data && data.risk_data.anthracnose_risk) {
            const riskLevel = data.risk_data.anthracnose_risk.risk_level;
            
            if (riskLevel === 'FAIBLE') {
                recommendation = 'RISQUE FAIBLE: Maintenez une surveillance régulière. Les conditions actuelles ne sont pas particulièrement favorables au développement de l\'anthracnose.';
            } else if (riskLevel === 'MOYEN' || riskLevel === 'MODÉRÉ') {
                recommendation = 'RISQUE MODÉRÉ: Augmentez la fréquence de surveillance. Les conditions peuvent devenir favorables à l\'anthracnose. Préparez-vous à intervenir si nécessaire.';
            } else if (riskLevel === 'ÉLEVÉ') {
                recommendation = 'RISQUE ÉLEVÉ: Intervention recommandée. Les conditions sont favorables au développement de l\'anthracnose. Effectuez une inspection terrain et considérez un traitement préventif.';
            }
        }
        
        if (recommendation) {
            recommendationElement.textContent = recommendation;
        }
    }
    
    // Initialiser la gestion de l'onglet et du bouton d'analyse
    document.addEventListener('DOMContentLoaded', function() {
        initTemporalTab();
        extendAnalyzeButton();
        console.log("Initialisation de l'analyse temporelle terminée");
    });
    
    // Exposer les fonctions nécessaires
    window.temporalAnalysis = {
        initDateSelectors,
        validateDateRange,
        initTemporalTab,
        extendAnalyzeButton,
        performTemporalAnalysis
    };
    
    // Exposer updateTemporalAnalysis globalement pour parcel-isolation.js
    window.updateTemporalAnalysis = updateTemporalAnalysis;
})();
