/**
 * Module de persistance des analyses pour l'application Anacarde
 * Ce module permet de sauvegarder et charger les analyses précédentes
 * entre les rechargements de page et les reconnexions.
 */

(function() {
    // Configuration
    const STORAGE_KEY_PREFIX = 'anacarde_analysis_';
    const CACHE_EXPIRATION = 7 * 24 * 60 * 60 * 1000; // 7 jours en millisecondes
    
    // Cache en mémoire pour les analyses chargées
    const analysisCache = {};
    
    /**
     * Initialisation du système de persistance
     */
    function init() {
        console.log('Initialisation du système de persistance des analyses...');
        
        // Écouter l'événement d'analyse terminée pour sauvegarder les résultats
        document.addEventListener('anacardeAnalysisCompleted', function(e) {
            const analysisData = e.detail;
            if (analysisData && analysisData.parcel_id) {
                saveAnalysisData(analysisData.parcel_id, analysisData);
            }
        });
        
        // Écouter l'événement de sélection de parcelle pour charger l'analyse précédente
        document.addEventListener('parcelSelected', function(e) {
            const parcelId = e.detail;
            if (parcelId) {
                loadLastAnalysisForParcel(parcelId);
            }
        });
        
        console.log('Système de persistance des analyses initialisé');
    }
    
    /**
     * Sauvegarde les données d'analyse pour une parcelle spécifique
     * 
     * @param {number} parcelId - ID de la parcelle
     * @param {object} analysisData - Données d'analyse complètes
     */
    function saveAnalysisData(parcelId, analysisData) {
        if (!parcelId || !analysisData) return;
        
        try {
            // Ajouter un timestamp à l'analyse
            analysisData.timestamp = new Date().getTime();
            
            // Stocker dans le localStorage
            const storageKey = STORAGE_KEY_PREFIX + parcelId;
            localStorage.setItem(storageKey, JSON.stringify(analysisData));
            
            // Mettre à jour le cache en mémoire
            analysisCache[parcelId] = analysisData;
            
            console.log(`Analyse sauvegardée pour la parcelle ${parcelId}`);
            
            // Pour les analyses temporelles, sauvegarder également ces données si présentes
            if (window.temporalAnalysisData && window.temporalAnalysisData.parcel_id == parcelId) {
                const temporalStorageKey = STORAGE_KEY_PREFIX + parcelId + '_temporal';
                localStorage.setItem(temporalStorageKey, JSON.stringify(window.temporalAnalysisData));
                console.log(`Analyse temporelle sauvegardée pour la parcelle ${parcelId}`);
            }
        } catch (e) {
            console.error(`Erreur lors de la sauvegarde de l'analyse pour la parcelle ${parcelId}:`, e);
        }
    }
    
    /**
     * Charge la dernière analyse pour une parcelle depuis le stockage local
     * ou depuis le serveur si disponible
     * 
     * @param {number} parcelId - ID de la parcelle
     * @returns {Promise} Promesse résolue avec les données d'analyse ou null
     */
    function loadLastAnalysisForParcel(parcelId) {
        if (!parcelId) return Promise.resolve(null);
        
        // Vérifier d'abord le cache en mémoire
        if (analysisCache[parcelId]) {
            console.log(`Analyse chargée depuis le cache mémoire pour la parcelle ${parcelId}`);
            return Promise.resolve(analysisCache[parcelId]);
        }
        
        // Ensuite vérifier le localStorage
        const storageKey = STORAGE_KEY_PREFIX + parcelId;
        const storedData = localStorage.getItem(storageKey);
        
        if (storedData) {
            try {
                const analysisData = JSON.parse(storedData);
                
                // Vérifier si les données sont expirées
                const now = new Date().getTime();
                if (analysisData.timestamp && (now - analysisData.timestamp) < CACHE_EXPIRATION) {
                    // Mettre à jour le cache en mémoire
                    analysisCache[parcelId] = analysisData;
                    
                    // Simuler l'événement d'analyse terminée pour mettre à jour l'interface
                    const event = new CustomEvent('anacardeAnalysisCompleted', {
                        detail: analysisData
                    });
                    document.dispatchEvent(event);
                    
                    console.log(`Analyse chargée depuis le stockage local pour la parcelle ${parcelId}`);
                    
                    // Charger également les données d'analyse temporelle si présentes
                    loadTemporalAnalysisForParcel(parcelId);
                    
                    return Promise.resolve(analysisData);
                }
            } catch (e) {
                console.error(`Erreur lors du chargement de l'analyse depuis le stockage local pour la parcelle ${parcelId}:`, e);
            }
        }
        
        // Enfin, récupérer depuis le serveur
        return fetchAnalysisFromServer(parcelId);
    }
    
    /**
     * Charge les données d'analyse temporelle pour une parcelle
     * 
     * @param {number} parcelId - ID de la parcelle
     */
    function loadTemporalAnalysisForParcel(parcelId) {
        const temporalStorageKey = STORAGE_KEY_PREFIX + parcelId + '_temporal';
        const storedTemporalData = localStorage.getItem(temporalStorageKey);
        
        if (storedTemporalData) {
            try {
                const temporalData = JSON.parse(storedTemporalData);
                
                // Mettre à jour les données temporelles globales
                window.temporalAnalysisData = temporalData;
                
                // Activer l'onglet d'analyse temporelle
                const temporalTabButton = document.getElementById('tab-temporal');
                if (temporalTabButton) {
                    temporalTabButton.style.display = 'inline-block';
                }
                
                // Mettre à jour les graphiques avec les données chargées
                if (window.temporalCharts && typeof window.temporalCharts.updateTemporalCharts === 'function') {
                    setTimeout(() => {
                        window.temporalCharts.updateTemporalCharts(temporalData);
                    }, 1000); // Délai pour s'assurer que l'interface est prête
                }
                
                console.log(`Analyse temporelle chargée depuis le stockage local pour la parcelle ${parcelId}`);
            } catch (e) {
                console.error(`Erreur lors du chargement de l'analyse temporelle pour la parcelle ${parcelId}:`, e);
            }
        }
    }
    
    /**
     * Récupère les données d'analyse depuis le serveur
     * 
     * @param {number} parcelId - ID de la parcelle
     * @returns {Promise} Promesse résolue avec les données d'analyse ou null
     */
    function fetchAnalysisFromServer(parcelId) {
        console.log(`Récupération de l'analyse depuis le serveur pour la parcelle ${parcelId}`);
        
        return fetch(`/api/anacarde/parcels/${parcelId}/latest_analysis`)
            .then(response => {
                if (!response.ok) {
                    throw new Error(`Erreur HTTP: ${response.status}`);
                }
                return response.json();
            })
            .then(data => {
                if (data && data.success) {
                    // Sauvegarder dans le stockage local et le cache
                    saveAnalysisData(parcelId, data);
                    
                    // Simuler l'événement d'analyse terminée pour mettre à jour l'interface
                    const event = new CustomEvent('anacardeAnalysisCompleted', {
                        detail: data
                    });
                    document.dispatchEvent(event);
                    
                    console.log(`Analyse récupérée depuis le serveur pour la parcelle ${parcelId}`);
                    return data;
                }
                return null;
            })
            .catch(error => {
                console.error(`Erreur lors de la récupération de l'analyse depuis le serveur:`, error);
                return null;
            });
    }
    
    /**
     * Nettoie les analyses expirées du stockage local
     */
    function cleanupExpiredAnalyses() {
        const now = new Date().getTime();
        
        for (let i = 0; i < localStorage.length; i++) {
            const key = localStorage.key(i);
            
            // Vérifier si c'est une clé d'analyse
            if (key && key.startsWith(STORAGE_KEY_PREFIX)) {
                try {
                    const data = JSON.parse(localStorage.getItem(key));
                    
                    // Supprimer si expiré
                    if (data.timestamp && (now - data.timestamp) > CACHE_EXPIRATION) {
                        localStorage.removeItem(key);
                        console.log(`Analyse expirée supprimée: ${key}`);
                    }
                } catch (e) {
                    // Supprimer les entrées invalides
                    localStorage.removeItem(key);
                }
            }
        }
    }
    
    // Initialiser au chargement de la page
    document.addEventListener('DOMContentLoaded', function() {
        init();
        cleanupExpiredAnalyses();
    });
    
    // Exposer les fonctions nécessaires
    window.analysisPersistence = {
        loadLastAnalysisForParcel,
        saveAnalysisData,
        cleanupExpiredAnalyses
    };
})();
