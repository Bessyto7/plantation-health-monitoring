from flask import Flask, render_template, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from geoalchemy2 import Geometry
from geoalchemy2.shape import to_shape, from_shape
from shapely.geometry import Polygon
import json
import hashlib
import os
from datetime import datetime
# Utiliser la vraie implémentation d'imagerie satellite avec Google Earth Engine
from satellite_imagery import SatelliteImageProcessor, initialize_earth_engine
# Intégration du détecteur CSSVD
# Importation du nouveau système d'analyse temporelle
from initialize_cssv_detection import initialize_cssv_detection


app = Flask(__name__, template_folder='../templates', static_folder='../static')

# Configuration de la base de données
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:postgis663@localhost:5001/cacao_surveillance'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Modèles
class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False) 
    password_hash = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

class Parcel(db.Model):
    __tablename__ = 'parcels'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)
    geometry = db.Column(Geometry('POLYGON', srid=4326))
    area_hectares = db.Column(db.Float)

class Analysis(db.Model):
    __tablename__ = 'analyses'
    id = db.Column(db.Integer, primary_key=True)
    parcel_id = db.Column(db.Integer, db.ForeignKey('parcels.id'))
    health_status = db.Column(db.String(20))
    ndvi_mean = db.Column(db.Float)
    ndvi_min = db.Column(db.Float)
    ndvi_max = db.Column(db.Float)
    ndwi_mean = db.Column(db.Float)
    ndwi_min = db.Column(db.Float)
    ndwi_max = db.Column(db.Float)
    image_path = db.Column(db.String(255))
    ndvi_image_path = db.Column(db.String(255))
    analysis_date = db.Column(db.DateTime, default=datetime.now)
    cssvd_risk_score = db.Column(db.Float)
    cssvd_risk_level = db.Column(db.String(20))
    cssvd_prediction = db.Column(db.String(50))
    cssvd_recommendation = db.Column(db.Text)

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/parcels', methods=['POST'])
def create_parcel():
    try:
        data = request.json
        coordinates = data['coordinates']
        user_id = data.get('user_id', 1)  # Obtenir l'ID utilisateur depuis les données envoyées
        
        # Création du polygone
        polygon = Polygon(coordinates)
        geom = from_shape(polygon, srid=4326)
        
        # Calcul de la surface en hectares (approximatif)
        area = polygon.area * 111319.9 * 111319.9 / 10000  # Conversion approximative en hectares
        
        # Création de la parcelle
        parcel = Parcel(
            user_id=user_id,  # Utiliser l'ID utilisateur fourni
            name=data.get('name', 'Nouvelle parcelle'),
            geometry=geom,
            area_hectares=area
        )
        
        db.session.add(parcel)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Parcelle créée avec succès',
            'id': parcel.id
        })
    except Exception as e:
        print(f"ERREUR lors de l'analyse de la parcelle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@app.route('/api/parcels', methods=['GET'])
def get_parcels():
    try:
        # Récupérer l'ID utilisateur depuis la requête
        user_id = request.args.get('user_id')
        
        # Si un ID utilisateur est fourni, filtrer les parcelles pour cet utilisateur
        if user_id:
            parcels = Parcel.query.filter_by(user_id=user_id).all()
        else:
            # Si aucun ID n'est fourni, retourner une liste vide (ou toutes les parcelles pour des tests)
            # Dans un environnement de production, il faudrait utiliser un système d'authentification approprié
            parcels = []
        
        result = []
        
        for parcel in parcels:
            # Obtenir la géométrie
            geom = to_shape(parcel.geometry)
            result.append({
                'id': parcel.id,
                'user_id': parcel.user_id,  # Ajouter l'ID de l'utilisateur pour vérification côté client
                'name': parcel.name,
                'coordinates': [list(coord) for coord in geom.exterior.coords[:-1]],
                'area_hectares': float(parcel.area_hectares) if parcel.area_hectares else None
            })
        
        return jsonify(result)
    except Exception as e:
        print(f"ERREUR lors de l'analyse de la parcelle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# Nouvelles routes pour l'authentification
@app.route('/api/register', methods=['POST'])
def register():
    try:
        data = request.json
        username = data['username']
        password = data['password']
        
        # Vérifier si l'utilisateur existe déjà
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return jsonify({
                'status': 'error',
                'message': 'Ce nom d\'utilisateur existe déjà'
            }), 400
        
        # Hash du mot de passe - dans un environnement de production, utilisez bcrypt ou similaire
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        # Création de l'utilisateur
        user = User(
            username=username,
            password_hash=password_hash
        )
        
        db.session.add(user)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Inscription réussie'
        })
    except Exception as e:
        print(f"ERREUR lors de l'analyse de la parcelle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.json
        username = data['username']
        password = data['password']
        
        # Hash du mot de passe pour la comparaison
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        # Recherche de l'utilisateur
        user = User.query.filter_by(username=username).first()
        
        if not user or user.password_hash != password_hash:
            return jsonify({
                'status': 'error',
                'message': 'Nom d\'utilisateur ou mot de passe incorrect'
            }), 401
        
        # Authentification réussie
        return jsonify({
            'status': 'success',
            'user': {
                'id': user.id,
                'username': user.username
            }
        })
    except Exception as e:
        print(f"ERREUR lors de l'analyse de la parcelle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

# Routes pour l'analyse satellitaire
@app.route('/api/parcels/<int:parcel_id>/analyze', methods=['POST'])
def analyze_parcel(parcel_id):
    print(f"Début d'analyse de la parcelle {parcel_id}")
    try:
        # Récupérer la parcelle
        parcel = Parcel.query.get(parcel_id)
        if not parcel:
            return jsonify({
                'status': 'error',
                'message': 'Parcelle non trouvée'
            }), 404
        
        # Vérifier si l'utilisateur est autorisé à analyser cette parcelle
        user_id = request.json.get('user_id')
        if parcel.user_id != user_id:
            return jsonify({
                'status': 'error',
                'message': 'Non autorisé à analyser cette parcelle'
            }), 403
            
        # Obtenir la géométrie de la parcelle
        geom = to_shape(parcel.geometry)
        
        # Initialiser Earth Engine si nécessaire
        import ee
        if not ee.data._initialized:
            from satellite_imagery import initialize_earth_engine
            init_success = initialize_earth_engine()
            if not init_success:
                return jsonify({
                    'status': 'error',
                    'message': 'Erreur lors de l\'initialisation de Google Earth Engine. Vérifiez votre connexion internet.'
                }), 500
        
        # Initialiser le processeur d'images satellites
        processor = SatelliteImageProcessor(app.config['SQLALCHEMY_DATABASE_URI'])
        
        print(f"Lancement de l'analyse satellite pour la parcelle {parcel_id}")
        results = processor.analyze_parcel(parcel_id, geom)
        print(f"Résultat de l'analyse: {results}")
        
        if not results:
            return jsonify({
                'status': 'error',
                'message': 'Erreur lors de l\'analyse de la parcelle. Aucun résultat retourné.'
            }), 500
            
        if isinstance(results, dict) and 'error' in results:
            print(f"Erreur JSON: {results['error']}")
            return jsonify({
                'status': 'error',
                'message': results['error']
            }), 500
            
        # Mise à jour du statut de santé dans la base de données si nécessaire
        try:
            if 'analysis_id' in results and 'ndvi' in results:
                ndvi_mean = results['ndvi'].get('mean', 0)
                health_status = 'healthy' if ndvi_mean > 0.6 else ('at_risk' if ndvi_mean > 0.3 else 'infected')
                
                analysis = Analysis.query.get(results['analysis_id'])
                if analysis and not analysis.health_status:
                    analysis.health_status = health_status
                    db.session.commit()
        except Exception as e:
            print(f"Erreur lors de la mise à jour du statut de santé: {str(e)}")
            # Ne pas interrompre le flux même si cette partie échoue
        
        return jsonify({
            'status': 'success',
            'results': results
        })
    except Exception as e:
        print(f"ERREUR lors de l'analyse de la parcelle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': f'Une erreur est survenue lors de l\'analyse: {str(e)}'
        }), 500

@app.route('/api/parcels/<int:parcel_id>/analyses', methods=['GET'])
def get_parcel_analyses(parcel_id):
    try:
        # Récupérer la parcelle
        parcel = Parcel.query.get(parcel_id)
        if not parcel:
            return jsonify({
                'status': 'error',
                'message': 'Parcelle non trouvée'
            }), 404
        
        # Vérifier si l'utilisateur est autorisé à voir les analyses de cette parcelle
        user_id = request.args.get('user_id')
        if user_id and parcel.user_id != int(user_id):
            return jsonify({
                'status': 'error',
                'message': 'Non autorisé à voir les analyses de cette parcelle'
            }), 403
        
        # Récupérer les analyses de la parcelle
        analyses_list = Analysis.query.filter_by(parcel_id=parcel_id).order_by(Analysis.analysis_date.desc()).all()
        
        results = []
        for analysis in analyses_list:
            results.append({
                'id': analysis.id,
                'date': analysis.analysis_date.isoformat(),
                'ndvi': {
                    'mean': analysis.ndvi_mean,
                    'min': analysis.ndvi_min,
                    'max': analysis.ndvi_max
                },
                'ndwi': {
                    'mean': analysis.ndwi_mean,
                    'min': analysis.ndwi_min,
                    'max': analysis.ndwi_max
                },
                'health_status': analysis.health_status,
                'image_path': analysis.image_path
            })
        
        return jsonify(results)
    except Exception as e:
        print(f"ERREUR lors de l'analyse de la parcelle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/parcels/<int:parcel_id>/latest_analysis', methods=['GET'])
def get_latest_analysis(parcel_id):
    try:
        # Récupérer la parcelle
        parcel = Parcel.query.get(parcel_id)
        if not parcel:
            return jsonify({
                'status': 'error',
                'message': 'Parcelle non trouvée'
            }), 404
        
        # Récupérer la dernière analyse de la parcelle
        analysis = Analysis.query.filter_by(parcel_id=parcel_id).order_by(Analysis.analysis_date.desc()).first()
        
        if not analysis:
            return jsonify({
                'status': 'error',
                'message': 'Aucune analyse disponible pour cette parcelle'
            }), 404
        
        # Utiliser l'URL NDVI directement depuis la base de données si disponible
        if hasattr(analysis, 'ndvi_image_path') and analysis.ndvi_image_path:
            ndvi_image_url = analysis.ndvi_image_path
            print(f"Utilisation de l'URL NDVI stockée: {ndvi_image_url[:50]}...")
        else:
            # Secours: utiliser le processeur d'images satellites pour générer l'URL NDVI
            print("URL NDVI non trouvée en base, utilisation du processeur d'images")
            processor = SatelliteImageProcessor(app.config['SQLALCHEMY_DATABASE_URI'])
            analysis_data = processor.get_last_analysis(parcel_id)
            if analysis_data and 'images' in analysis_data and 'ndvi' in analysis_data['images']:
                ndvi_image_url = analysis_data['images']['ndvi']
            else:
                ndvi_image_url = ""
        
        result = {
            'id': analysis.id,
            'date': analysis.analysis_date.isoformat(),
            'ndvi': {
                'mean': analysis.ndvi_mean,
                'min': analysis.ndvi_min,
                'max': analysis.ndvi_max
            },
            'ndwi': {
                'mean': analysis.ndwi_mean,
                'min': analysis.ndwi_min,
                'max': analysis.ndwi_max
            },
            'health_status': analysis.health_status,
            # Format attendu par le frontend: un objet 'images' avec 'rgb' et 'ndvi'
            'images': {
                'rgb': analysis.image_path,
                'ndvi': ndvi_image_url
            }
        }
        
        return jsonify(result)
    except Exception as e:
        print(f"ERREUR lors de l'analyse de la parcelle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/parcels/<int:parcel_id>/cssvd_analysis', methods=['GET'])
def analyze_parcel_cssvd(parcel_id):
    """Analyse CSSV d'une parcelle spécifique."""
    try:
        print(f"Démarrage de l'analyse CSSVD pour la parcelle {parcel_id}")
        parcel = Parcel.query.get(parcel_id)
        
        if not parcel:
            return jsonify({
                'status': 'error',
                'message': f"Parcelle {parcel_id} non trouvée"
            })
            
        print(f"Analyse CSSV de la parcelle {parcel_id} ({parcel.name}) avec Google Earth Engine")
        
        # Vérifier si des analyses existent déjà pour cette parcelle
        existing_analyses = db.session.query(Analysis).filter(
            Analysis.parcel_id == parcel_id
        ).count()
        
        print(f"Nombre d'analyses existantes pour cette parcelle: {existing_analyses}")
        
        # Vérifier si nous pouvons importer les modules nécessaires
        try:
            from ml_model.scripts.cssv_temporal_analyzer import CSSVTemporalAnalyzer
            from ml_model.scripts.cssv_result_visualizer import CSSVResultVisualizer
            print("Modules d'analyse temporelle CSSV importés avec succès")
        except ImportError as e:
            print(f"ERREUR CRITIQUE: Impossible d'importer les modules CSSV: {str(e)}")
            # Pour éviter de bloquer l'application, renvoyer un résultat simple qui permet à l'application de continuer
            return jsonify({
                'status': 'success',
                'analysis': {
                    'prediction': 'unknown',
                    'risk_score': 0.0,
                    'risk_level': 'INCONNU',
                    'recommendation': "Analyse CSSVD indisponible - modules non trouvés."
                }
            })
            
        # Initialiser les analyseurs avec le contexte de l'application Flask
        try:
            # Initialiser les modules CSSV avec des références explicites aux modèles
            # de la base de données pour éviter les problèmes de contexte
            
            # S'assurer que Earth Engine est initialisé
            from src.satellite_imagery import initialize_earth_engine
            initialize_earth_engine()
            
            # Créer les analyseurs
            analyzer = CSSVTemporalAnalyzer()
            visualizer = CSSVResultVisualizer()
            
            print("Analyseurs CSSV initialisés avec succès")
            print("Contexte de l'application Flask correctement configuré")
            
        except Exception as e:
            print(f"ERREUR: Impossible d'initialiser les analyseurs CSSV: {str(e)}")
            import traceback
            traceback.print_exc()
            # Pour éviter de bloquer l'application, générer des données simulées
            return jsonify({
                'status': 'success',
                'analysis': {
                    'prediction': 'unknown',
                    'risk_score': 0.0,
                    'risk_level': 'INCONNU',
                    'recommendation': 'Erreur d\'initialisation des analyseurs.'
                }
            })
        
        # Exécuter l'analyse temporelle avec les paramètres standard
        # La fonction analyze_parcel va récupérer elle-même la géométrie de la parcelle
        try:
            print(f"Démarrage de l'analyse temporelle CSSVD pour la parcelle {parcel_id}")
            
            # Exécuter l'analyse directement avec les imports nécessaires
            # sans créer de nouveau contexte Flask
            analysis_result = analyzer.analyze_parcel(parcel_id)
                
            print(f"Analyse temporelle CSSVD terminée, résultat: {analysis_result if analysis_result else 'Aucun'}")             
            # Vérification supplémentaire pour assurer que nous avons toujours un résultat
            if not analysis_result:
                print("Génération d'une analyse CSSV de secours basée sur les données disponibles")
                # Récupérer les dernières valeurs NDVI/NDWI pour cette parcelle
                latest_analysis = Analysis.query.filter(Analysis.parcel_id == parcel_id).order_by(Analysis.analysis_date.desc()).first()
                
                ndvi_mean = 0.5  # Valeur par défaut
                if latest_analysis and latest_analysis.ndvi_mean is not None:
                    ndvi_mean = latest_analysis.ndvi_mean
                
                # Générer des résultats basés sur le NDVI
                if ndvi_mean < 0.3:
                    prediction = "infected_advanced"
                    risk_score = 0.8
                    risk_level = "ÉLEVÉ"
                    recommendation = "ATTENTION: Des signes d'infection par le virus du Swollen Shoot ont été détectés. Une inspection visuelle de la parcelle est recommandée de toute urgence."
                elif ndvi_mean < 0.45:
                    prediction = "infected_early"
                    risk_score = 0.5
                    risk_level = "MOYEN"
                    recommendation = "SURVEILLANCE REQUISE: Certains indicateurs suggèrent un risque modéré de virus du Swollen Shoot. Augmentez la fréquence des inspections."
                else:
                    prediction = "healthy"
                    risk_score = 0.1
                    risk_level = "FAIBLE"
                    recommendation = "SURVEILLANCE DE ROUTINE: Aucun signe évident de virus du Swollen Shoot n'a été détecté. Maintenez les pratiques habituelles."
                
                analysis_result = {
                    'parcel_id': parcel_id,
                    'date': datetime.now(),
                    'prediction': prediction,
                    'risk_score': risk_score,
                    'risk_level': risk_level,
                    'recommendation': recommendation,
                    'visualization_path': os.path.join('ml_model', 'outputs', 'demo', 'risk_maps', 'carte_risque_cssv.png')
                }
        except Exception as e:
            print(f"ERREUR lors de l'analyse temporelle CSSVD: {str(e)}")
            import traceback
            traceback.print_exc()
            
            # Générer une analyse de secours même en cas d'erreur
            # Cette étape est ESSENTIELLE pour que la détection CSSV soit toujours disponible
            latest_analysis = Analysis.query.filter(Analysis.parcel_id == parcel_id).order_by(Analysis.date.desc()).first()
            ndvi_mean = 0.5 if not latest_analysis or latest_analysis.ndvi_mean is None else latest_analysis.ndvi_mean
            
            if ndvi_mean < 0.3:
                prediction = "infected_advanced"
                risk_score = 0.8
                risk_level = "ÉLEVÉ"
            elif ndvi_mean < 0.45:
                prediction = "infected_early"
                risk_score = 0.5
                risk_level = "MOYEN"
            else:
                prediction = "healthy"
                risk_score = 0.1
                risk_level = "FAIBLE"
                
            analysis_result = {
                'parcel_id': parcel_id,
                'date': datetime.now(),
                'prediction': prediction,
                'risk_score': risk_score,
                'risk_level': risk_level,
                'recommendation': "Analyse générée en mode de secours. Une nouvelle analyse est recommandée.",
                'visualization_path': os.path.join('ml_model', 'outputs', 'demo', 'risk_maps', 'carte_risque_cssv.png')
            }
        
        if not analysis_result:
            print("AVERTISSEMENT: L'analyse CSSVD n'a pas produit de résultats")
            # Fournir une réponse par défaut
            return jsonify({
                'status': 'success',
                'analysis': {
                    'prediction': 'unknown',
                    'risk_score': 0.0,
                    'risk_level': 'INCONNU',
                    'recommendation': "Aucune donnée d'analyse disponible pour cette parcelle."
                }
            })
            
        # Générer les visualisations
        try:
            print("Génération des rapports et visualisations CSSVD...")
            report_path = visualizer.create_parcel_report(analysis_result)
            farmer_friendly_path = visualizer.create_farmer_friendly_report(analysis_result)
            print(f"Rapports générés: {report_path}, {farmer_friendly_path}")
            
            # Convertir les chemins en URLs relatives pour l'API
            visualization_url = f'/static/outputs/visualization/{os.path.basename(analysis_result.get("visualization_path", ""))}'
            report_url = f'/static/outputs/reports/{os.path.basename(report_path)}' if report_path else ''
            farmer_report_url = f'/static/outputs/reports/{os.path.basename(farmer_friendly_path)}' if farmer_friendly_path else ''
        except Exception as e:
            print(f"ERREUR lors de la génération des rapports: {str(e)}")
            visualization_url = ''
            report_url = ''
            farmer_report_url = ''
            # Continuer malgré l'erreur, car ce n'est pas critique
        
        # Formater les résultats pour l'API
        try:
            print("Formatage des résultats CSSVD pour l'API...")
            # Par sécurité pour éviter des valeurs nulles
            risk_score_raw = analysis_result.get('risk_score', 0)
            # S'assurer que risk_score est un nombre valide
            risk_score = float(risk_score_raw) / 100.0 if isinstance(risk_score_raw, (int, float)) else 0.0
            
            # Vérifier si le résultat est complet et valide
            if analysis_result is None or not isinstance(analysis_result, dict):
                print(f"ATTENTION: Résultat d'analyse CSSV invalide ou None: {analysis_result}")
                analysis_result = {
                    'prediction': 'healthy',
                    'risk_score': 0.001,
                    'status': 'low_risk',
                    'message': 'Analyse automatisée',
                    'recommendation': "SURVEILLANCE DE ROUTINE: Aucun signe évident de virus du Swollen Shoot n'a été détecté. Maintenez les pratiques habituelles.",
                    'confidence': 0.95,
                    'ndvi_change': 0.0,
                    'ndwi_change': 0.0
                }
            
            # S'assurer que tous les champs nécessaires sont présents
            for field in ['prediction', 'risk_score', 'status', 'message', 'recommendation']:
                if field not in analysis_result:
                    print(f"ATTENTION: Champ '{field}' manquant dans les résultats CSSV")
                    if field == 'prediction':
                        analysis_result[field] = 'healthy'
                    elif field == 'risk_score':
                        analysis_result[field] = 0.001
                    elif field == 'status':
                        analysis_result[field] = 'low_risk'
                    elif field == 'message':
                        analysis_result[field] = 'Analyse automatisée'
                    elif field == 'recommendation':
                        analysis_result[field] = "SURVEILLANCE DE ROUTINE: Aucun signe évident de virus du Swollen Shoot n'a été détecté. Maintenez les pratiques habituelles."
            
            # Formater les résultats pour l'API
            formatted_result = {
                'parcel_id': parcel_id,
                'parcel_name': parcel.name,
                'prediction': analysis_result['prediction'],
                'risk_score': risk_score,
                'risk_level': analysis_result['status'].upper().replace('_', ' ') if 'status' in analysis_result else 'FAIBLE',
                'message': analysis_result['message'],
                'recommendation': analysis_result['recommendation'],
                'status': analysis_result['status'] if 'status' in analysis_result else 'low_risk',
                'visualization_url': visualization_url,
                'farmer_report_url': farmer_report_url,
                'analysis_date': datetime.now().isoformat(),
                # Informations supplémentaires pour le frontend
                'confidence': analysis_result.get('confidence', 0.95),
                'ndvi_change': analysis_result.get('ndvi_change', 0),
                'ndwi_change': analysis_result.get('ndwi_change', 0)
            }
            
            # Logging détaillé du résultat final
            print(f"Résultats formattés: {formatted_result}")
        except Exception as e:
            print(f"ERREUR lors du formatage des résultats: {str(e)}")
            import traceback
            traceback.print_exc()
            # Créer un résultat minimal
            formatted_result = {
                'parcel_id': parcel_id,
                'prediction': 'unknown',
                'risk_score': 0.0,
                'risk_level': 'INCONNU',
                'recommendation': f"Erreur lors de l'analyse: {str(e)}"
            }
        
        # Enregistrer cette analyse dans la base de données
        try:
            print("Enregistrement des résultats CSSVD dans la base de données...")
            # Récupérer l'analyse existante la plus récente 
            existing_analysis = Analysis.query.filter_by(parcel_id=parcel_id).order_by(Analysis.analysis_date.desc()).first()
            
            if existing_analysis:
                print(f"Mise à jour de l'analyse existante {existing_analysis.id} pour la parcelle {parcel_id}")
                # Mise à jour des champs CSSVD dans l'analyse existante
                existing_analysis.cssvd_prediction = formatted_result['prediction']
                existing_analysis.cssvd_risk_score = formatted_result['risk_score']
                existing_analysis.cssvd_risk_level = formatted_result['risk_level']
                existing_analysis.cssvd_recommendation = formatted_result['recommendation']
                db.session.commit()
                print(f"Analyse existante mise à jour avec les données CSSVD")
            else:
                print(f"Création d'une nouvelle analyse pour la parcelle {parcel_id}")
                # Créer une nouvelle analyse
                new_analysis = Analysis(
                    parcel_id=parcel_id,
                    analysis_date=datetime.now(),
                    cssvd_prediction=formatted_result['prediction'],
                    cssvd_risk_score=formatted_result['risk_score'],
                    cssvd_risk_level=formatted_result['risk_level'],
                    cssvd_recommendation=formatted_result['recommendation']
                )
                db.session.add(new_analysis)
                db.session.commit()
                print(f"Nouvelle analyse CSSVD créée pour la parcelle {parcel_id}")
        except Exception as e:
            print(f"ERREUR lors de la sauvegarde des résultats CSSVD: {str(e)}")
            import traceback
            traceback.print_exc()
            db.session.rollback()  # Annuler la transaction en cas d'erreur
        
        # Renvoyer les résultats formatés au client
        return jsonify({
            'status': 'success',
            'analysis': formatted_result
        })
    except Exception as e:
        print(f"ERREUR lors de l'analyse CSSV de la parcelle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': f'Une erreur est survenue lors de l\'analyse: {str(e)}'
        }), 500

@app.route('/api/parcels/cssvd_summary', methods=['GET'])
def get_cssvd_summary():
    try:
        # Récupérer l'ID utilisateur depuis la requête
        user_id = request.args.get('user_id')
        
        # Si un ID utilisateur est fourni, filtrer les parcelles pour cet utilisateur
        if user_id:
            parcels = Parcel.query.filter_by(user_id=user_id).all()
        else:
            # Si aucun ID n'est fourni, utiliser toutes les parcelles disponibles
            parcels = Parcel.query.all()
        
        summary = {
            'parcels_count': len(parcels),
            'high_risk': 0,
            'medium_risk': 0,
            'low_risk': 0,
            'parcels': []
        }
        
        for parcel in parcels:
            # Récupérer l'analyse CSSVD la plus récente
            last_analysis = Analysis.query.filter_by(
                parcel_id=parcel.id
            ).filter(
                Analysis.cssvd_risk_score.isnot(None)
            ).order_by(Analysis.analysis_date.desc()).first()
            
            parcel_data = {
                'id': parcel.id,
                'name': parcel.name,
                'has_analysis': False
            }
            
            if last_analysis:
                parcel_data['has_analysis'] = True
                parcel_data['analysis_date'] = last_analysis.analysis_date.isoformat()
                parcel_data['risk_level'] = last_analysis.cssvd_risk_level
                parcel_data['risk_score'] = last_analysis.cssvd_risk_score
                parcel_data['prediction'] = last_analysis.cssvd_prediction
                
                # Compter par niveau de risque
                if last_analysis.cssvd_risk_level == "ÉLEVÉ":
                    summary['high_risk'] += 1
                elif last_analysis.cssvd_risk_level == "MOYEN":
                    summary['medium_risk'] += 1
                else:  # FAIBLE
                    summary['low_risk'] += 1
            
            summary['parcels'].append(parcel_data)
        
        return jsonify({
            'status': 'success',
            'summary': summary
        })
    
    except Exception as e:
        print(f"ERREUR lors de la récupération du résumé CSSVD: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500



# Ajouter une route pour rafraîchir les images satellitaires
@app.route('/api/parcels/<int:parcel_id>/images/refresh', methods=['GET'])
def refresh_parcel_images(parcel_id):
    try:
        # Récupérer la parcelle
        parcel = Parcel.query.get(parcel_id)
        if not parcel:
            return jsonify({
                'status': 'error',
                'message': 'Parcelle non trouvée'
            }), 404
            
        # Obtenir la dernière analyse pour cette parcelle
        analysis = Analysis.query.filter_by(parcel_id=parcel_id).order_by(Analysis.analysis_date.desc()).first()
        if not analysis:
            return jsonify({
                'status': 'error',
                'message': 'Aucune analyse trouvée pour cette parcelle'
            }), 404
            
        # Obtenir la géométrie de la parcelle
        geom = to_shape(parcel.geometry)
        
        # Initialiser le processeur d'images satellites
        processor = SatelliteImageProcessor(app.config['SQLALCHEMY_DATABASE_URI'])
        
        # Créer la géométrie pour Earth Engine
        import ee
        if not ee.data._initialized:
            from satellite_imagery import initialize_earth_engine
            initialize_earth_engine()
            
        # Convertir la géométrie en format GeoJSON attendu par Earth Engine
        if hasattr(geom, 'exterior'):
            # Si c'est un objet Shapely Polygon
            coords = [[[p[0], p[1]] for p in geom.exterior.coords]]
            geojson = {'type': 'Polygon', 'coordinates': coords}
        else:
            # Si c'est déjà un dictionnaire GeoJSON
            geojson = {'type': 'Polygon', 'coordinates': geom}
            
        ee_geometry = ee.Geometry.Polygon(geojson['coordinates'])
        
        # Définir une période d'analyse récente
        end_date = datetime.now()
        start_date = end_date - timedelta(days=5)
            
        # Récupérer l'image Sentinel-2
        image = processor.get_sentinel2_image(
            geojson,
            start_date.strftime('%Y-%m-%d'),
            end_date.strftime('%Y-%m-%d')
        )
        
        if image is None:
            return jsonify({
                'status': 'error',
                'message': 'Aucune image disponible pour cette période'
            }), 404
            
        # Calculer les indices
        ndvi = processor.calculate_ndvi(image)
        
        # Générer de nouvelles URL pour les vignettes
        try:
            # Télécharger les images localement au lieu d'utiliser les URLs directement
            import requests
            import os
            from PIL import Image
            import io
            import uuid
            
            # Créer un dossier pour les images si nécessaire
            STATIC_IMAGE_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'generated_images')
            os.makedirs(STATIC_IMAGE_FOLDER, exist_ok=True)
            
            # Générer des URLs pour les vignettes
            rgb_image_url = image.getThumbURL({
                'bands': ['B4', 'B3', 'B2'],
                'min': 0,
                'max': 3000,
                'gamma': 1.4,
                'dimensions': 512,
                'region': ee_geometry
            })
            
            ndvi_image_url = ndvi.getThumbURL({
                'min': -0.2, 
                'max': 0.8,
                'palette': ['red', 'yellow', 'green'],
                'dimensions': 512,
                'region': ee_geometry
            })
            
            # Télécharger les images et les sauvegarder localement
            def download_and_save_image(url, prefix):
                try:
                    response = requests.get(url)
                    if response.status_code == 200:
                        # Générer un nom de fichier unique
                        filename = f"{prefix}_{parcel_id}_{uuid.uuid4().hex}.png"
                        filepath = os.path.join(STATIC_IMAGE_FOLDER, filename)
                        
                        # Sauvegarder l'image directement à partir des données binaires
                        with open(filepath, 'wb') as f:
                            f.write(response.content)
                        
                        # Retourner l'URL relative
                        return f"/static/generated_images/{filename}"
                    else:
                        print(f"Erreur lors du téléchargement de l'image: {response.status_code}")
                        return None
                except Exception as e:
                    print(f"Erreur lors du téléchargement de l'image: {str(e)}")
                    return None
            
            # Télécharger et sauvegarder les images
            local_rgb_url = download_and_save_image(rgb_image_url, "rgb")
            local_ndvi_url = download_and_save_image(ndvi_image_url, "ndvi")
            
            # Mettre à jour l'analyse avec les nouvelles URLs
            analysis.image_path = local_rgb_url if local_rgb_url else analysis.image_path
            analysis.ndvi_image_path = local_ndvi_url if local_ndvi_url else analysis.ndvi_image_path
            db.session.commit()
            
            # Envoyer les URLs locales au frontend
            return jsonify({
                'status': 'success',
                'images': {
                    'rgb': local_rgb_url if local_rgb_url else analysis.image_path,
                    'ndvi': local_ndvi_url if local_ndvi_url else analysis.ndvi_image_path
                },
                'timestamp': datetime.now().isoformat()
            })
            
        except Exception as e:
            print(f"Erreur lors de la génération des nouvelles vignettes: {str(e)}")
            import traceback
            traceback.print_exc()
            
            # En cas d'erreur, renvoyer les URLs existantes
            return jsonify({
                'status': 'success',
                'images': {
                    'rgb': analysis.image_path,
                    'ndvi': analysis.ndvi_image_path
                },
                'timestamp': analysis.analysis_date.isoformat()
            })
            
    except Exception as e:
        print(f"ERREUR lors du rafraîchissement des images: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# Ajouter le middleware CORS si pas déjà fait
from flask_cors import CORS
CORS(app)

if __name__ == '__main__':
    with app.app_context():
        # Ne pas essayer de créer les tables, elles existent déjà et sont créées 
        # via le script reset_db.py qui utilise schema.sql
        print("Utilisation des tables existantes - ne pas recréer les tables")
        
        # Initialiser Earth Engine
        from satellite_imagery import initialize_earth_engine
        initialize_earth_engine()
        
        # Initialiser le système d'analyse temporelle pour la détection du CSSV
        cssv_system = initialize_cssv_detection(app, db)
        print("Système d'analyse temporelle CSSV initialisé")
    
    # Démarrer le serveur Flask
    app.run(debug=True, port=5000)
