/**
 * Gestionnaire des onglets et des indicateurs de nouveau contenu
 */

// Stockage des onglets visités lors de la session actuelle
const visitedTabs = {
    'overview': false,
    'weather': false,
    'vegetation': false,
    'risk': false
};

/**
 * Initialise le gestionnaire des onglets
 */
function initTabManager() {
    console.log('Initialisation du gestionnaire d\'onglets');
    
    // Vérifier si les éléments d'onglets existent avant d'ajouter des écouteurs
    const tabElements = {
        'overview': document.getElementById('tab-overview'),
        'weather': document.getElementById('tab-weather'),
        'vegetation': document.getElementById('tab-vegetation'),
        'risk': document.getElementById('tab-risk')
    };
    
    // Vérifier si les onglets existent réellement dans cette page
    const tabsExist = Object.values(tabElements).some(el => el !== null);
    
    if (!tabsExist) {
        console.log('Aucun onglet trouvé dans cette page - le gestionnaire d\'onglets sera désactivé');
        return; // Ne pas initialiser si les onglets n'existent pas
    }
    
    // Attachement des gestionnaires d'événements aux onglets, seulement s'ils existent
    if (tabElements.overview) {
        tabElements.overview.addEventListener('click', function() {
            switchTab('overview');
            markTabAsVisited('overview');
        });
    }
    
    if (tabElements.weather) {
        tabElements.weather.addEventListener('click', function() {
            switchTab('weather');
            markTabAsVisited('weather');
        });
    }
    
    if (tabElements.vegetation) {
        tabElements.vegetation.addEventListener('click', function() {
            switchTab('vegetation');
            markTabAsVisited('vegetation');
        });
    }
    
    if (tabElements.risk) {
        tabElements.risk.addEventListener('click', function() {
            switchTab('risk');
            markTabAsVisited('risk');
        });
    }
    
    // L'onglet Vue générale est considéré comme visité par défaut car actif
    markTabAsVisited('overview');
}

/**
 * Change l'onglet actif
 * @param {string} tabName - Nom de l'onglet à activer
 */
function switchTab(tabName) {
    // Désactiver tous les onglets
    document.querySelectorAll('.tab-button').forEach(tab => {
        tab.classList.remove('active');
    });
    
    document.querySelectorAll('.tab-content').forEach(content => {
        content.classList.remove('active');
    });
    
    // Activer l'onglet sélectionné
    document.getElementById(`tab-${tabName}`).classList.add('active');
    document.getElementById(`${tabName}-tab-content`).classList.add('active');
}

/**
 * Marque un onglet comme ayant du nouveau contenu
 * @param {string} tabName - Nom de l'onglet à marquer
 */
function markTabAsNew(tabName) {
    // Ne pas marquer si l'onglet est déjà visité
    if (visitedTabs[tabName]) return;
    
    const tabButton = document.getElementById(`tab-${tabName}`);
    if (tabButton) {
        tabButton.classList.add('has-new-content');
    }
}

/**
 * Marque un onglet comme visité (supprime l'indicateur de nouveau contenu)
 * @param {string} tabName - Nom de l'onglet marqué comme visité
 */
function markTabAsVisited(tabName) {
    visitedTabs[tabName] = true;
    
    const tabButton = document.getElementById(`tab-${tabName}`);
    if (tabButton) {
        tabButton.classList.remove('has-new-content');
    }
}

/**
 * Marque tous les onglets comme ayant du nouveau contenu sauf l'onglet actif
 */
function markAllTabsAsNew() {
    Object.keys(visitedTabs).forEach(tabName => {
        // Réinitialiser le statut de visite sauf pour l'onglet actif
        if (!document.getElementById(`tab-${tabName}`).classList.contains('active')) {
            visitedTabs[tabName] = false;
            markTabAsNew(tabName);
        }
    });
}

// Initialisation au chargement
document.addEventListener('DOMContentLoaded', initTabManager);
