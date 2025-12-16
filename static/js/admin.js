/**
 * Script pour la gestion des fonctionnalités d'administration
 */

document.addEventListener('DOMContentLoaded', () => {
    // Gérer le retour au tableau de bord administrateur
    document.getElementById('back-to-admin')?.addEventListener('click', function() {
        window.location.href = '/admin_dashboard';
    });

    // Gérer le bouton de liste des utilisateurs
    document.getElementById('manage-producers')?.addEventListener('click', function() {
        window.location.href = '/admin/manage_producers';
    });

    // Gérer le bouton de déconnexion dans les pages admin
    document.querySelectorAll('.admin-container #logout-btn').forEach(button => {
        button.addEventListener('click', handleAdminLogout);
    });
    
    // Vérifier si nous sommes dans une vue administrateur et ajuster l'interface
    checkAdminView();
});

/**
 * Vérifie si nous sommes dans une vue d'administration et ajuste l'interface
 */
function checkAdminView() {
    // Vérifier si l'URL contient /admin/view_producer/ ou si is_admin_view est présent
    const isAdminView = window.location.pathname.includes('/admin/view_producer/') || 
                         document.body.dataset.isAdminView === 'true';
    
    if (isAdminView) {
        // Cacher le bouton d'ajout de parcelle
        const addParcelButton = document.getElementById('add-parcel');
        if (addParcelButton) {
            addParcelButton.style.display = 'none';
        }
        
        // Afficher le bouton de retour à l'admin
        const backToAdminButton = document.getElementById('back-to-admin');
        if (backToAdminButton) {
            backToAdminButton.style.display = 'inline-block';
        }
    } else {
        // Dans le cas où l'utilisateur est un admin mais pas en visualisation de producteur
        const userRole = localStorage.getItem('userRole');
        if (userRole === 'admin' && window.location.pathname === '/dashboard') {
            // Cacher le bouton d'ajout de parcelle
            const addParcelButton = document.getElementById('add-parcel');
            if (addParcelButton) {
                addParcelButton.style.display = 'none';
            }
            
            // Afficher le bouton de gestion des producteurs
            const manageProducersButton = document.getElementById('manage-producers');
            if (manageProducersButton) {
                manageProducersButton.style.display = 'inline-block';
            }
        }
    }
}

/**
 * Gère la déconnexion pour les pages d'administration
 */
function handleAdminLogout() {
    // Supprimer les données de session côté client
    localStorage.removeItem('user');
    localStorage.removeItem('lastActivity');
    localStorage.removeItem('userRole');
    
    // Rediriger directement vers la route /logout qui gère la déconnexion côté serveur
    window.location.href = '/logout';
}
