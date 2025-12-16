/**
 * Module pour afficher l'état général d'une plantation d'anacarde
 * MODIFIÉ: Utilise maintenant directement le texte fourni par le backend sans aucun calcul
 */

(function() {
    /**
     * Détermine la couleur en fonction du texte de l'état général
     * @param {string} statusText - Texte descriptif de l'état général
     * @returns {string} Code couleur hexadécimal
     */
    function getColorFromText(statusText) {
        if (!statusText) return "#999"; // Gris par défaut en cas de texte vide
        
        const lowerText = statusText.toLowerCase();
        
        // Déterminer la couleur en fonction du contenu du texte
        if (lowerText.includes("excellente")) {
            return "#006400"; // Vert foncé
        } else if (lowerText.includes("bonne")) {
            return "#32CD32"; // Vert lime
        } else if (lowerText.includes("moyenne")) {
            return "#FFA500"; // Orange
        } else if (lowerText.includes("faible")) {
            return "#FF4500"; // Rouge-orangé
        } else if (lowerText.includes("critique")) {
            return "#FF0000"; // Rouge
        } else {
            return "#999"; // Gris par défaut
        }
    }
    
    /**
     * Génère un texte descriptif de l'état général basé sur les valeurs NDVI et NDWI
     * @param {number} ndvi - Indice de végétation (entre -1 et 1)
     * @param {number} ndwi - Indice d'eau (entre -1 et 1)
     * @returns {object} Objet contenant le texte descriptif et la couleur associée
     */
    function getHealthStatusText(ndvi, ndwi) {
        // Vérifier si les valeurs sont valides
        if (ndvi === null || ndvi === undefined || isNaN(ndvi)) {
            return { text: "Données insuffisantes", color: "#999" };
        }
        
        // Statut de végétation basé sur NDVI
        let vegetationStatus = "";
        if (ndvi > 0.6) {
            vegetationStatus = "Végétation excellente";
        } else if (ndvi > 0.4) {
            vegetationStatus = "Végétation bonne";
        } else if (ndvi > 0.2) {
            vegetationStatus = "Végétation moyenne";
        } else if (ndvi > 0) {
            vegetationStatus = "Végétation faible";
        } else {
            vegetationStatus = "Végétation critique";
        }
        
        // Statut de stress hydrique basé sur NDWI (si disponible)
        let waterStatus = "";
        let finalColor = "";
        
        if (ndwi !== null && ndwi !== undefined && !isNaN(ndwi)) {
            if (ndwi > 0) {
                waterStatus = "pas de stress hydrique";
                finalColor = "#32CD32"; // Vert lime
            } else if (ndwi > -0.3) {
                waterStatus = "stress hydrique léger";
                finalColor = "#90EE90"; // Vert clair
            } else if (ndwi > -0.6) {
                waterStatus = "stress hydrique modéré";
                finalColor = "#FFA500"; // Orange
            } else {
                waterStatus = "stress hydrique sévère";
                finalColor = "#FF4500"; // Rouge-orangé
            }
        } else {
            // Si pas de NDWI, utiliser uniquement le statut de végétation
            waterStatus = "statut hydrique inconnu";
            
            // Couleur basée uniquement sur NDVI
            if (ndvi > 0.6) finalColor = "#006400"; // Vert foncé
            else if (ndvi > 0.4) finalColor = "#32CD32"; // Vert lime
            else if (ndvi > 0.2) finalColor = "#FFA500"; // Orange
            else if (ndvi > 0) finalColor = "#FF4500"; // Rouge-orangé
            else finalColor = "#FF0000"; // Rouge
        }
        
        // Construire le texte complet
        const finalText = vegetationStatus + ", " + waterStatus;
        
        return { text: finalText, color: finalColor };
    }
    
    /**
     * Met à jour l'affichage de l'état général dans l'interface
     * MODIFIÉ: Utilise maintenant directement le texte fourni par le backend
     */
    function updateHealthStatus() {
        const healthStatusElement = document.getElementById('health-status');
        
        if (!healthStatusElement) {
            console.error("Impossible de trouver l'élément d'affichage de l'état général");
            return;
        }
        
        // Vérifier si un texte est déjà présent dans l'élément (venant du backend)
        const statusText = healthStatusElement.textContent;
        
        if (!statusText || statusText.trim() === '' || statusText === '-') {
            // Aucun texte disponible
            healthStatusElement.textContent = "Données insuffisantes";
            healthStatusElement.style.color = "#999";
            return;
        }
        
        // Déterminer la couleur en fonction du texte existant
        const statusColor = getColorFromText(statusText);
        
        // Appliquer uniquement la couleur (le texte est déjà présent)
        healthStatusElement.style.color = statusColor;
        
        console.log(`État général appliqué : ${statusText} (${statusColor})`);
    }
    
    // S'exécuter au chargement de la page pour mettre à jour l'affichage de l'état général
    document.addEventListener('DOMContentLoaded', function() {
        // Trouver l'élément d'état général
        const healthStatusElement = document.getElementById('health-status');
        
        if (!healthStatusElement) {
            console.error("Impossible de trouver l'élément d'affichage de l'état général");
            return;
        }
        
        // Créer un observateur pour détecter les changements de contenu
        const observer = new MutationObserver(function(mutations) {
            // Appliquer la couleur selon le texte mis à jour
            updateHealthStatus();
        });
        
        // Options d'observation (surveiller le contenu textuel)
        const config = { characterData: true, childList: true, subtree: true };
        
        // Observer l'élément d'état général
        observer.observe(healthStatusElement, config);
        
        // Vérifier si un texte est déjà présent
        updateHealthStatus();
        
        console.log("Module d'affichage de l'état général initialisé");
    });
    
    // Exposer les fonctions globalement (mais getHealthStatusText est maintenant dépréciée)
    window.healthStatusText = {
        getColorFromText,
        getHealthStatusText, // Gardée pour compatibilité
        updateHealthStatus
    };
})();
