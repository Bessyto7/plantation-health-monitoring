"""
Exemple d'intégration du module anacarde dans l'application principale.
Ceci est un fichier autonome qui peut être utilisé comme référence pour
l'intégration dans app.py sans modifier le code existant.
"""

# IMPORTANT: Ne pas modifier directement app.py mais utiliser ce fichier
# comme référence pour l'intégration

# Ajoutez ces lignes à votre app.py existant:

# 1. En haut du fichier, ajoutez:
from anacarde.integration import integrate_anacarde_to_app
from anacarde.utils.demo_parcels import AnacardeDemoParcelManager

# 2. Après la création de l'application Flask et la configuration de la BD:
# app = Flask(__name__)
# db = SQLAlchemy(app)
# ... configuration existante ...

# 3. Intégrez le module anacarde comme ceci:
# integrate_anacarde_to_app(app, db)

# 4. Pour ajouter un endpoint d'API spécifique pour charger les parcelles de démo:
@app.route('/api/anacarde/demo_parcels', methods=['GET'])
def get_demo_parcels():
    """Récupère les parcelles de démonstration d'anacarde."""
    demo_manager = AnacardeDemoParcelManager()
    parcels = demo_manager.get_all_demo_parcels()
    return jsonify({
        'status': 'success',
        'count': len(parcels),
        'parcels': parcels
    })

@app.route('/api/anacarde/zones', methods=['GET'])
def get_anacarde_zones():
    """Récupère les zones de production d'anacarde."""
    demo_manager = AnacardeDemoParcelManager()
    zones = demo_manager.get_zones_geojson()
    if zones:
        return jsonify(zones)
    return jsonify({
        'status': 'error',
        'message': 'Zones non disponibles'
    }), 404

@app.route('/api/anacarde/generate_parcel', methods=['POST'])
def generate_anacarde_parcel():
    """Génère une nouvelle parcelle d'anacarde dans une zone spécifique."""
    data = request.json or {}
    zone_id = data.get('zone_id')
    size_ha = data.get('size_ha')
    
    demo_manager = AnacardeDemoParcelManager()
    new_parcel = demo_manager.generate_parcel_in_zone(zone_id, size_ha)
    
    if new_parcel:
        # Facultatif: sauvegarder dans la BD
        # parcel_id = demo_manager.save_parcel_to_db(new_parcel, db.session)
        return jsonify({
            'status': 'success',
            'parcel': new_parcel
        })
    
    return jsonify({
        'status': 'error',
        'message': 'Impossible de générer une parcelle'
    }), 500

# 5. Ajoutez un lien dans le frontend pour rediriger vers la page de gestion anacarde
# Par exemple dans templates/dashboard.html ou un autre template approprié:
"""
<div class="card">
  <div class="card-header bg-success text-white">
    <h4>Nouvelle fonctionnalité: Anacarde</h4>
  </div>
  <div class="card-body">
    <p>Surveillez vos parcelles d'anacarde et détectez les risques d'anthracnose avec notre nouvelle fonctionnalité.</p>
    <a href="/anacarde/dashboard" class="btn btn-success">Explorer</a>
  </div>
</div>
"""
