/**
 * Script pour mettre à jour les cartes d'information avec les valeurs réelles d'analyse
 * Ceci est un module complémentaire qui évite de modifier directement app.js
 */

// Fonction pour mettre à jour les cartes d'information à partir des données d'analyse
function updateCardValues(data) {
    console.log('Mise à jour des cartes avec les données:', data);
    
    // Mise à jour de la carte de croissance estimée (première carte)
    const growthElement = document.querySelector('.info-card:nth-child(1) .card-value');
    if (growthElement) {
        let growthValue = null;
        let growthLevel = '';
        let growthColor = '#4CAF50'; // Vert par défaut
        
        // PRIORITÉ 1: Utiliser croissance_estimee calculée par le backend (niveau racine)
        if (data.croissance_estimee !== undefined && data.croissance_estimee !== null) {
            growthValue = data.croissance_estimee;
            console.log('Utilisation de la valeur croissance_estimee du backend:', growthValue);
        }
        // PRIORITÉ 2: Essayer dans vegetation_data
        else if (data.vegetation_data && data.vegetation_data.croissance_estimee !== undefined) {
            growthValue = data.vegetation_data.croissance_estimee;
            console.log('Utilisation de croissance_estimee dans vegetation_data:', growthValue);
        }
        // PRIORITÉ 3: Calculer à partir du NDVI
        else if (data.vegetation_data && data.vegetation_data.ndvi !== undefined && data.vegetation_data.ndvi !== null) {
            const ndvi = data.vegetation_data.ndvi;
            growthValue = Math.round((ndvi + 1) * 50);
            console.log('Calcul de croissance depuis NDVI vegetation_data:', growthValue);
        } else if (data.ndvi_mean !== undefined && data.ndvi_mean !== null) {
            growthValue = Math.round((data.ndvi_mean + 1) * 50);
            console.log('Calcul de croissance depuis ndvi_mean:', growthValue);
        }
        
        // Si aucune valeur disponible
        if (growthValue === null || growthValue === undefined) {
            growthElement.textContent = '-';
            growthElement.style.color = '#7f8c8d';
            console.log('Aucune valeur de croissance disponible, affichage d\'un tiret');
        } else {
            // S'assurer que la valeur est dans les limites raisonnables
            growthValue = Math.max(0, Math.min(100, Math.round(growthValue)));
            
            // Déterminer le niveau de croissance
            if (growthValue >= 70) {
                growthLevel = 'Bon';
                growthColor = '#4CAF50'; // Vert
            } else if (growthValue >= 50) {
                growthLevel = 'Modéré';
                growthColor = '#FF9800'; // Orange
            } else {
                growthLevel = 'Faible';
                growthColor = '#F44336'; // Rouge
            }
            
            // Afficher le format "Niveau (XX%)"
            growthElement.textContent = growthLevel + ' (' + growthValue + '%)';
            growthElement.style.color = growthColor;
            console.log('Croissance estimée mise à jour avec:', growthLevel + ' (' + growthValue + '%)');
        }
    }
    
    // Mise à jour de la carte de santé globale (deuxième carte)
    const healthElement = document.querySelector('.info-card:nth-child(2) .card-value');
    if (healthElement) {
        let healthValue = null;
        
        // PRIORITÉ 1: Utiliser sante_globale calculée par le backend (niveau racine)
        if (data.sante_globale !== undefined && data.sante_globale !== null) {
            healthValue = data.sante_globale;
            console.log('Utilisation de la valeur sante_globale du backend:', healthValue);
        }
        // PRIORITÉ 2: Essayer dans vegetation_data
        else if (data.vegetation_data && data.vegetation_data.sante_globale !== undefined) {
            healthValue = data.vegetation_data.sante_globale;
            console.log('Utilisation de sante_globale dans vegetation_data:', healthValue);
        }
        // PRIORITÉ 3: Essayer health_score dans vegetation_data
        else if (data.vegetation_data && data.vegetation_data.health_score !== undefined && data.vegetation_data.health_score !== null) {
            healthValue = Math.round(data.vegetation_data.health_score);
            console.log('Utilisation de health_score dans vegetation_data:', healthValue);
        }
        // PRIORITÉ 4: Calculer à partir de NDVI et NDWI
        else if (data.ndvi_mean !== undefined && data.ndvi_mean !== null && data.ndwi_mean !== undefined && data.ndwi_mean !== null) {
            healthValue = Math.round(((data.ndvi_mean + 1) * 35) + ((data.ndwi_mean + 1) * 15));
            console.log('Calcul de santé depuis ndvi_mean et ndwi_mean:', healthValue);
        } else if (data.ndvi_mean !== undefined && data.ndvi_mean !== null) {
            healthValue = Math.round((data.ndvi_mean + 1) * 50);
            console.log('Calcul de santé depuis ndvi_mean:', healthValue);
        }
        
        // Si aucune valeur disponible
        if (healthValue === null || healthValue === undefined) {
            healthElement.textContent = '-';
            healthElement.style.color = '#7f8c8d';
            console.log('Aucune valeur de santé disponible, affichage d\'un tiret');
        } else {
            // S'assurer que la valeur est dans les limites raisonnables
            healthValue = Math.max(0, Math.min(100, Math.round(healthValue)));
            healthElement.textContent = healthValue + '%';
            healthElement.style.color = healthValue >= 60 ? '#4CAF50' : (healthValue >= 40 ? '#FF9800' : '#F44336');
            console.log('Santé globale mise à jour avec:', healthValue + '%');
        }
    }
    
    // Mise à jour de la carte de risque d'anthracnose (troisième carte)
    const riskElement = document.querySelector('.info-card:nth-child(3) .card-value');
    if (riskElement) {
        let riskValue = null;
        let riskLevel = '';
        let riskColor = 'green';
        
        // PRIORITÉ 1: Utiliser risque_anthracnose calculé par le backend
        if (data.risque_anthracnose !== undefined && data.risque_anthracnose !== null) {
            riskValue = data.risque_anthracnose;
            console.log('Utilisation de la valeur risque_anthracnose du backend:', riskValue);
        }
        // PRIORITÉ 2: Récupérer le risque d'anthracnose dans d'autres structures possibles
        else if (data.risk_data && data.risk_data.anthracnose_risk) {
            if (typeof data.risk_data.anthracnose_risk === 'object') {
                riskValue = data.risk_data.anthracnose_risk.risk_percentage;
                riskLevel = data.risk_data.anthracnose_risk.risk_level;
            } else {
                riskValue = data.risk_data.anthracnose_risk;
            }
        } else if (data.anthracnose_risk_score !== undefined) {
            riskValue = data.anthracnose_risk_score;
        }
        
        // Si aucune valeur disponible
        if (riskValue === null || riskValue === undefined) {
            riskElement.textContent = '-';
            riskElement.style.color = '#7f8c8d'; // gris
            console.log('Aucune valeur de risque disponible, affichage d\'un tiret');
            return; // Sortir de la fonction ici
        }
        
        // Convertir en nombre et arrondir
        riskValue = Math.round(Number(riskValue));
        
        // Déterminer le niveau de risque et la couleur
        if (riskValue >= 60) {
            riskLevel = 'Élevé';
            riskColor = '#F44336'; // Rouge
        } else if (riskValue >= 35) {
            riskLevel = 'Moyen';
            riskColor = '#FF9800'; // Orange
        } else {
            riskLevel = 'Faible';
            riskColor = '#4CAF50'; // Vert
        }
        
        // Afficher le format "Niveau (XX%)"
        riskElement.textContent = riskLevel + ' (' + riskValue + '%)';
        riskElement.style.color = riskColor;
        console.log('Risque d\'anthracnose mis à jour avec:', riskLevel + ' (' + riskValue + '%)', 'couleur:', riskColor);
    }
}

// Exposer la fonction globalement pour qu'elle soit accessible depuis app.js
window.updateCardValues = updateCardValues;

console.log('Script de mise à jour des cartes chargé avec succès');
