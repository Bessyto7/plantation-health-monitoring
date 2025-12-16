/**
 * Module de création des graphiques météo pour le module Anacarde
 * Permet de visualiser les conditions météorologiques sur la période d'analyse (45 jours)
 */

// Stockage des graphiques pour les mises à jour ultérieures (exposés globalement)
window.weatherTempChart = null;
window.anthracnoseConditionsChart = null;

/**
 * @deprecated Cette fonction est OBSOLÈTE et ne doit plus être utilisée.
 * Les données météo doivent provenir de l'API NASA POWER (données réelles).
 * @returns {Object} Objet vide - aucune donnée fictive ne sera générée
 */
function generateFakeWeatherData() {
    console.warn('⚠️ generateFakeWeatherData() est OBSOLÈTE - Les données doivent être réelles (NASA POWER API)');
    return {
        summary: {},
        daily_data: [],
        anthracnose_conditions: []
    };
}

/**
 * @deprecated Cette fonction est OBSOLÈTE et ne doit plus être utilisée.
 * @returns {Array} Liste vide
 */
function generateDailyWeatherData() {
    console.warn('⚠️ generateDailyWeatherData() est OBSOLÈTE - Les données doivent être réelles');
    return [];
}

/**
 * @deprecated Cette fonction est OBSOLÈTE et ne doit plus être utilisée.
 * @returns {Array} Liste vide
 */
function generateAnthracnoseConditions() {
    console.warn('⚠️ generateAnthracnoseConditions() est OBSOLÈTE - Les données doivent être réelles');
    return [];
}

/**
 * Crée ou met à jour le graphique de température et précipitations
 * @param {Array} dailyData - Données météo quotidiennes
 */
function createWeatherChart(dailyData) {
    if (!dailyData || dailyData.length === 0) {
        console.warn('Données météo quotidiennes manquantes pour le graphique');
        return;
    }

    // Extraire les dates, températures et précipitations
    const dates = dailyData.map(day => day.date);
    const temperatures = dailyData.map(day => day.temp_avg);
    const precipitations = dailyData.map(day => day.precipitation_mm);
    
    const ctx = document.getElementById('weather-chart');
    if (!ctx) {
        console.warn("Élément 'weather-chart' introuvable dans le DOM");
        return;
    }
    
    // Si le graphique existe déjà, le détruire pour le recréer
    if (window.weatherTempChart) {
        window.weatherTempChart.destroy();
    }
    
    // Créer un nouveau graphique
    window.weatherTempChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [
                {
                    label: 'Température (°C)',
                    data: temperatures,
                    borderColor: 'rgb(255, 99, 132)',
                    backgroundColor: 'rgba(255, 99, 132, 0.1)',
                    yAxisID: 'y',
                    tension: 0.3
                },
                {
                    label: 'Précipitations (mm)',
                    data: precipitations,
                    borderColor: 'rgb(54, 162, 235)',
                    backgroundColor: 'rgba(54, 162, 235, 0.3)',
                    yAxisID: 'y1',
                    type: 'bar'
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
                        text: 'Température (°C)'
                    }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    title: {
                        display: true,
                        text: 'Précipitations (mm)'
                    },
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
                    text: 'Température et précipitations (45 derniers jours)'
                }
            }
        }
    });
    
    // Marquer l'onglet météo comme ayant du nouveau contenu
    if (typeof markTabAsNew === 'function') {
        markTabAsNew('weather');
    }
}

/**
 * Crée ou met à jour le graphique des conditions favorables à l'anthracnose
 * @param {Array} dailyData - Données météo quotidiennes
 */
function createAnthracnoseConditionsChart(dailyData) {
    if (!dailyData || dailyData.length === 0) {
        console.warn('Données météo quotidiennes manquantes pour le graphique');
        return;
    }

    // Extraire les dates et les conditions favorables
    const dates = dailyData.map(day => day.date);
    const humidity = dailyData.map(day => day.humidity_pct);
    const favorableConditions = dailyData.map(day => day.anthracnose_favorable ? 1 : 0);
    
    const ctx = document.getElementById('anthracnose-conditions-chart');
    if (!ctx) {
        console.warn("Élément 'anthracnose-conditions-chart' introuvable dans le DOM");
        return;
    }
    
    // Si le graphique existe déjà, le détruire pour le recréer
    if (window.anthracnoseConditionsChart) {
        window.anthracnoseConditionsChart.destroy();
    }
    
    // Créer un nouveau graphique
    window.anthracnoseConditionsChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [
                {
                    label: 'Humidité (%)',
                    data: humidity,
                    borderColor: 'rgb(75, 192, 192)',
                    backgroundColor: 'rgba(75, 192, 192, 0.2)',
                    yAxisID: 'y',
                    tension: 0.3
                },
                {
                    label: 'Conditions favorables à l\'anthracnose',
                    data: favorableConditions,
                    borderColor: 'rgb(255, 159, 64)',
                    backgroundColor: 'rgba(255, 159, 64, 0.7)',
                    yAxisID: 'y1',
                    stepped: true,
                    pointStyle: 'rectRot',
                    pointRadius: 8,
                    pointHoverRadius: 10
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
                        text: 'Humidité (%)'
                    },
                    min: 0,
                    max: 100
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    title: {
                        display: true,
                        text: 'Conditions favorables'
                    },
                    min: 0,
                    max: 1,
                    grid: {
                        drawOnChartArea: false,
                    },
                    ticks: {
                        callback: function(value) {
                            return value == 1 ? 'Oui' : 'Non';
                        }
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
                title: {
                    display: true,
                    text: 'Jours favorables au développement de l\'anthracnose'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            if (context.dataset.label === "Conditions favorables à l'anthracnose") {
                                return context.raw === 1 ? 'Favorable' : 'Non favorable';
                            }
                            return context.dataset.label + ': ' + context.raw;
                        }
                    }
                }
            }
        }
    });
}
