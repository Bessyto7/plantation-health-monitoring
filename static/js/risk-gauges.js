/**
 * Module pour gérer les jauges de risques et l'analyse des facteurs de risque
 * pour les parcelles d'anacarde
 */

/**
 * Met à jour la jauge de risque d'anthracnose
 * AUCUNE DONNÉE PAR DÉFAUT - afficher "--" si pas de données réelles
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
            <div class="gauge-background"></div>
            <div class="gauge-fill" style="transform: rotate(0deg); background-color: #9E9E9E;"></div>
            <div class="gauge-cover">
                <div class="gauge-value">--</div>
                <div class="gauge-label">INCONNU</div>
            </div>
        `;
        riskDetails.textContent = 'Données non disponibles - lancez une analyse';
        riskDetails.style.color = '#9E9E9E';
        return;
    }
    
    const riskPercentage = anthracnoseRisk.risk_percentage;
    
    // Créer une jauge avec dégradé de couleur basé sur le niveau de risque
    const riskLevel = riskPercentage > 70 ? 'ÉLEVÉ' : (riskPercentage > 40 ? 'MOYEN' : 'FAIBLE');
    let riskColor;
    
    // Dégradé de couleur basé sur le pourcentage
    if (riskPercentage > 70) {
        riskColor = '#F44336'; // Rouge
    } else if (riskPercentage > 60) {
        riskColor = '#FF5722'; // Orange foncé
    } else if (riskPercentage > 50) {
        riskColor = '#FF9800'; // Orange
    } else if (riskPercentage > 40) {
        riskColor = '#FFC107'; // Ambre
    } else if (riskPercentage > 30) {
        riskColor = '#FFEB3B'; // Jaune
    } else if (riskPercentage > 20) {
        riskColor = '#CDDC39'; // Lime
    } else {
        riskColor = '#4CAF50'; // Vert
    }
    
    // Créer une jauge circulaire avec effet de dégradé
    gaugeContainer.innerHTML = `
        <div class="gauge-background"></div>
        <div class="gauge-fill" style="transform: rotate(${riskPercentage * 1.8}deg); background-color: ${riskColor};"></div>
        <div class="gauge-cover">
            <div class="gauge-value">${riskPercentage.toFixed(0)}%</div>
            <div class="gauge-label">${riskLevel}</div>
        </div>
    `;
    
    // Ajouter les détails du risque
    riskDetails.textContent = anthracnoseRisk.details || `Niveau de risque : ${riskLevel}`;
    riskDetails.style.color = riskColor;
    
    // Marquer l'onglet risque comme ayant du nouveau contenu
    if (typeof markTabAsNew === 'function') {
        markTabAsNew('risk');
    }
}

/**
 * Met à jour la jauge de santé générale
 * AUCUNE DONNÉE PAR DÉFAUT - afficher "--" si pas de données réelles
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
    if (!healthRisk || healthRisk.health_percentage === undefined || healthRisk.health_percentage === null) {
        gaugeContainer.innerHTML = `
            <div class="gauge-background"></div>
            <div class="gauge-fill" style="transform: rotate(0deg); background-color: #9E9E9E;"></div>
            <div class="gauge-cover">
                <div class="gauge-value">--</div>
                <div class="gauge-label">INCONNU</div>
            </div>
        `;
        healthDetails.textContent = 'Données non disponibles - lancez une analyse';
        healthDetails.style.color = '#9E9E9E';
        return;
    }
    
    // Pour la santé, une valeur élevée est bonne
    const healthScore = healthRisk.health_percentage;
    
    // Créer une jauge avec dégradé de couleur basé sur l'état de santé
    const healthLevel = healthScore > 80 ? 'EXCELLENT' : (healthScore > 60 ? 'BON' : (healthScore > 40 ? 'MOYEN' : 'MAUVAIS'));
    let healthColor;
    
    // Dégradé de couleur basé sur le pourcentage
    if (healthScore > 80) {
        healthColor = '#4CAF50'; // Vert
    } else if (healthScore > 70) {
        healthColor = '#8BC34A'; // Vert clair
    } else if (healthScore > 60) {
        healthColor = '#CDDC39'; // Lime
    } else if (healthScore > 50) {
        healthColor = '#FFEB3B'; // Jaune
    } else if (healthScore > 40) {
        healthColor = '#FFC107'; // Ambre
    } else if (healthScore > 30) {
        healthColor = '#FF9800'; // Orange
    } else {
        healthColor = '#F44336'; // Rouge
    }
    
    // Créer une jauge circulaire avec effet de dégradé
    gaugeContainer.innerHTML = `
        <div class="gauge-background"></div>
        <div class="gauge-fill" style="transform: rotate(${healthScore * 1.8}deg); background-color: ${healthColor};"></div>
        <div class="gauge-cover">
            <div class="gauge-value">${healthScore.toFixed(0)}%</div>
            <div class="gauge-label">${healthLevel}</div>
        </div>
    `;
    
    // Ajouter les détails de santé
    healthDetails.textContent = healthRisk.details || `État de santé : ${healthLevel}`;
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
    
    // Si pas de facteurs de risque, afficher un message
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

/**
 * Génère une liste de facteurs de risque basée sur les données météo et de végétation
 * @param {Object} weatherData - Données météorologiques
 * @param {Object} vegetationData - Données de végétation
 * @returns {Array} Liste des facteurs de risque
 */
function generateRiskFactors(weatherData, vegetationData) {
    const riskFactors = [];
    
    // Facteurs basés sur la météo
    if (weatherData && weatherData.summary) {
        const summary = weatherData.summary;
        
        // Température
        if (summary.avg_temperature > 32) {
            riskFactors.push({
                description: "Température moyenne supérieure à 32°C - Risque de stress thermique",
                severity: "medium"
            });
        } else if (summary.avg_temperature < 20) {
            riskFactors.push({
                description: "Température moyenne inférieure à 20°C - Ralentissement de la croissance",
                severity: "low"
            });
        }
        
        // Humidité
        if (summary.avg_humidity > 90) {
            riskFactors.push({
                description: "Humidité moyenne très élevée (>90%) - Risque important de maladies fongiques",
                severity: "high"
            });
        } else if (summary.avg_humidity > 80) {
            riskFactors.push({
                description: "Humidité moyenne élevée (>80%) - Conditions favorables à l'anthracnose",
                severity: "medium"
            });
        } else if (summary.avg_humidity < 50) {
            riskFactors.push({
                description: "Humidité moyenne faible (<50%) - Risque de stress hydrique",
                severity: "medium"
            });
        }
        
        // Précipitations
        if (summary.total_precipitation > 200) {
            riskFactors.push({
                description: "Précipitations très élevées - Risque d'inondation et de lessivage des nutriments",
                severity: "high"
            });
        } else if (summary.total_precipitation < 30) {
            riskFactors.push({
                description: "Précipitations faibles - Irrigation recommandée pour éviter le stress hydrique",
                severity: "medium"
            });
        }
        
        // Jours favorables à l'anthracnose
        if (summary.days_favorable_to_anthracnose > 10) {
            riskFactors.push({
                description: `${summary.days_favorable_to_anthracnose} jours favorables à l'anthracnose - Surveillance accrue nécessaire`,
                severity: "high"
            });
        } else if (summary.days_favorable_to_anthracnose > 5) {
            riskFactors.push({
                description: `${summary.days_favorable_to_anthracnose} jours favorables à l'anthracnose - Traitement préventif recommandé`,
                severity: "medium"
            });
        }
    }
    
    // Facteurs basés sur la végétation
    if (vegetationData) {
        let ndvi = 0;
        let ndwi = 0;
        
        // Récupérer les valeurs NDVI et NDWI
        if (vegetationData.ndvi !== undefined) {
            ndvi = typeof vegetationData.ndvi === 'object' ? vegetationData.ndvi.mean : vegetationData.ndvi;
        }
        
        if (vegetationData.ndwi !== undefined) {
            ndwi = typeof vegetationData.ndwi === 'object' ? vegetationData.ndwi.mean : vegetationData.ndwi;
        }
        
        // Vérifier les tendances si disponibles
        let ndviTrend = 0;
        let ndwiTrend = 0;
        
        if (vegetationData.time_series && vegetationData.time_series.length >= 14) {
            const series = vegetationData.time_series;
            const lastIndex = series.length - 1;
            
            const recent7 = series.slice(lastIndex - 6, lastIndex + 1);
            const previous7 = series.slice(lastIndex - 13, lastIndex - 6);
            
            const avgRecentNDVI = recent7.reduce((sum, item) => sum + item.ndvi, 0) / 7;
            const avgPreviousNDVI = previous7.reduce((sum, item) => sum + item.ndvi, 0) / 7;
            ndviTrend = avgRecentNDVI - avgPreviousNDVI;
            
            const avgRecentNDWI = recent7.reduce((sum, item) => sum + item.ndwi, 0) / 7;
            const avgPreviousNDWI = previous7.reduce((sum, item) => sum + item.ndwi, 0) / 7;
            ndwiTrend = avgRecentNDWI - avgPreviousNDWI;
            
            // Ajouter des facteurs basés sur les tendances
            if (ndviTrend < -0.05) {
                riskFactors.push({
                    description: "Baisse significative de l'indice NDVI - Dégradation de la vigueur végétative",
                    severity: "high"
                });
            } else if (ndviTrend < -0.02) {
                riskFactors.push({
                    description: "Légère baisse de l'indice NDVI - Surveillance de la vigueur végétative recommandée",
                    severity: "medium"
                });
            }
            
            if (ndwiTrend < -0.05) {
                riskFactors.push({
                    description: "Baisse significative de l'indice NDWI - Augmentation du stress hydrique",
                    severity: "high"
                });
            } else if (ndwiTrend < -0.02) {
                riskFactors.push({
                    description: "Légère baisse de l'indice NDWI - Surveillez l'irrigation",
                    severity: "medium"
                });
            }
        }
        
        // Ajouter des facteurs basés sur les valeurs actuelles
        if (ndvi < 0.3) {
            riskFactors.push({
                description: "NDVI très faible (<0.3) - Végétation en stress sévère",
                severity: "high"
            });
        } else if (ndvi < 0.4) {
            riskFactors.push({
                description: "NDVI faible (<0.4) - Vigueur végétative réduite",
                severity: "medium"
            });
        }
        
        if (ndwi < -0.3) {
            riskFactors.push({
                description: "NDWI très faible (<-0.3) - Stress hydrique sévère",
                severity: "high"
            });
        } else if (ndwi < -0.2) {
            riskFactors.push({
                description: "NDWI faible (<-0.2) - Signes de stress hydrique",
                severity: "medium"
            });
        } else if (ndwi > 0.1) {
            riskFactors.push({
                description: "NDWI élevé (>0.1) - Excès d'humidité dans le feuillage, favorable aux maladies fongiques",
                severity: "medium"
            });
        }
    }
    
    return riskFactors;
}
