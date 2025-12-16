/**
 * Module de visualisation et d'analyse pour l'analyse temporelle des indices
 * Ce module implémente les graphiques et le calcul du score de risque multi-factoriel
 */

(function() {
    // Constantes pour l'analyse
    const FAVORABLE_TEMP_MIN = 22.0; // Température minimale favorable à l'anthracnose
    const FAVORABLE_TEMP_MAX = 32.0; // Température maximale favorable à l'anthracnose
    const FAVORABLE_HUMIDITY = 90.0;  // Seuil d'humidité favorable à l'anthracnose
    const NDVI_HEALTHY_THRESHOLD = 0.4; // Seuil de NDVI pour une végétation saine
    
    // Références aux graphiques (exposées globalement pour permettre la réinitialisation)
    window.ndviNdwiChart = null;
    window.temporalAnthracnoseChart = null;
    
    /**
     * Initialise les graphiques de l'analyse temporelle
     * Cette fonction est appelée quand l'onglet devient actif ou après une nouvelle analyse
     * 
     * @param {Object} data Données d'analyse temporelle de l'API (optionnel)
     */
    function initTemporalCharts(data) {
        console.log("Initialisation des graphiques d'analyse temporelle", data ? "avec données réelles" : "sans données");
        
        // Utiliser les données fournies ou récupérer celles de la fenêtre
        const analysisData = data || window.temporalAnalysisData;
        
        if (analysisData && analysisData.success) {
            // Nous avons des données réelles, utilisons-les
            console.log("Utilisation des données réelles pour les graphiques");
            
            // Initialiser le graphique NDVI/NDWI avec les données réelles
            if (window.ndviNdwiChart) {
                window.ndviNdwiChart.destroy();
                window.ndviNdwiChart = null;
            }
            const ndviNdwiCanvas = document.getElementById('temporal-ndvi-ndwi-chart');
            if (ndviNdwiCanvas) {
                createNdviNdwiChart(ndviNdwiCanvas, analysisData.data);
            }
            
            // Initialiser le graphique des conditions favorables à l'anthracnose
            if (window.temporalAnthracnoseChart) {
                window.temporalAnthracnoseChart.destroy();
                window.temporalAnthracnoseChart = null;
            }
            const anthracnoseCanvas = document.getElementById('temporal-anthracnose-conditions-chart');
            if (anthracnoseCanvas) {
                createAnthracnoseConditionsChart(anthracnoseCanvas, analysisData.data);
            }
            
            // Initialiser les jauges de facteurs de risque
            initRiskFactorGauges();
            
            // Mettre à jour les jauges et le score
            if (analysisData.risk_scores) {
                updateRiskFactorGauges(analysisData.risk_scores);
                const globalScore = Math.round(analysisData.risk_scores.global * 100 / 3);
                updateRiskScoreDisplay(globalScore);
                generateRecommendation(globalScore, analysisData.risk_scores);
                updateKPIs(analysisData);
            }
        } else {
            // CORRECTION: NE JAMAIS UTILISER DE DONNÉES DE DÉMONSTRATION
            console.warn('⚠️ Aucune donnée réelle disponible - Affichage d\'un message d\'attente');
            console.log('Les graphiques seront créés automatiquement via updateTemporalCharts() quand des données réelles seront disponibles');
            
            // Afficher un message d'attente au lieu de générer de fausses données
            const messageHTML = `
                <div style="padding: 40px; text-align: center; color: #666;">
                    <i class="fas fa-chart-line" style="font-size: 48px; margin-bottom: 20px; color: #ccc;"></i>
                    <h4>Données d'analyse temporelle en attente</h4>
                    <p>Sélectionnez une parcelle déjà analysée pour voir les graphiques avec des données réelles.</p>
                </div>
            `;
            
            const ndviNdwiCanvas = document.getElementById('temporal-ndvi-ndwi-chart');
            if (ndviNdwiCanvas && ndviNdwiCanvas.parentElement) {
                ndviNdwiCanvas.parentElement.innerHTML = messageHTML;
            }
            
            // Initialiser les jauges de facteurs de risque
            initRiskFactorGauges();
            
            // NE PAS remplir avec des données de démonstration - attendre les données réelles
            console.log('En attente de données réelles via updateTemporalCharts()');
        }
    }
    
    /**
     * Crée le graphique d'évolution des indices NDVI/NDWI
     * @param {HTMLCanvasElement} canvas - Élément canvas pour le graphique
     * @param {Array} realData - Données réelles provenant de l'API (optionnel)
     */
    function createNdviNdwiChart(canvas, realData) {
        if (!canvas) return;
        
        // Vérifier si nous avons des données réelles
        const data = realData && realData.length > 0 ? realData : [];
        
        if (data.length === 0) {
            // Afficher un message au lieu de données fictives
            console.warn('Aucune donnée réelle disponible pour le graphique NDVI/NDWI');
            const parent = canvas.parentElement;
            if (parent) {
                let messageDiv = document.getElementById('temporal-no-data-message');
                if (!messageDiv) {
                    messageDiv = document.createElement('div');
                    messageDiv.id = 'temporal-no-data-message';
                    messageDiv.className = 'alert alert-info text-center';
                    messageDiv.innerHTML = '<i class="fas fa-satellite"></i> <strong>Données réelles en attente...</strong><br>Lancez une analyse de parcelle pour obtenir les séries temporelles NDVI/NDWI depuis Google Earth Engine.';
                    parent.insertBefore(messageDiv, canvas);
                }
                canvas.style.display = 'none';
            }
            return;
        }
        
        // Supprimer le message s'il existe et afficher le canvas
        const noDataMsg = document.getElementById('temporal-no-data-message');
        if (noDataMsg) noDataMsg.remove();
        canvas.style.display = 'block';
        
        console.log('Création du graphique NDVI/NDWI avec', data.length, 'points de données RÉELLES');
        
        const dates = data.map(d => d.date);
        const ndviValues = data.map(d => d.ndvi);
        const ndwiValues = data.map(d => d.ndwi);
        
        // Créer le graphique avec Chart.js
        window.ndviNdwiChart = new Chart(canvas, {
            type: 'line',
            data: {
                labels: dates,
                datasets: [
                    {
                        label: 'NDVI',
                        data: ndviValues,
                        borderColor: 'rgb(75, 192, 192)',
                        backgroundColor: 'rgba(75, 192, 192, 0.1)',
                        fill: true,
                        tension: 0.4,
                        yAxisID: 'y'
                    },
                    {
                        label: 'NDWI',
                        data: ndwiValues,
                        borderColor: 'rgb(54, 162, 235)',
                        backgroundColor: 'rgba(54, 162, 235, 0.1)',
                        fill: true,
                        tension: 0.4,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: {
                        title: {
                            display: true,
                            text: 'Date'
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        title: {
                            display: true,
                            text: 'NDVI'
                        },
                        suggestedMin: 0,
                        suggestedMax: 1
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        title: {
                            display: true,
                            text: 'NDWI'
                        },
                        suggestedMin: -1,
                        suggestedMax: 0,
                        grid: {
                            drawOnChartArea: false
                        }
                    }
                }
            }
        });
        
        console.log("Graphique NDVI/NDWI créé avec succès");
    }
    
    /**
     * Crée le graphique des conditions favorables à l'anthracnose
     * @param {HTMLCanvasElement} canvas - Élément canvas pour le graphique
     * @param {Array} realData - Données réelles provenant de l'API (optionnel)
     */
    function createAnthracnoseConditionsChart(canvas, realData) {
        if (!canvas) return;
        
        // Vérifier si nous avons des données réelles
        const data = realData && realData.length > 0 ? realData : [];
        
        if (data.length === 0) {
            console.warn('Aucune donnée réelle disponible pour le graphique des conditions anthracnose');
            const parent = canvas.parentElement;
            if (parent) {
                let messageDiv = document.getElementById('anthracnose-no-data-message');
                if (!messageDiv) {
                    messageDiv = document.createElement('div');
                    messageDiv.id = 'anthracnose-no-data-message';
                    messageDiv.className = 'alert alert-info text-center';
                    messageDiv.innerHTML = '<i class="fas fa-cloud-sun"></i> <strong>Données météo réelles en attente...</strong><br>Les conditions favorables à l\'anthracnose seront calculées après l\'analyse.';
                    parent.insertBefore(messageDiv, canvas);
                }
                canvas.style.display = 'none';
            }
            return;
        }
        
        // Supprimer le message s'il existe et afficher le canvas
        const noDataMsg = document.getElementById('anthracnose-no-data-message');
        if (noDataMsg) noDataMsg.remove();
        canvas.style.display = 'block';
        
        console.log('Création du graphique conditions anthracnose avec', data.length, 'points de données RÉELLES');
        
        const dates = data.map(d => d.date);
        
        // Calculer les conditions favorables à l'anthracnose à partir des données réelles
        const favorableConditions = data.map(d => {
            const isFavorable = d.humidity > FAVORABLE_HUMIDITY && 
                               d.temperature > FAVORABLE_TEMP_MIN && 
                               d.temperature < FAVORABLE_TEMP_MAX;
            return isFavorable ? 1 : 0;
        });
        
        const humidity = data.map(d => d.humidity);
        const temperature = data.map(d => d.temperature);
        
        // Créer le graphique
        window.temporalAnthracnoseChart = new Chart(canvas, {
            type: 'bar',
            data: {
                labels: dates,
                datasets: [
                    {
                        label: 'Conditions favorables',
                        data: favorableConditions,
                        backgroundColor: 'rgba(255, 99, 132, 0.7)',
                        borderColor: 'rgba(255, 99, 132, 1)',
                        borderWidth: 1,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Humidité (%)',
                        data: humidity,
                        type: 'line',
                        borderColor: 'rgba(75, 192, 192, 1)',
                        backgroundColor: 'transparent',
                        tension: 0.4,
                        yAxisID: 'y1'
                    },
                    {
                        label: 'Température (°C)',
                        data: temperature,
                        type: 'line',
                        borderColor: 'rgba(255, 159, 64, 1)',
                        backgroundColor: 'transparent',
                        tension: 0.4,
                        yAxisID: 'y2'
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        min: 0,
                        max: 1,
                        ticks: {
                            callback: function(value) {
                                return value === 1 ? 'Oui' : 'Non';
                            }
                        },
                        title: {
                            display: true,
                            text: 'Conditions favorables'
                        }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        min: 40,
                        max: 100,
                        title: {
                            display: true,
                            text: 'Humidité (%)'
                        },
                        grid: {
                            drawOnChartArea: false
                        }
                    },
                    y2: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        min: 15,
                        max: 40,
                        title: {
                            display: true,
                            text: 'Température (°C)'
                        },
                        grid: {
                            drawOnChartArea: false
                        }
                    }
                }
            }
        });
        
        console.log("Graphique des conditions favorables à l'anthracnose créé avec succès");
    }
    
    /**
     * Initialise les jauges de facteurs de risque
     */
    function initRiskFactorGauges() {
        // Liste des facteurs à initialiser
        const factors = ['ndvi', 'ndwi', 'weather', 'trend'];
        
        // Initialiser chaque jauge
        factors.forEach(factor => {
            const gauge = document.getElementById(`${factor}-factor-gauge`);
            if (gauge) {
                gauge.style.width = '0%';
            }
            
            const score = document.getElementById(`${factor}-factor-score`);
            if (score) {
                score.textContent = '0/3';
            }
        });
    }
    
    /**
     * Met à jour les jauges de facteurs de risque avec les scores calculés
     */
    function updateRiskFactorGauges(scores) {
        if (!scores) return;
        
        // Si on reçoit chartData au lieu de scores, calculer d'abord les scores
        if (scores.timeSeries || scores.data) {
            console.log('updateRiskFactorGauges: Calcul des scores à partir des données...');
            scores = calculateRiskFactorsFromData(scores);
        }
        
        console.log('updateRiskFactorGauges: Scores utilisés:', scores);
        
        // Liste des facteurs à mettre à jour
        const factors = ['ndvi', 'ndwi', 'weather', 'trend'];
        
        // Mettre à jour chaque facteur
        factors.forEach(factor => {
            if (scores[factor] !== undefined) {
                console.log(`Mise à jour de la jauge ${factor}: score=${scores[factor]}`);
                
                const gauge = document.getElementById(`${factor}-factor-gauge`);
                if (gauge) {
                    // Calculer le pourcentage (minimum 2% pour visibilité même à 0)
                    const percentage = scores[factor] === 0 ? 2 : (scores[factor] / 3) * 100;
                    gauge.style.width = `${percentage}%`;
                    gauge.style.transition = 'width 0.5s ease, background-color 0.5s ease';
                    
                    // Définir la couleur en fonction du score
                    if (scores[factor] === 0) {
                        gauge.style.backgroundColor = '#9e9e9e'; // Gris moyen pour score 0
                    } else if (scores[factor] <= 1) {
                        gauge.style.backgroundColor = '#4caf50'; // Vert
                    } else if (scores[factor] === 2) {
                        gauge.style.backgroundColor = '#ff9800'; // Orange
                    } else {
                        gauge.style.backgroundColor = '#f44336'; // Rouge
                    }
                    console.log(`✅ Jauge ${factor} mise à jour: ${percentage}% (score: ${scores[factor]})`);
                } else {
                    console.error(`❌ Élément ${factor}-factor-gauge introuvable dans le DOM`);
                }
                
                // Mettre à jour le texte du score
                const scoreElement = document.getElementById(`${factor}-factor-score`);
                if (scoreElement) {
                    scoreElement.textContent = `${scores[factor]}/3`;
                    console.log(`✅ Score ${factor} affiché: ${scores[factor]}/3`);
                } else {
                    console.error(`❌ Élément ${factor}-factor-score introuvable dans le DOM`);
                }
            } else {
                console.warn(`⚠️ Score pour ${factor} non défini:`, scores[factor]);
            }
        });
        
        console.log('✅ Jauges de facteurs de risque mises à jour');
    }
    
    /**
     * Calcule les scores de risque individuels à partir des données réelles
     * @param {Object} chartData - Données brutes (timeSeries et weatherData)
     * @returns {Object} Scores calculés pour chaque facteur
     */
    function calculateRiskFactorsFromData(chartData) {
        console.log('🧮 Calcul des facteurs de risque à partir des données...', chartData);
        
        if (!chartData || (!chartData.timeSeries && !chartData.data)) {
            console.warn('Données insuffisantes pour le calcul des facteurs de risque');
            return { ndvi: 0, ndwi: 0, weather: 0, trend: 0, global: 0 };
        }
        
        const timeSeries = chartData.timeSeries || [];
        const weatherData = chartData.data || [];
        
        let scores = { ndvi: 0, ndwi: 0, weather: 0, trend: 0, global: 0 };
        
        // 1. Évaluer la tendance NDVI
        if (timeSeries.length >= 2) {
            // CORRECTION: Vérifier que les données existent avant le calcul
            const firstNdvi = timeSeries[0].ndvi;
            const lastNdvi = timeSeries[timeSeries.length - 1].ndvi;
            
            if (firstNdvi !== undefined && firstNdvi !== null && lastNdvi !== undefined && lastNdvi !== null) {
                const ndviTrend = (lastNdvi - firstNdvi) / timeSeries.length;
                
                console.log('Tendance NDVI:', ndviTrend, 'Premier:', firstNdvi, 'Dernier:', lastNdvi);
                
                if (ndviTrend < -0.1) {
                    scores.ndvi = 3; // Forte baisse - risque élevé
                } else if (ndviTrend < -0.05) {
                    scores.ndvi = 2; // Baisse modérée - risque modéré
                } else if (ndviTrend < 0) {
                    scores.ndvi = 1; // Légère baisse - risque faible
                } else {
                    scores.ndvi = 0; // Stable ou en hausse - pas de risque
                }
            } else {
                console.warn('Données NDVI manquantes dans la timeSeries');
                scores.ndvi = null; // Données manquantes
            }
        } else {
            console.warn('Pas assez de données timeSeries pour calculer la tendance NDVI');
            scores.ndvi = null; // Données insuffisantes
        }
        
        // 2. Évaluer la tendance NDWI
        if (timeSeries.length >= 2) {
            // CORRECTION: Vérifier que les données existent avant le calcul
            const firstNdwi = timeSeries[0].ndwi;
            const lastNdwi = timeSeries[timeSeries.length - 1].ndwi;
            
            if (firstNdwi !== undefined && firstNdwi !== null && lastNdwi !== undefined && lastNdwi !== null) {
                const ndwiTrend = (lastNdwi - firstNdwi) / timeSeries.length;
                
                console.log('Tendance NDWI:', ndwiTrend, 'Premier:', firstNdwi, 'Dernier:', lastNdwi);
                
                if (ndwiTrend < -0.06) {
                    scores.ndwi = 3; // Forte baisse - risque élevé
                } else if (ndwiTrend < -0.03) {
                    scores.ndwi = 2; // Baisse modérée - risque modéré
                } else if (ndwiTrend < 0) {
                    scores.ndwi = 1; // Légère baisse - risque faible
                } else {
                    scores.ndwi = 0; // Stable ou en hausse - pas de risque
                }
            } else {
                console.warn('Données NDWI manquantes dans la timeSeries');
                scores.ndwi = null; // Données manquantes
            }
        } else {
            console.warn('Pas assez de données timeSeries pour calculer la tendance NDWI');
            scores.ndwi = null; // Données insuffisantes
        }
        
        // 3. Évaluer les conditions météo favorables à l'anthracnose
        if (weatherData.length > 0) {
            const favorableDays = weatherData.filter(d => {
                const temp = d.temperature !== undefined ? d.temperature : d.temp_avg;
                const hum = d.humidity !== undefined ? d.humidity : d.humidity_pct;
                return temp >= FAVORABLE_TEMP_MIN && 
                       temp <= FAVORABLE_TEMP_MAX && 
                       hum >= FAVORABLE_HUMIDITY;
            }).length;
            
            const favorableDaysPct = favorableDays / weatherData.length;
            
            console.log('Jours favorables:', favorableDays, '/', weatherData.length, '=', favorableDaysPct);
            
            if (favorableDaysPct > 0.5) {
                scores.weather = 3; // Plus de 50% des jours sont favorables - risque élevé
            } else if (favorableDaysPct > 0.25) {
                scores.weather = 2; // 25-50% des jours sont favorables - risque modéré
            } else if (favorableDaysPct > 0) {
                scores.weather = 1; // Quelques jours favorables - risque faible
            } else {
                scores.weather = 0; // Aucun jour favorable - pas de risque
            }
        } else {
            console.warn('Pas de données météo pour calculer le score weather');
        }
        
        // 4. Évaluer la cohérence des tendances (baisse simultanée NDVI et NDWI)
        if (timeSeries.length >= 2) {
            const ndviValues = timeSeries.map(d => d.ndvi || 0);
            const ndwiValues = timeSeries.map(d => d.ndwi || 0);
            
            // Calculer une corrélation simplifiée
            const avgNdvi = ndviValues.reduce((a, b) => a + b, 0) / ndviValues.length;
            const avgNdwi = ndwiValues.reduce((a, b) => a + b, 0) / ndwiValues.length;
            
            let covariance = 0;
            let varNdvi = 0;
            let varNdwi = 0;
            
            for (let i = 0; i < timeSeries.length; i++) {
                const ndviDiff = ndviValues[i] - avgNdvi;
                const ndwiDiff = ndwiValues[i] - avgNdwi;
                covariance += ndviDiff * ndwiDiff;
                varNdvi += ndviDiff * ndviDiff;
                varNdwi += ndwiDiff * ndwiDiff;
            }
            
            // Calculer le coefficient de corrélation
            const correlation = varNdvi > 0 && varNdwi > 0 
                ? covariance / Math.sqrt(varNdvi * varNdwi) 
                : 0;
            
            console.log('Corrélation NDVI/NDWI:', correlation.toFixed(3));
            
            // Vérifier si la corrélation est valide (pas NaN)
            if (isNaN(correlation)) {
                console.warn('Corrélation invalide (NaN) - variance trop faible');
                scores.trend = 0;
            } else if (correlation > 0.7) {
                scores.trend = 3; // Forte corrélation positive - risque élevé
            } else if (correlation > 0.4) {
                scores.trend = 2; // Corrélation modérée - risque modéré
            } else if (correlation > 0.2) {
                scores.trend = 1; // Faible corrélation - risque faible
            } else {
                scores.trend = 0; // Pas de corrélation significative
            }
        } else {
            console.warn('Pas assez de données timeSeries pour calculer la corrélation');
        }
        
        // Calculer le score global (moyenne pondérée)
        scores.global = (scores.ndvi * 0.3 + scores.ndwi * 0.2 + scores.weather * 0.3 + scores.trend * 0.2);
        
        console.log('✅ Scores calculés:', scores);
        return scores;
    }
    
    /**
     * Calcule le score de risque global basé sur les facteurs individuels
     */
    function calculateRiskScore(scores) {
        if (!scores) return 0;
        
        // Si on reçoit chartData au lieu de scores, calculer d'abord les scores
        if (scores.timeSeries || scores.data) {
            scores = calculateRiskFactorsFromData(scores);
        }
        
        // Pondération des facteurs
        const weights = {
            ndvi: 0.3,
            ndwi: 0.2,
            weather: 0.3,
            trend: 0.2
        };
        
        // Calculer le score pondéré
        let totalScore = 0;
        let totalWeight = 0;
        
        Object.keys(weights).forEach(factor => {
            if (scores[factor] !== undefined) {
                totalScore += scores[factor] * weights[factor];
                totalWeight += weights[factor];
            }
        });
        
        // Normaliser sur 100
        return Math.round((totalScore / totalWeight) * (100 / 3));
    }
    
    /**
     * Met à jour l'affichage du score de risque
     */
    function updateRiskScoreDisplay(score) {
        // Mettre à jour le texte du score
        const scoreElement = document.getElementById('temporal-risk-score');
        if (scoreElement) {
            scoreElement.textContent = `${score}%`;
            
            // Définir la couleur en fonction du score
            if (score < 40) {
                scoreElement.style.color = '#4caf50'; // Vert
            } else if (score < 70) {
                scoreElement.style.color = '#ff9800'; // Orange
            } else {
                scoreElement.style.color = '#f44336'; // Rouge
            }
        }
        
        // Mettre à jour la jauge de risque
        const gaugeElement = document.getElementById('risk-gauge-fill');
        if (gaugeElement) {
            gaugeElement.style.width = `${score}%`;
        }
    }
    
    /**
     * Génère une recommandation basée sur le score de risque et les facteurs
     */
    function generateRecommendation(score, factors) {
        let recommendation = '';
        
        if (score >= 70) {
            recommendation = 'RISQUE ÉLEVÉ: Appliquez immédiatement un traitement fongicide préventif. Surveillez attentivement l\'évolution de la situation et envisagez l\'application d\'un traitement curatif si des symptômes d\'anthracnose sont déjà visibles.';
        } else if (score >= 40) {
            recommendation = 'RISQUE MODÉRÉ: Surveillez attentivement votre plantation. Les conditions sont partiellement favorables au développement de l\'anthracnose. Envisagez un traitement préventif si la tendance se maintient.';
        } else {
            recommendation = 'RISQUE FAIBLE: Maintenez une surveillance régulière. Les conditions actuelles ne sont pas particulièrement favorables au développement de l\'anthracnose.';
        }
        
        // Ajouter des conseils spécifiques basés sur les facteurs individuels
        if (factors.ndvi >= 2) {
            recommendation += ' La dégradation de l\'indice NDVI indique un possible stress des plantes.';
        }
        
        if (factors.weather >= 2) {
            recommendation += ' Les conditions météorologiques récentes sont favorables au développement de l\'anthracnose.';
        }
        
        // Mettre à jour l'élément de recommandation
        const recommendationElement = document.getElementById('temporal-recommendation-text');
        if (recommendationElement) {
            recommendationElement.textContent = recommendation;
            
            // Mettre à jour la couleur de fond en fonction du risque
            const recommendationBox = recommendationElement.parentElement;
            if (recommendationBox) {
                if (score >= 70) {
                    recommendationBox.style.backgroundColor = '#ffebee';
                    recommendationBox.style.borderLeftColor = '#f44336';
                } else if (score >= 40) {
                    recommendationBox.style.backgroundColor = '#fff8e1';
                    recommendationBox.style.borderLeftColor = '#ff9800';
                } else {
                    recommendationBox.style.backgroundColor = '#e8f5e9';
                    recommendationBox.style.borderLeftColor = '#4caf50';
                }
            }
        }
        
        return recommendation;
    }
    
    /**
     * @deprecated Cette fonction est OBSOLÈTE - les données doivent provenir de l'API réelle
     * Affiche un message demandant à l'utilisateur de lancer une analyse
     */
    /**
     * @deprecated fillTemporalAnalysisWithDemoData est OBSOLÈTE et a été SUPPRIMÉE
     * Les données doivent TOUJOURS être réelles (Google Earth Engine + NASA POWER)
     */
    
    /**
     * Met à jour les indicateurs clés de performance (KPI) avec des données RÉELLES
     * @param {Object} analysisData - Données d'analyse temporelle provenant de l'API
     */
    function updateKPIs(analysisData) {
        console.log('Mise à jour des KPIs avec:', analysisData);
        
        // Vérifier qu'on a les données nécessaires
        const weatherData = analysisData.data || [];
        const timeSeries = analysisData.timeSeries || [];
        
        if (weatherData.length === 0 && timeSeries.length === 0) {
            console.warn('Pas de données réelles pour les KPI');
            
            // Afficher des valeurs "En attente"
            const elements = [
                ['ndvi-trend-value', 'ndvi-trend-indicator', '--', 'Lancez une analyse pour obtenir les données réelles'],
                ['ndwi-trend-value', 'ndwi-trend-indicator', '--', 'Lancez une analyse pour obtenir les données réelles'],
                ['favorable-days-value', 'favorable-days-indicator', '--', 'Données météo réelles requises'],
                ['water-stress-value', 'water-stress-indicator', '--', 'Analyse satellite requise']
            ];
            
            elements.forEach(([valueId, indicatorId, value, message]) => {
                const valueEl = document.getElementById(valueId);
                const indicatorEl = document.getElementById(indicatorId);
                if (valueEl) {
                    valueEl.textContent = value;
                    valueEl.style.color = '#9e9e9e';
                }
                if (indicatorEl) {
                    indicatorEl.textContent = message;
                }
            });
            return;
        }
        
        console.log('✅ Mise à jour des KPI avec données RÉELLES:', {
            timeSeriesPoints: timeSeries.length,
            weatherDays: weatherData.length
        });
        
        // Calculer les tendances NDVI/NDWI à partir des time series
        if (timeSeries.length >= 2) {
            const firstHalf = timeSeries.slice(0, Math.floor(timeSeries.length / 2));
            const secondHalf = timeSeries.slice(Math.floor(timeSeries.length / 2));
            
            // Calcul de la tendance NDVI réelle
            const avgNdviFirst = firstHalf.reduce((sum, d) => sum + (d.ndvi || 0), 0) / firstHalf.length;
            const avgNdviSecond = secondHalf.reduce((sum, d) => sum + (d.ndvi || 0), 0) / secondHalf.length;
            const ndviTrend = (avgNdviSecond - avgNdviFirst).toFixed(3);
            
            const ndviTrendElement = document.getElementById('ndvi-trend-value');
            const ndviTrendIndicator = document.getElementById('ndvi-trend-indicator');
            if (ndviTrendElement && ndviTrendIndicator) {
                ndviTrendElement.textContent = ndviTrend;
                
                if (ndviTrend < -0.05) {
                    ndviTrendElement.style.color = '#f44336';
                    ndviTrendIndicator.textContent = "Diminution significative - Risque élevé";
                } else if (ndviTrend < 0) {
                    ndviTrendElement.style.color = '#ff9800';
                    ndviTrendIndicator.textContent = "Légère diminution - Surveillance recommandée";
                } else {
                    ndviTrendElement.style.color = '#4caf50';
                    ndviTrendIndicator.textContent = "Stable ou en augmentation - Bon signe";
                }
            }
            
            // Calcul de la tendance NDWI réelle
            const avgNdwiFirst = firstHalf.reduce((sum, d) => sum + (d.ndwi || 0), 0) / firstHalf.length;
            const avgNdwiSecond = secondHalf.reduce((sum, d) => sum + (d.ndwi || 0), 0) / secondHalf.length;
            const ndwiTrend = (avgNdwiSecond - avgNdwiFirst).toFixed(3);
            
            const ndwiTrendElement = document.getElementById('ndwi-trend-value');
            const ndwiTrendIndicator = document.getElementById('ndwi-trend-indicator');
            if (ndwiTrendElement && ndwiTrendIndicator) {
                ndwiTrendElement.textContent = ndwiTrend;
                
                if (ndwiTrend < -0.05) {
                    ndwiTrendElement.style.color = '#f44336';
                    ndwiTrendIndicator.textContent = "Diminution significative - Stress hydrique possible";
                } else if (ndwiTrend < 0) {
                    ndwiTrendElement.style.color = '#ff9800';
                    ndwiTrendIndicator.textContent = "Légère diminution - Surveillez l'irrigation";
                } else {
                    ndwiTrendElement.style.color = '#4caf50';
                    ndwiTrendIndicator.textContent = "Stable ou en augmentation - Bonne hydratation";
                }
            }
            
            // Stress hydrique (basé sur le NDWI moyen)
            const waterStressElement = document.getElementById('water-stress-value');
            const waterStressIndicator = document.getElementById('water-stress-indicator');
            if (waterStressElement && waterStressIndicator) {
                const avgNdwi = timeSeries.reduce((sum, d) => sum + (d.ndwi || 0), 0) / timeSeries.length;
                const stress = Math.max(0, Math.min(100, Math.round((1 - (avgNdwi + 1) / 2) * 100)));
                
                waterStressElement.textContent = `${stress}%`;
                
                // Seuils corrigés pour correspondre à health_status_generator.py
                // NDWI >= -0.3 (stress <= 35%) → faible
                // -0.5 <= NDWI < -0.3 (35% < stress <= 75%) → modéré
                // NDWI < -0.5 (stress > 75%) → élevé
                if (stress > 75) {
                    waterStressElement.style.color = '#f44336';
                    waterStressIndicator.textContent = "Stress hydrique élevé - Irrigation recommandée";
                } else if (stress > 35) {
                    waterStressElement.style.color = '#ff9800';
                    waterStressIndicator.textContent = "Stress hydrique modéré - Surveillance recommandée";
                } else {
                    waterStressElement.style.color = '#4caf50';
                    waterStressIndicator.textContent = "Stress hydrique faible - Bonne condition";
                }
            }
        }
        
        // Jours favorables à l'anthracnose (calcul à partir des données météo)
        if (weatherData.length > 0) {
            const favorableDays = weatherData.filter(d => 
                d.humidity > FAVORABLE_HUMIDITY && 
                d.temperature > FAVORABLE_TEMP_MIN && 
                d.temperature < FAVORABLE_TEMP_MAX
            ).length;
            
            const favorableDaysElement = document.getElementById('favorable-days-value');
            const favorableDaysIndicator = document.getElementById('favorable-days-indicator');
            if (favorableDaysElement && favorableDaysIndicator) {
                favorableDaysElement.textContent = favorableDays;
                
                if (favorableDays > 15) {
                    favorableDaysElement.style.color = '#f44336';
                    favorableDaysIndicator.textContent = "Nombreux jours favorables - Risque élevé";
                } else if (favorableDays > 7) {
                    favorableDaysElement.style.color = '#ff9800';
                    favorableDaysIndicator.textContent = "Quelques jours favorables - Surveillance recommandée";
                } else {
                    favorableDaysElement.style.color = '#4caf50';
                    favorableDaysIndicator.textContent = "Peu de jours favorables - Risque faible";
                }
            }
        }
    }
    
    /**
     * @deprecated Cette fonction est OBSOLÈTE et ne doit plus être utilisée.
     * Les données temporelles doivent provenir de l'API réelle (Google Earth Engine + NASA POWER).
     * @returns {Array} Liste vide - aucune donnée fictive ne sera générée
     */
    function generateDemoData(days = 45) {
        console.warn('⚠️ generateDemoData() est OBSOLÈTE - Les données doivent être réelles');
        // Retourner une liste vide au lieu de données fictives
        return [];
    }
    
    /**
     * Met à jour les graphiques temporels avec des données existantes
     * @param {Object} data - Données d'analyse complètes de la parcelle
     */
    function updateTemporalCharts(data) {
        console.log('%c[TEMPORAL CHARTS]', 'color: purple; font-weight: bold', 'Mise à jour des graphiques');
        console.log('Données reçues:', data);
        
        if (!data) {
            console.error('❌ Aucune donnée fournie pour la mise à jour');
            return;
        }
        
        // Extraire time_series et weather_data
        const timeSeries = data.vegetation_data?.time_series || [];
        const weatherData = data.weather_data?.daily_data || [];
        
        console.log('📊 Time series (Sentinel-2):', timeSeries.length, 'points', timeSeries.slice(0, 2));
        console.log('🌤️ Weather data (NASA POWER):', weatherData.length, 'jours', weatherData.slice(0, 2));
        
        if (timeSeries.length === 0 && weatherData.length === 0) {
            console.error('❌ Données insuffisantes pour l\'analyse temporelle');
            console.log('Structure des données:', {
                hasVegetationData: !!data.vegetation_data,
                hasWeatherData: !!data.weather_data,
                vegetationKeys: data.vegetation_data ? Object.keys(data.vegetation_data) : [],
                weatherKeys: data.weather_data ? Object.keys(data.weather_data) : []
            });
            return;
        }
        
        // Préparer les données météo avec les bons noms de propriétés
        // IMPORTANT: Le backend envoie temp_avg/humidity_pct, on les mappe vers temperature/humidity
        const formattedWeatherData = weatherData.map(w => ({
            date: w.date,
            temperature: w.temp_avg !== undefined ? w.temp_avg : 25,
            humidity: w.humidity_pct !== undefined ? w.humidity_pct : 70,
            precipitation: w.precipitation_mm || 0,
            temp_max: w.temp_max,
            temp_min: w.temp_min
        }));
        
        console.log('✅ Données formatées:', {
            timeSeries: timeSeries.length,
            weatherData: formattedWeatherData.length,
            firstTimeSeries: timeSeries[0],
            firstWeather: formattedWeatherData[0]
        });
        
        // Mettre à jour le graphique NDVI/NDWI (utilise timeSeries uniquement)
        const ndviNdwiCanvas = document.getElementById('temporal-ndvi-ndwi-chart');
        console.log('Canvas NDVI/NDWI trouvé:', !!ndviNdwiCanvas);
        if (ndviNdwiCanvas) {
            if (window.ndviNdwiChart) {
                console.log('Destruction de l\'ancien graphique NDVI/NDWI');
                window.ndviNdwiChart.destroy();
            }
            console.log('🔨 Création du graphique NDVI/NDWI avec', timeSeries.length, 'points...');
            createNdviNdwiChart(ndviNdwiCanvas, timeSeries);
        } else {
            console.error('❌ Canvas temporal-ndvi-ndwi-chart introuvable dans le DOM');
        }
        
        // Mettre à jour le graphique des conditions anthracnose (utilise weatherData formatté)
        const anthracnoseCanvas = document.getElementById('temporal-anthracnose-conditions-chart');
        console.log('Canvas Anthracnose trouvé:', !!anthracnoseCanvas);
        if (anthracnoseCanvas) {
            if (window.temporalAnthracnoseChart) {
                console.log('Destruction de l\'ancien graphique anthracnose');
                window.temporalAnthracnoseChart.destroy();
            }
            console.log('🔨 Création du graphique anthracnose avec', formattedWeatherData.length, 'jours...');
            createAnthracnoseConditionsChart(anthracnoseCanvas, formattedWeatherData);
        } else {
            console.error('❌ Canvas temporal-anthracnose-conditions-chart introuvable dans le DOM');
        }
        
        // Préparer chartData pour les autres fonctions (KPIs et facteurs de risque)
        // Elles ont besoin des données météo avec temperature/humidity
        const chartData = {
            data: formattedWeatherData,
            timeSeries: timeSeries,
            riskData: data.risk_data || {}
        };
        
        // Calculer les scores de risque à partir des données réelles
        console.log('🎯 Calcul des scores de risque...');
        const riskScores = calculateRiskFactorsFromData(chartData);
        
        // Mettre à jour les jauges de facteurs de risque avec les scores calculés
        console.log('📊 Mise à jour des jauges de risque...');
        updateRiskFactorGauges(riskScores);
        
        // CORRECTION: Utiliser risque_anthracnose de la BD si disponible, sinon calculer
        let riskScore;
        if (data.risque_anthracnose !== undefined && data.risque_anthracnose !== null) {
            riskScore = Math.round(data.risque_anthracnose);
            console.log('🎲 Utilisation du score de risque de la BD:', riskScore);
        } else if (data.risk_data && data.risk_data.anthracnose_risk && data.risk_data.anthracnose_risk.risk_percentage !== undefined) {
            riskScore = Math.round(data.risk_data.anthracnose_risk.risk_percentage);
            console.log('🎲 Utilisation du score de risque de risk_data:', riskScore);
        } else {
            console.log('🎲 Calcul du score de risque global...');
            riskScore = calculateRiskScore(riskScores);
        }
        updateRiskScoreDisplay(riskScore);
        
        // Générer et afficher la recommandation
        console.log('💡 Génération de la recommandation...');
        generateRecommendation(riskScore, riskScores);
        
        // Mettre à jour les KPIs (utilise timeSeries pour NDVI/NDWI et weatherData pour les jours favorables)
        console.log('📈 Mise à jour des KPIs...');
        updateKPIs(chartData);
        
        console.log('✅ Graphiques temporels mis à jour avec succès');
    }
    
    // Exposer les fonctions nécessaires
    window.temporalCharts = {
        initTemporalCharts,
        createNdviNdwiChart,
        createAnthracnoseConditionsChart,
        calculateRiskFactorsFromData,  // Nouvelle fonction
        updateRiskFactorGauges,
        calculateRiskScore,
        updateRiskScoreDisplay,
        generateRecommendation,
        updateKPIs,
        updateTemporalCharts  // Nouvelle fonction exposée
    };
})();
