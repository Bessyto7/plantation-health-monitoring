/**
 * Module de création des graphiques de végétation pour le module Anacarde
 * Permet de visualiser l'évolution des indices NDVI et NDWI sur la période de 45 jours
 */

// Stockage du graphique pour les mises à jour ultérieures (exposé globalement)
window.vegetationIndicesChart = null;

/**
 * Crée ou met à jour le graphique d'évolution des indices de végétation
 * @param {Object} vegetationData - Données de végétation
 */
function createVegetationIndicesChart(vegetationData) {
    if (!vegetationData) {
        console.warn('Données de végétation manquantes pour le graphique');
        return;
    }

    // Vérifier si les données temporelles RÉELLES sont disponibles
    if (!vegetationData.time_series || !vegetationData.time_series.length) {
        console.warn('Séries temporelles RÉELLES de végétation non disponibles - Analyse en cours ou aucune image satellite trouvée');
        
        // Afficher un message à l'utilisateur au lieu de données fictives
        const ctx = document.getElementById('vegetation-indices-chart');
        if (ctx) {
            const parent = ctx.parentElement;
            if (parent) {
                // Créer un message informatif
                let messageDiv = document.getElementById('vegetation-no-data-message');
                if (!messageDiv) {
                    messageDiv = document.createElement('div');
                    messageDiv.id = 'vegetation-no-data-message';
                    messageDiv.className = 'alert alert-info text-center';
                    messageDiv.innerHTML = '<i class="fas fa-satellite"></i> <strong>Données réelles en cours de récupération...</strong><br>Les séries temporelles NDVI/NDWI seront affichées après l\'analyse satellite via Google Earth Engine.';
                    parent.insertBefore(messageDiv, ctx);
                }
            }
        }
        return;
    }
    
    // Supprimer le message "pas de données" s'il existe
    const noDataMsg = document.getElementById('vegetation-no-data-message');
    if (noDataMsg) {
        noDataMsg.remove();
    }
    
    console.log('Affichage des séries temporelles RÉELLES:', vegetationData.time_series.length, 'points de données');

    const ctx = document.getElementById('vegetation-indices-chart');
    if (!ctx) {
        console.warn("Élément 'vegetation-indices-chart' introuvable dans le DOM");
        return;
    }
    
    // Extraire les dates et les valeurs des indices
    const dates = vegetationData.time_series.map(item => item.date);
    const ndviValues = vegetationData.time_series.map(item => item.ndvi);
    const ndwiValues = vegetationData.time_series.map(item => item.ndwi);
    
    // Si le graphique existe déjà, le détruire pour le recréer
    if (window.vegetationIndicesChart) {
        window.vegetationIndicesChart.destroy();
    }
    
    // Créer un nouveau graphique
    window.vegetationIndicesChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [
                {
                    label: 'NDVI (Indice de végétation)',
                    data: ndviValues,
                    borderColor: 'rgb(75, 192, 75)',
                    backgroundColor: 'rgba(75, 192, 75, 0.1)',
                    yAxisID: 'y',
                    tension: 0.3
                },
                {
                    label: 'NDWI (Indice d\'eau)',
                    data: ndwiValues,
                    borderColor: 'rgb(54, 162, 235)',
                    backgroundColor: 'rgba(54, 162, 235, 0.1)',
                    yAxisID: 'y1',
                    tension: 0.3
                }
            ]
        },
        options: {
            responsive: true,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            scales: {
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    title: {
                        display: true,
                        text: 'NDVI'
                    },
                    suggestedMin: -0.2,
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
                    suggestedMin: -0.5,
                    suggestedMax: 0.5,
                    grid: {
                        drawOnChartArea: false,
                    },
                },
                x: {
                    ticks: {
                        maxRotation: 45,
                        minRotation: 45
                    }
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Évolution des indices de végétation (45 derniers jours)'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.dataset.label || '';
                            const value = context.raw !== null ? context.raw.toFixed(3) : 'N/A';
                            return `${label}: ${value}`;
                        }
                    }
                }
            }
        }
    });
    
    // Mettre à jour l'interface avec des analyses basées sur les tendances NDVI/NDWI
    updateVegetationAnalysis(vegetationData);
    
    // Marquer l'onglet végétation comme ayant du nouveau contenu
    if (typeof markTabAsNew === 'function') {
        markTabAsNew('vegetation');
    }
}

/**
 * @deprecated Cette fonction est OBSOLÈTE et ne doit plus être utilisée.
 * Les données de végétation doivent provenir de Google Earth Engine (données réelles Sentinel-2).
 * Cette fonction est conservée uniquement pour la compatibilité arrière mais ne sera jamais appelée.
 * @returns {Array} Liste vide - aucune donnée fictive ne sera générée
 */
function generateFakeVegetationData() {
    console.warn('⚠️ generateFakeVegetationData() est OBSOLÈTE - Les données doivent être réelles (Google Earth Engine)');
    // Retourner une liste vide au lieu de données fictives
    return [];
}

/**
 * Met à jour l'analyse de la végétation basée sur les tendances NDVI/NDWI
 * @param {Object} vegetationData - Données de végétation
 */
function updateVegetationAnalysis(vegetationData) {
    const analysisContainer = document.getElementById('vegetation-analysis-content');
    if (!analysisContainer) {
        console.warn("Élément 'vegetation-analysis-content' introuvable");
        return;
    }
    
    // Obtenir les valeurs moyennes et actuelles des indices
    let currentNDVI = 0;
    let currentNDWI = 0;
    let ndviTrend = 0;
    let ndwiTrend = 0;
    
    if (vegetationData.time_series && vegetationData.time_series.length > 0) {
        const series = vegetationData.time_series;
        const lastIndex = series.length - 1;
        
        // Valeur actuelle (dernière de la série)
        currentNDVI = series[lastIndex].ndvi;
        currentNDWI = series[lastIndex].ndwi;
        
        // Calculer la tendance (moyenne sur les 7 derniers jours vs moyenne sur les 7 jours précédents)
        if (series.length >= 14) {
            const recent7 = series.slice(lastIndex - 6, lastIndex + 1);
            const previous7 = series.slice(lastIndex - 13, lastIndex - 6);
            
            const avgRecentNDVI = recent7.reduce((sum, item) => sum + item.ndvi, 0) / 7;
            const avgPreviousNDVI = previous7.reduce((sum, item) => sum + item.ndvi, 0) / 7;
            ndviTrend = avgRecentNDVI - avgPreviousNDVI;
            
            const avgRecentNDWI = recent7.reduce((sum, item) => sum + item.ndwi, 0) / 7;
            const avgPreviousNDWI = previous7.reduce((sum, item) => sum + item.ndwi, 0) / 7;
            ndwiTrend = avgRecentNDWI - avgPreviousNDWI;
        }
    } else {
        // Utiliser les valeurs moyennes si disponibles, sinon des valeurs par défaut
        currentNDVI = vegetationData.ndvi ? (typeof vegetationData.ndvi === 'object' ? vegetationData.ndvi.mean : vegetationData.ndvi) : 0.5;
        currentNDWI = vegetationData.ndwi ? (typeof vegetationData.ndwi === 'object' ? vegetationData.ndwi.mean : vegetationData.ndwi) : 0;
    }
    
    // Interprétation des valeurs NDVI pour l'anacarde
    let ndviStatus, ndviClass;
    if (currentNDVI >= 0.6) {
        ndviStatus = "Excellent";
        ndviClass = "status-excellent";
    } else if (currentNDVI >= 0.4) {
        ndviStatus = "Bon";
        ndviClass = "status-good";
    } else if (currentNDVI >= 0.3) {
        ndviStatus = "Moyen";
        ndviClass = "status-moderate";
    } else {
        ndviStatus = "Faible";
        ndviClass = "status-poor";
    }
    
    // Interprétation des valeurs NDWI pour l'anacarde
    let ndwiStatus, ndwiClass;
    if (currentNDWI > 0.1) {
        ndwiStatus = "Très humide";
        ndwiClass = "status-wet";
    } else if (currentNDWI > -0.1) {
        ndwiStatus = "Bien hydraté";
        ndwiClass = "status-good";
    } else if (currentNDWI > -0.3) {
        ndwiStatus = "Légèrement sec";
        ndwiClass = "status-moderate";
    } else {
        ndwiStatus = "Stress hydrique";
        ndwiClass = "status-poor";
    }
    
    // Interprétation des tendances
    let ndviTrendText = ndviTrend > 0.01 ? "en hausse" : (ndviTrend < -0.01 ? "en baisse" : "stable");
    let ndwiTrendText = ndwiTrend > 0.01 ? "en hausse" : (ndwiTrend < -0.01 ? "en baisse" : "stable");
    
    // Construction de l'analyse
    let analysisHTML = `
        <div class="vegetation-analysis-summary">
            <div class="indicator-summary">
                <h4>NDVI (Indice de végétation) <span style="font-size: 0.7em; color: #999; font-weight: normal;" title="Valeur de la dernière image satellite disponible (différente de la moyenne affichée en haut)">ⓘ</span></h4>
                <div class="indicator-value ${ndviClass}">${currentNDVI.toFixed(3)}</div>
                <small style="color: #666; font-size: 0.85em; display: block; margin-top: -5px;">Dernière observation</small>
                <div class="indicator-status">${ndviStatus} (${ndviTrendText})</div>
                <p class="indicator-explanation">
                    L'indice NDVI mesure la vigueur de la végétation. 
                    ${getExplanationForNDVI(currentNDVI, ndviTrend)}
                </p>
            </div>
            <div class="indicator-summary">
                <h4>NDWI (Indice d'eau) <span style="font-size: 0.7em; color: #999; font-weight: normal;" title="Valeur de la dernière image satellite disponible (différente de la moyenne affichée en haut)">ⓘ</span></h4>
                <div class="indicator-value ${ndwiClass}">${currentNDWI.toFixed(3)}</div>
                <small style="color: #666; font-size: 0.85em; display: block; margin-top: -5px;">Dernière observation</small>
                <div class="indicator-status">${ndwiStatus} (${ndwiTrendText})</div>
                <p class="indicator-explanation">
                    L'indice NDWI mesure le contenu en eau des feuilles.
                    ${getExplanationForNDWI(currentNDWI, ndwiTrend)}
                </p>
            </div>
        </div>
        <div class="vegetation-recommendation">
            <h5>Actions recommandées (Gestion agronomique)</h5>
            <p>${generateVegetationRecommendation(currentNDVI, currentNDWI, ndviTrend, ndwiTrend)}</p>
        </div>
    `;
    
    // Mise à jour du conteneur d'analyse
    analysisContainer.innerHTML = analysisHTML;
}

/**
 * Génère une explication détaillée pour la valeur NDVI
 * @param {number} ndvi - Valeur NDVI actuelle
 * @param {number} trend - Tendance NDVI
 * @returns {string} Explication
 */
function getExplanationForNDVI(ndvi, trend) {
    if (ndvi >= 0.6) {
        return "La plantation présente une végétation très vigoureuse, typique des arbres d'anacarde en bonne santé.";
    } else if (ndvi >= 0.4) {
        if (trend > 0.01) {
            return "La végétation montre une vigueur normale avec une tendance positive, signe d'une bonne croissance.";
        } else if (trend < -0.01) {
            return "La végétation est bonne mais montre des signes de déclin. Une surveillance accrue est recommandée.";
        } else {
            return "La végétation montre une vigueur normale et stable, typique d'une plantation d'anacarde en santé.";
        }
    } else if (ndvi >= 0.3) {
        if (trend > 0.01) {
            return "La végétation montre une vigueur modérée mais s'améliore. Continuez la surveillance.";
        } else {
            return "La végétation présente une vigueur modérée, ce qui pourrait indiquer un stress ou un manque de nutriments.";
        }
    } else {
        if (trend < -0.01) {
            return "La végétation montre des signes de stress importants et continue de se dégrader. Une intervention rapide est nécessaire.";
        } else {
            return "La végétation présente des signes de stress importants. Vérifiez la présence de maladies ou de parasites.";
        }
    }
}

/**
 * Génère une explication détaillée pour la valeur NDWI
 * @param {number} ndwi - Valeur NDWI actuelle
 * @param {number} trend - Tendance NDWI
 * @returns {string} Explication
 */
function getExplanationForNDWI(ndwi, trend) {
    if (ndwi > 0.1) {
        if (trend > 0.01) {
            return "Le contenu en eau des feuilles est très élevé et continue d'augmenter. Attention aux risques de maladies fongiques.";
        } else {
            return "Le contenu en eau des feuilles est très élevé. Ces conditions peuvent favoriser le développement de l'anthracnose.";
        }
    } else if (ndwi > -0.1) {
        return "Le contenu en eau des feuilles est optimal, ce qui est favorable à une bonne croissance de l'anacarde.";
    } else if (ndwi > -0.3) {
        if (trend < -0.01) {
            return "Le contenu en eau des feuilles est légèrement bas et continue de diminuer. Envisagez d'augmenter l'irrigation.";
        } else {
            return "Le contenu en eau des feuilles est légèrement bas mais stable. Surveillez les conditions d'humidité.";
        }
    } else {
        return "Le contenu en eau des feuilles est très bas, indiquant un stress hydrique sévère. Une irrigation est urgente.";
    }
}

/**
 * Génère une recommandation basée sur les indices NDVI et NDWI
 * @param {number} ndvi - Valeur NDVI actuelle
 * @param {number} ndwi - Valeur NDWI actuelle
 * @param {number} ndviTrend - Tendance NDVI
 * @param {number} ndwiTrend - Tendance NDWI
 * @returns {string} Recommandation
 */
function generateVegetationRecommendation(ndvi, ndwi, ndviTrend, ndwiTrend) {
    // Cas critique
    if (ndvi < 0.3 && ndwi < -0.3) {
        return "ALERTE: Plantation en situation critique. Stress végétatif et hydrique sévères. Une intervention immédiate est nécessaire : irrigation, fertilisation et inspection phytosanitaire complète.";
    }
    
    // Stress hydrique
    if (ndwi < -0.2) {
        return "Stress hydrique détecté. Augmentez l'irrigation pour améliorer le contenu en eau des feuilles et éviter une perte de productivité.";
    }
    
    // Risque d'anthracnose
    if (ndwi > 0.1 && ndviTrend < -0.01) {
        return "Attention, risque élevé d'anthracnose. L'humidité excessive combinée à une baisse de vigueur végétative suggère des conditions favorables au développement de maladies fongiques. Une inspection sur site et un traitement préventif sont recommandés.";
    }
    
    // Conditions optimales
    if (ndvi >= 0.4 && ndwi > -0.2 && ndwi <= 0.1) {
        return "Conditions de végétation optimales. Continuez les pratiques actuelles de gestion de la plantation. Une inspection de routine est recommandée pour maintenir ces bonnes conditions.";
    }
    
    // Vigueur faible mais hydratation correcte
    if (ndvi < 0.4 && ndwi > -0.2) {
        return "La vigueur de la végétation est inférieure à l'optimal malgré une hydratation correcte. Envisagez une fertilisation ou vérifiez la présence de parasites qui pourraient limiter la croissance.";
    }
    
    // Par défaut
    return "Maintenez une surveillance régulière de la plantation, en portant une attention particulière aux variations des indices de végétation et d'eau, qui peuvent indiquer des changements dans les conditions de croissance.";
}
