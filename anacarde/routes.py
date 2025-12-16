"""
Routes API pour les fonctionnalités avancées d'anacarde.
"""

from flask import jsonify, request, current_app
from datetime import datetime
from geoalchemy2.shape import to_shape
from sqlalchemy import desc
from anacarde.utils.satellite_imagery import AnacardeSatelliteProcessor

# Importer les modèles nécessaires depuis l'application principale
try:
    from anacarde_app import SatelliteImage
except ImportError:
    # Fallback si le modèle n'est pas disponible
    SatelliteImage = None

def register_anacarde_routes(app, db, Parcel, AnacardeAnalysis):
    """Enregistre les routes API pour l'anacarde dans l'application Flask."""
    
    # Récupère les séries temporelles RÉELLES pour les indices de végétation
    def generate_vegetation_time_series(satellite_results):
        """
        Retourne les séries temporelles RÉELLES pour les indices de végétation (NDVI et NDWI)
        provenant directement de l'analyse satellite (Google Earth Engine).
        
        Si les données réelles sont disponibles dans satellite_results['time_series'],
        elles sont utilisées directement. Sinon, une liste vide est retournée pour
        indiquer au frontend qu'aucune donnée réelle n'est disponible.
        
        Args:
            satellite_results (dict): Résultats des indices de végétation avec les valeurs NDVI et NDWI
            
        Returns:
            list: Liste des données temporelles RÉELLES avec date, ndvi et ndwi
        """
        # Utiliser les données réelles si disponibles depuis Google Earth Engine
        if 'time_series' in satellite_results and satellite_results['time_series']:
            print(f"Utilisation des séries temporelles RÉELLES: {len(satellite_results['time_series'])} points de données")
            return satellite_results['time_series']
        
        # Si aucune donnée réelle disponible, retourner une liste vide
        # Le frontend affichera un message approprié
        print("AVERTISSEMENT: Aucune série temporelle réelle disponible depuis Google Earth Engine")
        return []
    
    @app.route('/api/anacarde/parcels/<int:parcel_id>/analyze', methods=['POST'])
    def analyze_anacarde_parcel(parcel_id):
        """Analyse une parcelle d'anacarde avec intégration des données météo et de végétation."""
        print("=" * 80)
        print(f"🚀 NOUVELLE ANALYSE DEMANDÉE pour parcelle {parcel_id}")
        print("=" * 80)
        try:
            # Récupérer la parcelle
            parcel = Parcel.query.get(parcel_id)
            if not parcel:
                return jsonify({
                    'status': 'error',
                    'message': f"Parcelle {parcel_id} non trouvée"
                }), 404
            
            # Vérifier si c'est une parcelle d'anacarde
            anacarde_analysis = AnacardeAnalysis.query.filter_by(parcel_id=parcel_id).first()
            if not anacarde_analysis:
                print(f"Création d'une entrée d'analyse pour la parcelle d'anacarde {parcel_id}")
                anacarde_analysis = AnacardeAnalysis(parcel_id=parcel_id)
                db.session.add(anacarde_analysis)
                db.session.commit()
            
            # Utiliser l'analyseur d'anacarde
            from anacarde.analyzer import AnacardeAnalyzer
            analyzer = getattr(app, 'anacarde_analyzer', None)
            if not analyzer:
                print("Création d'un nouvel analyseur d'anacarde")
                analyzer = AnacardeAnalyzer()
                app.anacarde_analyzer = analyzer
            
            print(f"Début de l'analyse complète pour la parcelle d'anacarde {parcel_id}")
            # Extraire les informations de base de la parcelle au lieu de passer l'objet complet
            # pour éviter le problème de sérialisation JSON
            from shapely.geometry import shape as shapely_shape, mapping
            import json
            
            try:
                # Créer un dictionnaire avec les informations de base de la parcelle
                parcel_data = {
                    'id': parcel.id,
                    'name': parcel.name,
                    'user_id': parcel.user_id,
                }
                
                # Si la géométrie JSON est disponible, l'ajouter
                if parcel.geometry_json:
                    geom_data = json.loads(parcel.geometry_json)
                    parcel_data['geometry'] = geom_data
                    
                    # Créer un objet Shapely pour calculer le centroïde
                    shape = shapely_shape(geom_data)
                    centroid = shape.centroid
                    parcel_data['centroid'] = {
                        'longitude': centroid.x,
                        'latitude': centroid.y
                    }
                    
                    # Ajouter une superficie calculée si elle est disponible
                    if hasattr(parcel, 'area_hectares') and parcel.area_hectares:
                        parcel_data['area_hectares'] = float(parcel.area_hectares)
                
                # Implémentation directe de l'analyse pour éviter les problèmes
                # Extraire les données de géométrie pour l'analyse satellite
                if not parcel.geometry_json:
                    return jsonify({
                        'status': 'error',
                        'message': 'Géométrie de la parcelle manquante'
                    }), 400
                    
                geom_data = json.loads(parcel.geometry_json)
                parcel_geom = shapely_shape(geom_data)
                centroid = parcel_geom.centroid
                longitude, latitude = centroid.x, centroid.y
                
                print(f"Analyse de la parcelle '{parcel.name}' centrée à {latitude}, {longitude}")
                
                # Récupérer les données météo via le gestionnaire
                from anacarde.utils.weather_data import WeatherDataManager
                weather_manager = WeatherDataManager()
                weather_data = weather_manager.get_nasa_power_data(latitude, longitude)
                
                # Géométrie pour l'analyse satellite
                parcel_geometry = {
                    "type": "Polygon",
                    "coordinates": [[[p[0], p[1]] for p in list(parcel_geom.exterior.coords)]]
                }
                
                # Analyser la parcelle avec le processeur d'images satellites
                satellite_processor = getattr(app, 'anacarde_satellite_processor', None)
                if not satellite_processor:
                    from anacarde.utils.satellite_imagery import AnacardeSatelliteProcessor
                    satellite_processor = AnacardeSatelliteProcessor()
                    app.anacarde_satellite_processor = satellite_processor
                
                satellite_results = satellite_processor.analyze_anacarde_parcel(
                    parcel_id=parcel.id,
                    parcel_geometry=parcel_geometry
                )
                
                # CORRECTION: Retourner une erreur si les résultats satellite sont indisponibles
                # On ne veut PLUS de valeurs par défaut fictives
                if not satellite_results or 'ndvi_mean' not in satellite_results:
                    return jsonify({
                        'status': 'error',
                        'message': 'Impossible de récupérer les données satellite depuis Google Earth Engine. Veuillez réessayer plus tard.',
                        'details': 'ndvi_mean non disponible dans satellite_results'
                    }), 503  # Service Unavailable
                
                # Déterminer le niveau de risque d'anthracnose basé sur les données RÉELLES
                # Calcul basé sur les données météo et NDVI réels
                anthracnose_risk_level = 'INCONNU'
                anthracnose_risk_percentage = None
                
                # Calculer le risque UNIQUEMENT à partir des données réelles
                ndvi_mean = satellite_results.get('ndvi_mean')
                ndwi_mean = satellite_results.get('ndwi_mean')
                
                if weather_data and 'summary' in weather_data:
                    humidity = weather_data['summary'].get('avg_humidity')
                    temp = weather_data['summary'].get('avg_temperature')
                    
                    if humidity is not None and temp is not None:
                        # Calcul du risque basé sur les conditions réelles
                        risk_score = 0
                        
                        # Facteur humidité (contribue jusqu'à 40 points)
                        if humidity > 90:
                            risk_score += 40
                        elif humidity > 80:
                            risk_score += 30
                        elif humidity > 70:
                            risk_score += 20
                        elif humidity > 60:
                            risk_score += 10
                        
                        # Facteur température (contribue jusqu'à 30 points)
                        # L'anthracnose aime les températures entre 22-32°C
                        if 22 <= temp <= 32:
                            risk_score += 30
                        elif 20 <= temp <= 35:
                            risk_score += 20
                        else:
                            risk_score += 5
                        
                        # Facteur NDWI (contribue jusqu'à 20 points)
                        # Un NDWI élevé (>0) indique plus d'humidité dans les feuilles
                        if ndwi_mean is not None:
                            if ndwi_mean > 0.1:
                                risk_score += 20
                            elif ndwi_mean > 0:
                                risk_score += 15
                            elif ndwi_mean > -0.2:
                                risk_score += 10
                        
                        # Facteur NDVI (contribue jusqu'à 10 points)
                        # Un NDVI faible peut indiquer stress ou début de maladie
                        if ndvi_mean is not None:
                            if ndvi_mean < 0.3:
                                risk_score += 10
                            elif ndvi_mean < 0.4:
                                risk_score += 5
                        
                        anthracnose_risk_percentage = min(100, risk_score)
                        
                        # Déterminer le niveau de risque
                        if anthracnose_risk_percentage >= 60:
                            anthracnose_risk_level = 'ÉLEVÉ'
                        elif anthracnose_risk_percentage >= 35:
                            anthracnose_risk_level = 'MOYEN'
                        else:
                            anthracnose_risk_level = 'FAIBLE'
                    else:
                        # Données météo incomplètes
                        anthracnose_risk_level = 'INCONNU'
                        anthracnose_risk_percentage = None
                else:
                    # Pas de données météo du tout
                    anthracnose_risk_level = 'INCONNU'
                    anthracnose_risk_percentage = None
                
                # Calculer le health_score basé sur NDVI réel uniquement
                ndvi_for_health = satellite_results.get('ndvi_mean')
                health_score_value = None
                if ndvi_for_health is not None:
                    health_score_value = 40 + (ndvi_for_health * 100)
                
                # Préparer la structure de résultat
                analysis_result = {
                    'parcel_id': parcel.id,
                    'parcel_name': parcel.name,
                    'analysis_date': datetime.now().isoformat(),
                    'vegetation_data': {
                        'ndvi': {
                            'mean': satellite_results.get('ndvi_mean'),
                            'min': satellite_results.get('ndvi_min'),
                            'max': satellite_results.get('ndvi_max')
                        },
                        'ndwi': {
                            'mean': satellite_results.get('ndwi_mean'),
                            'min': satellite_results.get('ndwi_min'),
                            'max': satellite_results.get('ndwi_max')
                        },
                        'health_score': health_score_value,
                        'health_status': satellite_results.get('health_status'),
                        'time_series': generate_vegetation_time_series(satellite_results)
                    },
                    'risk_data': {
                        'anthracnose_risk': {
                            'risk_level': anthracnose_risk_level,
                            'risk_percentage': anthracnose_risk_percentage
                        },
                        # CORRECTION: Pas de valeur fictive - calculer basé sur NDVI réel ou None
                        'health_risk': {
                            'risk_level': 'BON' if health_score_value and health_score_value > 70 else ('MOYEN' if health_score_value and health_score_value > 50 else ('FAIBLE' if health_score_value else None)),
                            'risk_percentage': round(100 - health_score_value) if health_score_value else None
                        }
                    },
                    'images': satellite_results.get('images', {
                        'rgb': None,
                        'ndvi': None
                    }),
                    'weather_data': weather_data,
                    'recommendation': "Surveillez les conditions d'humidité pendant la période de floraison pour prévenir l'anthracnose."
                }
                
                print(f"Analyse terminée, enregistrement des résultats...")
                
                # Mise à jour de la base de données avec les résultats de l'analyse
                now = datetime.now()
                
                # Stocker les résultats dans la base de données
                anacarde_analysis.analysis_date = now
                anacarde_analysis.health_status = analysis_result.get('health_status', 'Bon')
                anacarde_analysis.confidence_score = analysis_result.get('confidence_score', 0.85)
                
                # Stocker les scores NDVI
                if 'vegetation_data' in analysis_result and 'ndvi' in analysis_result['vegetation_data']:
                    ndvi_data = analysis_result['vegetation_data']['ndvi']
                    anacarde_analysis.ndvi_mean = ndvi_data.get('mean', 0.0)
                    anacarde_analysis.ndvi_min = ndvi_data.get('min', 0.0)
                    anacarde_analysis.ndvi_max = ndvi_data.get('max', 0.0)
                
                # Stocker les scores NDWI
                if 'vegetation_data' in analysis_result and 'ndwi' in analysis_result['vegetation_data']:
                    ndwi_data = analysis_result['vegetation_data']['ndwi']
                    anacarde_analysis.ndwi_mean = ndwi_data.get('mean', 0.0)
                    anacarde_analysis.ndwi_min = ndwi_data.get('min', 0.0)
                    anacarde_analysis.ndwi_max = ndwi_data.get('max', 0.0)
                
                # Générer le texte descriptif complet de l'état de santé
                from anacarde.utils.health_status_generator import get_health_status_text
                if anacarde_analysis.ndvi_mean is not None and anacarde_analysis.ndwi_mean is not None:
                    health_status_data = get_health_status_text(anacarde_analysis.ndvi_mean, anacarde_analysis.ndwi_mean)
                    # Stocker le texte descriptif complet dans health_status au lieu de simplement "Bon"
                    anacarde_analysis.health_status = health_status_data['text']
                    print(f"État de santé généré: {health_status_data['text']}")
                else:
                    anacarde_analysis.health_status = "Données insuffisantes"
                    print("Impossible de générer l'état de santé: données NDVI ou NDWI manquantes")
                
                # Stocker les chemins d'images
                if 'images' in analysis_result and analysis_result['images']:
                    anacarde_analysis.image_path = analysis_result['images'].get('rgb', None)
                    anacarde_analysis.ndvi_image_path = analysis_result['images'].get('ndvi', None)
                    print(f"✅ Images stockées en BD: RGB={anacarde_analysis.image_path}, NDVI={anacarde_analysis.ndvi_image_path}")
                else:
                    print(f"⚠️ AVERTISSEMENT: Aucune image dans analysis_result. Clés disponibles: {list(analysis_result.keys())}")
                    if 'images' in analysis_result:
                        print(f"   Contenu de analysis_result['images']: {analysis_result['images']}")
                
                # Stocker les données sur le risque d'anthracnose
                if 'risk_data' in analysis_result and 'anthracnose_risk' in analysis_result['risk_data']:
                    risk_data = analysis_result['risk_data']['anthracnose_risk']
                    anacarde_analysis.anthracnose_risk_score = risk_data.get('risk_percentage', 0) / 100.0
                    anacarde_analysis.anthracnose_risk_level = risk_data.get('risk_level', 'FAIBLE')
                    
                    # Stocker le risque d'anthracnose dans la nouvelle colonne dédiée
                    anacarde_analysis.risque_anthracnose = risk_data.get('risk_percentage', 0)
                
                # Stocker la croissance estimée dans la nouvelle colonne dédiée
                # Calcul basé sur NDVI: convertir [-1,1] en [0,100]
                if anacarde_analysis.ndvi_mean is not None:
                    anacarde_analysis.croissance_estimee = round((float(anacarde_analysis.ndvi_mean) + 1) * 50)
                
                # Stocker la santé globale dans la nouvelle colonne dédiée
                # Combinaison de NDVI et NDWI pour un score de santé global
                if anacarde_analysis.ndvi_mean is not None and anacarde_analysis.ndwi_mean is not None:
                    # Formule: 70% influence NDVI, 30% influence NDWI
                    ndvi_contribution = (float(anacarde_analysis.ndvi_mean) + 1) * 35  # [0-70] range
                    ndwi_contribution = (float(anacarde_analysis.ndwi_mean) + 1) * 15  # [0-30] range
                    anacarde_analysis.sante_globale = round(ndvi_contribution + ndwi_contribution)
                elif anacarde_analysis.ndvi_mean is not None:
                    # Si seulement NDVI est disponible
                    anacarde_analysis.sante_globale = round((float(anacarde_analysis.ndvi_mean) + 1) * 50)
                
                # IMPORTANT: Stocker les données complètes dans analysis_metadata pour récupération ultérieure
                # Cela inclut les time_series et les weather_data réelles
                import json
                metadata_to_store = {
                    'time_series': analysis_result['vegetation_data'].get('time_series', []),
                    'weather_data': weather_data,
                    'analysis_date': datetime.now().isoformat()
                }
                anacarde_analysis.analysis_metadata = json.dumps(metadata_to_store)
                print(f"Métadonnées stockées: time_series={len(metadata_to_store['time_series'])} points, weather_data présent={bool(metadata_to_store['weather_data'])}")
                
                # Commit des modifications à la base de données
                db.session.commit()
                
                # Log des nouvelles valeurs stockées
                print(f"Nouvelles valeurs stockées en base de données:")
                print(f"Croissance estimée: {anacarde_analysis.croissance_estimee}%")
                print(f"Santé globale: {anacarde_analysis.sante_globale}%")
                print(f"Risque d'anthracnose: {anacarde_analysis.risque_anthracnose}%")
                
                # Renvoyer les résultats de l'analyse
                print(f"Analyse de la parcelle {parcel_id} terminée avec succès")
                
                # IMPORTANT: création d'une nouvelle structure de données qui contient les valeurs EXACTES stockées en BD
                # Nous n'utilisons PAS l'objet analysis_result, car sa structure peut être incompatible
                
                # Vérifier que les valeurs sont bien calculées et définies
                print(f"Vérification des valeurs stockées en BD:")
                print(f"Croissance estimée en BD: {anacarde_analysis.croissance_estimee}")
                print(f"Santé globale en BD: {anacarde_analysis.sante_globale}")
                print(f"Risque anthracnose en BD: {anacarde_analysis.risque_anthracnose}")
                
                # Créer une nouvelle réponse simplifiée avec les données des valeurs calculées
                # Ces champs seront utilisés directement par le frontend
                simplified_response = {
                    'status': 'success',
                    'message': 'Analyse terminée avec succès',
                    'parcel_id': parcel.id,
                    'parcel_name': parcel.name,
                    'analysis_date': datetime.now().isoformat(),
                    # Les valeurs principales directement au premier niveau
                    'croissance_estimee': anacarde_analysis.croissance_estimee,
                    'sante_globale': anacarde_analysis.sante_globale,
                    'risque_anthracnose': anacarde_analysis.risque_anthracnose,
                    # Également mettre ces valeurs dans la structure attendue par le frontend
                    'analysis': {
                        'parcel_id': parcel.id,
                        'parcel_name': parcel.name,
                        'analysis_date': datetime.now().isoformat(),
                        'vegetation_data': {
                            'ndvi': analysis_result['vegetation_data']['ndvi'],
                            'ndwi': analysis_result['vegetation_data']['ndwi'],
                            'health_score': analysis_result['vegetation_data']['health_score'],
                            'health_status': analysis_result['vegetation_data']['health_status'],
                            'time_series': analysis_result['vegetation_data']['time_series'],
                            # Ajouter directement les valeurs calculées ici
                            'croissance_estimee': anacarde_analysis.croissance_estimee,
                            'sante_globale': anacarde_analysis.sante_globale
                        },
                        'risk_data': {
                            'anthracnose_risk': {
                                'risk_level': anacarde_analysis.anthracnose_risk_level,
                                'risk_percentage': anacarde_analysis.risque_anthracnose
                            },
                            'health_risk': analysis_result['risk_data']['health_risk']
                        },
                        'images': analysis_result['images'],
                        'weather_data': analysis_result['weather_data'],
                        'recommendation': analysis_result['recommendation']
                    }
                }
                
                # Journalisation pour vérifier que les valeurs sont correctes
                print(f"Valeurs FINALES envoyées au frontend:")
                print(f"Croissance estimée: {simplified_response['croissance_estimee']}%")
                print(f"Santé globale: {simplified_response['sante_globale']}%")
                print(f"Risque d'anthracnose: {simplified_response['risque_anthracnose']}%")
                
                # Renvoyer la nouvelle structure simpliée au frontend
                return jsonify(simplified_response)
                
            except Exception as e:
                # Annuler la transaction en cas d'erreur
                db.session.rollback()
                print(f"Erreur lors de l'analyse de la parcelle: {str(e)}")
                import traceback
                traceback.print_exc()
                
                return jsonify({
                    'status': 'error',
                    'message': f"Erreur lors de l'analyse: {str(e)}"
                }), 500
                
        except Exception as e:
            print(f"Erreur lors de l'analyse: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': f"Erreur lors de l'analyse: {str(e)}"
            }), 500
    
    @app.route('/api/anacarde/parcels/<int:parcel_id>/latest_analysis', methods=['GET'])
    def get_latest_anacarde_analysis(parcel_id):
        """Récupère la dernière analyse d'une parcelle d'anacarde."""
        print("=" * 80)
        print(f"📊 CONSULTATION des données existantes pour parcelle {parcel_id}")
        print("=" * 80)
        try:
            # Vérifier si la parcelle existe
            parcel = Parcel.query.get(parcel_id)
            if not parcel:
                return jsonify({
                    'status': 'error',
                    'message': f"Parcelle {parcel_id} non trouvée"
                }), 404
            
            # Vérifier si une analyse existe
            anacarde_analysis = AnacardeAnalysis.query.filter_by(parcel_id=parcel_id).order_by(AnacardeAnalysis.analysis_date.desc()).first()
            if not anacarde_analysis or not anacarde_analysis.analysis_date:
                return jsonify({
                    'status': 'error',
                    'message': f"Aucune analyse trouvée pour la parcelle {parcel_id}"
                }), 404
                
            # Récupérer tous les champs disponibles pour les renvoyer au frontend
            print(f"Données d'analyse trouvées pour la parcelle {parcel_id}: ", vars(anacarde_analysis))
            
            # Extraire les informations de base de la parcelle pour éviter le problème de sérialisation JSON
            from geoalchemy2.shape import to_shape
            from shapely.geometry import mapping, shape as shapely_shape
            import json
            
            try:
                # Créer un dictionnaire avec les informations de base de la parcelle
                parcel_data = {
                    'id': parcel.id,
                    'name': parcel.name,
                    'user_id': parcel.user_id,
                }
                
                # Vérifier si geometry_json existe (format JSON stocké en BD)
                if hasattr(parcel, 'geometry_json') and parcel.geometry_json:
                    try:
                        # Parser le JSON de géométrie
                        geom_data = parcel.geometry_json if isinstance(parcel.geometry_json, dict) else json.loads(parcel.geometry_json)
                        parcel_data['geometry'] = geom_data
                        
                        # Créer un shape Shapely pour calculer le centroïde
                        shape = shapely_shape(geom_data)
                        centroid = shape.centroid
                        parcel_data['longitude'] = centroid.x
                        parcel_data['latitude'] = centroid.y
                        parcel_data['area_hectares'] = float(parcel.area_hectares) if parcel.area_hectares else None
                        print(f"Géométrie extraite de geometry_json: centroid=({centroid.x}, {centroid.y})")
                    except Exception as e:
                        print(f"Erreur lors du parsing de geometry_json: {e}")
                        # Utiliser des coordonnées par défaut pour le Nord Côte d'Ivoire
                        parcel_data['latitude'] = 9.5
                        parcel_data['longitude'] = -5.5
                elif hasattr(parcel, 'geometry') and parcel.geometry is not None:
                    # Ancien format avec PostGIS geometry
                    from geoalchemy2.shape import to_shape
                    shape = to_shape(parcel.geometry)
                    parcel_data['geometry'] = mapping(shape)
                    centroid = shape.centroid
                    parcel_data['longitude'] = centroid.x
                    parcel_data['latitude'] = centroid.y
                    parcel_data['area_hectares'] = float(parcel.area_hectares) if parcel.area_hectares else None
                else:
                    print("Aucune géométrie disponible, utilisation de coordonnées par défaut")
                    # Coordonnées par défaut pour le Nord Côte d'Ivoire (zone d'anacarde)
                    parcel_data['latitude'] = 9.5
                    parcel_data['longitude'] = -5.5
                
                # Générer des données météo directement
                from anacarde.utils.weather_data import WeatherDataManager
                weather_manager = WeatherDataManager()
                
                # Vérifier que les coordonnées sont disponibles
                latitude = parcel_data.get('latitude')
                longitude = parcel_data.get('longitude')
                print(f"Coordonnées pour la météo: lat={latitude}, lon={longitude}")
                
                # D'abord, essayer de récupérer les données depuis analysis_metadata (stockées lors de l'analyse)
                import json
                stored_metadata = None
                stored_time_series = []
                stored_weather_data = None
                
                if anacarde_analysis.analysis_metadata:
                    try:
                        stored_metadata = json.loads(anacarde_analysis.analysis_metadata) if isinstance(anacarde_analysis.analysis_metadata, str) else anacarde_analysis.analysis_metadata
                        stored_time_series = stored_metadata.get('time_series', [])
                        stored_weather_data = stored_metadata.get('weather_data', None)
                        print(f"Données récupérées de la BD: time_series={len(stored_time_series)} points, weather_data présent={bool(stored_weather_data)}")
                    except (json.JSONDecodeError, TypeError) as e:
                        print(f"Erreur lors du parsing des métadonnées: {e}")
                
                # Utiliser les données météo stockées si disponibles, sinon récupérer de NASA POWER
                if stored_weather_data and stored_weather_data.get('daily_data'):
                    weather_data = stored_weather_data
                    print("Utilisation des données météo stockées en BD")
                else:
                    # Récupérer les données météo depuis NASA POWER
                    weather_data = weather_manager.get_nasa_power_data(latitude, longitude)
                    print("Récupération de nouvelles données météo depuis NASA POWER")
                
                # Vérifier si les données météo sont complètes - PAS de données par défaut !
                if not weather_data or not isinstance(weather_data, dict) or not weather_data.get('daily_data'):
                    print("AVERTISSEMENT: Données météo non disponibles")
                    # Retourner une structure vide au lieu de données fictives
                    weather_data = {
                        'summary': {},
                        'daily_data': []
                    }
                
                # Vérifier la structure des données
                print(f"Structure des données météo: {list(weather_data.keys()) if isinstance(weather_data, dict) else 'Non dict'}")
                
                # Préparer les données d'analyse à partir des colonnes de la table
                print(f"Récupération des données d'analyse depuis la table anacarde_analyses (id={anacarde_analysis.id})")
                
                # Vérifier et récupérer les valeurs directement depuis les colonnes de la base de données
                print(f"Valeurs dans la base de données:")
                print(f"NDVI: {anacarde_analysis.ndvi_mean}, {anacarde_analysis.ndvi_min}, {anacarde_analysis.ndvi_max}")
                print(f"NDWI: {anacarde_analysis.ndwi_mean}, {anacarde_analysis.ndwi_min}, {anacarde_analysis.ndwi_max}")
                print(f"Images: {anacarde_analysis.image_path}, {anacarde_analysis.ndvi_image_path}")
                
                # Créer une structure standardisée pour le frontend
                # CORRECTION: Ne PAS utiliser de valeurs par défaut fictives - utiliser None
                satellite_results = {
                    # NDVI (indices de végétation normalisés) - PAS de valeurs par défaut
                    'ndvi_mean': float(anacarde_analysis.ndvi_mean) if anacarde_analysis.ndvi_mean is not None else None,
                    'ndvi_min': float(anacarde_analysis.ndvi_min) if anacarde_analysis.ndvi_min is not None else None,
                    'ndvi_max': float(anacarde_analysis.ndvi_max) if anacarde_analysis.ndvi_max is not None else None,
                    
                    # NDWI (indices d'eau normalisés) - PAS de valeurs par défaut
                    'ndwi_mean': float(anacarde_analysis.ndwi_mean) if anacarde_analysis.ndwi_mean is not None else None,
                    'ndwi_min': float(anacarde_analysis.ndwi_min) if anacarde_analysis.ndwi_min is not None else None, 
                    'ndwi_max': float(anacarde_analysis.ndwi_max) if anacarde_analysis.ndwi_max is not None else None,
                    
                    # Statut de santé - PAS de valeurs par défaut
                    'health_status': anacarde_analysis.health_status,
                    'confidence_score': float(anacarde_analysis.confidence_score) if anacarde_analysis.confidence_score is not None else None,
                    
                    # Information sur le risque d'anthracnose - utiliser les vraies valeurs de la BD
                    'anthracnose_risk': {
                        'level': anacarde_analysis.anthracnose_risk_level,
                        'percentage': int(float(anacarde_analysis.anthracnose_risk_score) * 100) if anacarde_analysis.anthracnose_risk_score is not None else None
                    },
                    
                    # Chemins des images - accès direct
                    'images': {
                        'rgb': anacarde_analysis.image_path,
                        'ndvi': anacarde_analysis.ndvi_image_path
                    }
                }
                
                print(f"📊 Données structurées pour le frontend (avec images):")
                print(f"   RGB: {satellite_results['images']['rgb']}")
                print(f"   NDVI: {satellite_results['images']['ndvi']}")
                
                # CORRECTION: Utiliser stored_metadata qui a déjà été parsé en dict
                # (analysis_metadata est la string JSON brute de la BD)
                
                # Définir un objet d'analyse selon les données disponibles
                if stored_metadata:
                    # Si des données d'analyse sont disponibles, les utiliser
                    last_analysis = {
                        'status': 'success',
                        'parcel_id': parcel_data['id'],
                        'parcel_name': parcel_data['name'],
                        'analysis_date': anacarde_analysis.analysis_date.isoformat() if anacarde_analysis.analysis_date else datetime.utcnow().isoformat(),
                        
                        # Données simples pour accès rapide
                        'ndvi_mean': satellite_results.get('ndvi_mean'),
                        'ndwi_mean': satellite_results.get('ndwi_mean'),
                        'health_status': satellite_results.get('health_status'),
                        'risk_level': anacarde_analysis.anthracnose_risk_level,
                        
                        # IMPORTANT: Vérification de l'existence et de la validité des valeurs calculées dans la BD
                        # VALEURS CLÉS - utiliser les valeurs exactes de la BD sans aucun calcul additionnel
                        'croissance_estimee': anacarde_analysis.croissance_estimee,
                        'sante_globale': anacarde_analysis.sante_globale,
                        'risque_anthracnose': anacarde_analysis.risque_anthracnose,
                        
                        # Structure complète pour le frontend
                        'vegetation_data': {
                            # Structure attendue par le frontend
                            'ndvi': satellite_results.get('ndvi_mean'),  # Valeur unique pour l'affichage
                            'ndwi': satellite_results.get('ndwi_mean'),  # Valeur unique pour l'affichage
                            # Structure détaillée pour les graphiques
                            'ndvi_details': {
                                'mean': satellite_results.get('ndvi_mean'),
                                'min': satellite_results.get('ndvi_min'),
                                'max': satellite_results.get('ndvi_max')
                            },
                            'ndwi_details': {
                                'mean': satellite_results.get('ndwi_mean'),
                                'min': satellite_results.get('ndwi_min'),
                                'max': satellite_results.get('ndwi_max')
                            },
                            # IMPORTANT: Utiliser les valeurs calculées de la BD ici aussi
                            'croissance_estimee': anacarde_analysis.croissance_estimee,
                            'sante_globale': anacarde_analysis.sante_globale,
                            # Conserver health_score et health_status pour compatibilité
                            'health_score': anacarde_analysis.sante_globale, # Utiliser santé globale au lieu de calculer
                            'health_status': satellite_results.get('health_status'),
                            # UTILISER les time_series STOCKÉES en BD au lieu de générer
                            'time_series': stored_time_series
                        },
                        
                        # Données de risque
                        'risk_data': {
                            'anthracnose_risk': {
                                'risk_level': anacarde_analysis.anthracnose_risk_level or 'INCONNU',
                                'risk_percentage': anacarde_analysis.risque_anthracnose # Utiliser la valeur BD
                            },
                            # CORRECTION: Pas de valeurs fictives pour health_risk
                            'health_risk': {
                                'risk_level': 'BON' if anacarde_analysis.sante_globale and anacarde_analysis.sante_globale > 70 else ('MOYEN' if anacarde_analysis.sante_globale and anacarde_analysis.sante_globale > 50 else 'FAIBLE' if anacarde_analysis.sante_globale else None),
                                'risk_percentage': round(100 - anacarde_analysis.sante_globale) if anacarde_analysis.sante_globale else None
                            },
                            'risk_factors': []
                        },
                        
                        # Images satellite
                        'images': satellite_results.get('images', {
                            'rgb': None,
                            'ndvi': None
                        }),
                        
                        # Données météo
                        'weather_data': weather_data,
                        
                        # Recommandation
                        'recommendation': anacarde_analysis.recommendation or "Surveillez les conditions d'humidité et de température pour prévenir l'anthracnose."
                    }
                else:
                    # Même si pas de analysis_metadata, utiliser les valeurs de la BD
                    print("Aucune donnée d'analyse disponible dans analysis_metadata, mais on utilise toujours les valeurs de la BD")
                    print(f"Images récupérées de la BD: RGB={anacarde_analysis.image_path}, NDVI={anacarde_analysis.ndvi_image_path}")
                
                    # CORRECTION: Ce bloc était mal indenté - il écrasait le last_analysis créé dans le if
                    last_analysis = {
                        'status': 'success',
                        'parcel_id': parcel_data['id'],
                        'parcel_name': parcel_data['name'],
                        'analysis_date': anacarde_analysis.analysis_date.isoformat() if anacarde_analysis.analysis_date else datetime.utcnow().isoformat(),
                        'risk_level': anacarde_analysis.anthracnose_risk_level,
                        # IMPORTANT: ajouter les valeurs calculées au niveau racine
                        'croissance_estimee': anacarde_analysis.croissance_estimee,
                        'sante_globale': anacarde_analysis.sante_globale,
                        'risque_anthracnose': anacarde_analysis.risque_anthracnose,
                        'weather_data': weather_data,
                        'vegetation_data': {
                            # Valeurs pour l'affichage prioritairement depuis la BD
                            'ndvi': anacarde_analysis.ndvi_mean if hasattr(anacarde_analysis, 'ndvi_mean') and anacarde_analysis.ndvi_mean is not None else None,
                            'ndwi': anacarde_analysis.ndwi_mean if hasattr(anacarde_analysis, 'ndwi_mean') and anacarde_analysis.ndwi_mean is not None else None,
                            # Ajouter les valeurs calculées de la BD
                            'croissance_estimee': anacarde_analysis.croissance_estimee,
                            'sante_globale': anacarde_analysis.sante_globale,
                            # Structure détaillée
                            'ndvi_details': {
                                'mean': anacarde_analysis.ndvi_mean if hasattr(anacarde_analysis, 'ndvi_mean') and anacarde_analysis.ndvi_mean is not None else None,
                                'min': anacarde_analysis.ndvi_min if hasattr(anacarde_analysis, 'ndvi_min') and anacarde_analysis.ndvi_min is not None else None,
                                'max': anacarde_analysis.ndvi_max if hasattr(anacarde_analysis, 'ndvi_max') and anacarde_analysis.ndvi_max is not None else None
                            },
                            'ndwi_details': {
                                'mean': anacarde_analysis.ndwi_mean if hasattr(anacarde_analysis, 'ndwi_mean') and anacarde_analysis.ndwi_mean is not None else None,
                                'min': anacarde_analysis.ndwi_min if hasattr(anacarde_analysis, 'ndwi_min') and anacarde_analysis.ndwi_min is not None else None,
                                'max': anacarde_analysis.ndwi_max if hasattr(anacarde_analysis, 'ndwi_max') and anacarde_analysis.ndwi_max is not None else None
                            },
                            'health_score': anacarde_analysis.sante_globale,  # Utiliser la valeur de BD
                            # Pas de time_series disponibles car pas de metadata - liste vide
                            'time_series': []
                        },
                        'risk_data': {
                            'anthracnose_risk': {
                                'risk_level': anacarde_analysis.anthracnose_risk_level or 'INCONNU',
                                'risk_percentage': anacarde_analysis.risque_anthracnose  # Utiliser la valeur de la BD
                            },
                            # CORRECTION: Pas de valeurs fictives pour health_risk
                            'health_risk': {
                                'risk_level': 'BON' if anacarde_analysis.sante_globale and anacarde_analysis.sante_globale > 70 else ('MOYEN' if anacarde_analysis.sante_globale and anacarde_analysis.sante_globale > 50 else 'FAIBLE' if anacarde_analysis.sante_globale else None),
                                'risk_percentage': round(100 - anacarde_analysis.sante_globale) if anacarde_analysis.sante_globale else None
                            }
                        },
                        # Images satellite - URLs de la BD
                        'images': {
                            'rgb': anacarde_analysis.image_path,
                            'ndvi': anacarde_analysis.ndvi_image_path
                        },
                        'recommendation': "Surveillez les conditions d'humidité et de température pour prévenir l'anthracnose."
                    }
                
                # Renvoyer les données d'analyse au frontend
                # Fusion des données avec status=success pour que le frontend les traite correctement
                last_analysis['status'] = 'success'
                return jsonify(last_analysis)
                
            except Exception as e:
                print(f"Erreur lors de l'analyse: {str(e)}")
                import traceback
                traceback.print_exc()
                
                # Retourner une réponse d'erreur
                return jsonify({
                    'status': 'error',
                    'message': f"Erreur lors du traitement des données: {str(e)}"
                }), 500
        
        except Exception as e:
            print(f"ERREUR lors de la récupération de l'analyse d'anacarde pour la parcelle {parcel_id}: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': f"Erreur lors de la récupération de l'analyse: {str(e)}"
            }), 500
    
    @app.route('/api/anacarde/images/check', methods=['POST'])
    def check_images_availability():
        """
        Vérifie si les images satellites sont encore disponibles sur le serveur.
        Utilisé par le frontend pour afficher un message approprié si les images ont expiré.
        
        Body JSON attendu:
        {
            "rgb_path": "/static/generated_images/parcels/parcel_1_rgb_20241216.png",
            "ndvi_path": "/static/generated_images/parcels/parcel_1_ndvi_20241216.png"
        }
        
        Returns:
            JSON avec le statut de disponibilité de chaque image
        """
        try:
            data = request.get_json()
            if not data:
                return jsonify({'status': 'error', 'message': 'Données manquantes'}), 400
            
            rgb_path = data.get('rgb_path')
            ndvi_path = data.get('ndvi_path')
            
            # Vérifier si les images existent
            rgb_exists = AnacardeSatelliteProcessor.check_image_exists(rgb_path)
            ndvi_exists = AnacardeSatelliteProcessor.check_image_exists(ndvi_path)
            
            return jsonify({
                'status': 'success',
                'rgb': {
                    'path': rgb_path,
                    'available': rgb_exists,
                    'message': None if rgb_exists else 'Image expirée - Lancez une nouvelle analyse pour actualiser les images.'
                },
                'ndvi': {
                    'path': ndvi_path,
                    'available': ndvi_exists,
                    'message': None if ndvi_exists else 'Image expirée - Lancez une nouvelle analyse pour actualiser les images.'
                },
                'all_available': rgb_exists and ndvi_exists
            })
            
        except Exception as e:
            print(f"Erreur lors de la vérification des images: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': f"Erreur: {str(e)}"
            }), 500
    
    # Message de confirmation de l'enregistrement des routes
    print("Routes d'anacarde avancées enregistrées avec succès.")
    
    return
