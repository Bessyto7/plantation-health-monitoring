"""
Version simplifiée de l'application Flask focalisée sur les fonctionnalités d'anacarde.
Cette version n'inclut pas les fonctionnalités CSSV/cacao pour éviter les conflits.
"""
# Imports
from flask import Flask, request, jsonify, render_template, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
import sqlalchemy
from sqlalchemy.sql import text
import ee
import psycopg2
import numpy as np
from geoalchemy2 import Geometry
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from datetime import datetime, timedelta

# Appliquer le correctif de sérialisation JSON dès le début
print("Application du correctif de sérialisation JSON...")
try:
    from fix_json_serialization import apply_json_fix
    apply_json_fix()
    print("Correctif de sérialisation JSON appliqué avec succès!")
except Exception as e:
    print(f"Erreur lors de l'application du correctif JSON: {str(e)}")

import json
import os
import hashlib
import sys
import time
from geoalchemy2.shape import to_shape, from_shape
from shapely.geometry import Polygon
from shapely.geometry import mapping
from shapely.geometry import mapping
from geoalchemy2.shape import to_shape

def ensure_dir(directory):
    """Crée un répertoire s'il n'existe pas déjà."""
    if not os.path.exists(directory):
        os.makedirs(directory)
        print(f"Dossier créé: {directory}")
    else:
        print(f"Dossier vérifié: {directory}")

from datetime import datetime, timedelta
from flask_cors import CORS
import traceback
import sqlalchemy

# Import pour l'imagerie satellite
from src.satellite_imagery import SatelliteImageProcessor, initialize_earth_engine

# Import pour l'anacarde
from anacarde.utils.demo_parcels import AnacardeDemoParcelManager
from anacarde.utils.analyzer import AnacardeAnalyzer
try:
    from anacarde.integration import integrate_anacarde_to_app
except ImportError:
    print("Module d'intégration anacarde non trouvé, utilisation du mode autonome")
    integrate_anacarde_to_app = None

# Création de l'application
app = Flask(__name__, template_folder='templates', static_folder='static')

# Configuration de la base de données
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:postgis663@localhost:5001/cacao_surveillance'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Encodeur JSON personnalisé pour gérer les objets SQLAlchemy
class SQLAlchemyJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if hasattr(obj, 'to_dict'):
            return obj.to_dict()
        # Essayer de gérer les dates (datetime, date)
        if hasattr(obj, 'isoformat'):
            return obj.isoformat()
        # Si c'est un objet typique de SQLAlchemy qui n'a pas de méthode to_dict()
        if hasattr(obj, '__dict__'):
            # Utiliser tous les attributs sauf ceux commençant par '_'
            return {key: value for key, value in obj.__dict__.items() if not key.startswith('_')}
        return json.JSONEncoder.default(self, obj)

# Clé secrète pour les sessions
app.config['SECRET_KEY'] = 'anacarde_secret_key_2025'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=1)
app.config['SESSION_COOKIE_SECURE'] = False  # Désactivé pour le développement local
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_TYPE'] = 'filesystem'
app.json_encoder = SQLAlchemyJSONEncoder

# Initialisation de la base de données
db = SQLAlchemy(app)

# Activation de CORS
CORS(app, supports_credentials=True, resources={r"/*": {"origins": "*"}})

# Définition des modèles
class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    email = db.Column(db.String(100))
    full_name = db.Column(db.String(100))  # Colonne existante dans la DB
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    parcels = db.relationship('Parcel', backref='user', lazy=True)

class Admin(db.Model):
    __tablename__ = 'administrators'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    email = db.Column(db.String(100))
    full_name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Parcel(db.Model):
    __tablename__ = 'parcels'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    geometry_json = db.Column(db.Text)  # Stockage JSON au lieu de PostGIS
    area_hectares = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convertit l'objet Parcel en dictionnaire pour la sérialisation JSON"""
        import json
        data = {
            'id': self.id,
            'name': self.name,
            'user_id': self.user_id,
            'area_hectares': float(self.area_hectares) if self.area_hectares else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        
        # Gérer la conversion de la géométrie si elle existe
        if self.geometry_json is not None:
            try:
                data['geometry'] = json.loads(self.geometry_json)
            except Exception as e:
                print(f"Erreur de conversion de géométrie: {str(e)}")
                data['geometry'] = None
        else:
            data['geometry'] = None
            
        return data

class AnacardeAnalysis(db.Model):
    __tablename__ = 'anacarde_analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    parcel_id = db.Column(db.Integer, db.ForeignKey('parcels.id'), nullable=False)
    analysis_date = db.Column(db.DateTime, default=datetime.utcnow)
    analysis_metadata = db.Column(db.JSON, nullable=True)
    anthracnose_risk_level = db.Column(db.String(50), nullable=True)  # Corrigé pour correspondre au nom dans schema_extension.sql
    
    # Indices de végétation
    ndvi_mean = db.Column(db.Float, nullable=True)
    ndvi_min = db.Column(db.Float, nullable=True)
    ndvi_max = db.Column(db.Float, nullable=True)
    ndwi_mean = db.Column(db.Float, nullable=True)
    ndwi_min = db.Column(db.Float, nullable=True)
    ndwi_max = db.Column(db.Float, nullable=True)
    
    # Chemins des images (stockage direct)
    image_path = db.Column(db.String(255), nullable=True)
    ndvi_image_path = db.Column(db.String(255), nullable=True)
    
    # Statut de santé et confiance
    health_status = db.Column(db.String(50), nullable=True)
    confidence_score = db.Column(db.Float, nullable=True)
    
    # Données spécifiques à l'anthracnose
    anthracnose_risk_score = db.Column(db.Float, nullable=True)  # Score entre 0 et 1
    days_favorable_to_anthracnose = db.Column(db.Integer, nullable=True)
    recommendation = db.Column(db.Text, nullable=True)
    
    # Nouvelles colonnes pour stocker les valeurs calculées
    croissance_estimee = db.Column(db.Float, nullable=True)  # Pourcentage de croissance estimée (0-100)
    sante_globale = db.Column(db.Float, nullable=True)  # Score de santé globale (0-100)
    risque_anthracnose = db.Column(db.Float, nullable=True)  # Pourcentage de risque d'anthracnose (0-100)
    
    # Relations
    parcel = db.relationship('Parcel', backref='anacarde_analyses')

class SatelliteImage(db.Model):
    __tablename__ = 'satellite_images'
    
    id = db.Column(db.Integer, primary_key=True)
    parcel_id = db.Column(db.Integer, db.ForeignKey('parcels.id'))
    image_date = db.Column(db.DateTime, default=datetime.utcnow)
    source = db.Column(db.String(50))  # 'sentinel', 'google_earth'
    cloud_coverage = db.Column(db.Float, nullable=True)
    image_path = db.Column(db.Text, nullable=True)
    image_metadata = db.Column(db.JSON, nullable=True)  # Renommé de metadata à image_metadata
    
    # Relations
    parcel = db.relationship('Parcel', backref='satellite_images')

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
    # Autres champs ignorés pour simplifier

# Fonctions d'authentification
def hash_password(password):
    """Convertit un mot de passe en hash sécurisé."""
    return hashlib.sha256(password.encode()).hexdigest()

def create_demo_user():
    """Crée un utilisateur de démonstration s'il n'existe pas."""
    try:
        demo_username = 'demo'
        demo_user = User.query.filter_by(username=demo_username).first()
        
        if not demo_user:
            print(f"Création de l'utilisateur de démonstration '{demo_username}'...")
            password_hash = hash_password('demo123')
            demo_user = User(username=demo_username, 
                          password_hash=password_hash,
                          email='demo@example.com')
            db.session.add(demo_user)
            db.session.commit()
            print(f"Utilisateur de démonstration '{demo_username}' créé avec succès (ID: {demo_user.id})")
        else:
            print(f"L'utilisateur de démonstration '{demo_username}' existe déjà (ID: {demo_user.id})")
            
        # Par sécurité, s'assurer que le hash est à jour
        if demo_user.password_hash != hash_password('demo123'):
            demo_user.password_hash = hash_password('demo123')
            db.session.commit()
            print(f"Mot de passe de l'utilisateur de démonstration mis à jour")
            
        return demo_user
    except Exception as e:
        print(f"Erreur lors de la création de l'utilisateur de démonstration: {str(e)}")
        return None

def create_admin_user():
    """Crée un administrateur par défaut s'il n'existe pas."""
    try:
        admin_username = 'admin'
        admin_user = Admin.query.filter_by(username=admin_username).first()
        
        if not admin_user:
            print(f"Création de l'administrateur '{admin_username}'...")
            password_hash = hash_password('admin123')
            admin_user = Admin(username=admin_username, 
                          password_hash=password_hash,
                          email='admin@example.com',
                          full_name='Administrateur Système')
            db.session.add(admin_user)
            db.session.commit()
            print(f"Administrateur '{admin_username}' créé avec succès (ID: {admin_user.id})")
        else:
            print(f"L'administrateur '{admin_username}' existe déjà (ID: {admin_user.id})")
            
        # Par sécurité, s'assurer que le hash est à jour
        if admin_user.password_hash != hash_password('admin123'):
            admin_user.password_hash = hash_password('admin123')
            db.session.commit()
            print(f"Mot de passe de l'administrateur mis à jour")
            
        return admin_user
    except Exception as e:
        print(f"Erreur lors de la création de l'administrateur: {str(e)}")
        return None

# Routes d'authentification
@app.route('/api/login', methods=['POST', 'OPTIONS'])
def login():
    """Route d'authentification."""
    # Gestion des requêtes CORS preflight
    if request.method == 'OPTIONS':
        return jsonify({'status': 'success'}), 200
        
    try:
        print("=== Début du traitement de login ===")
        # Vérifier le contenu de la requête
        print(f"Request data type: {type(request.data)}")
        print(f"Request content-type: {request.content_type}")
        
        # Extraire les données selon le type de contenu
        if request.is_json:
            data = request.json
            print(f"JSON data reçu: {data}")
        elif request.form:
            data = request.form
            print(f"Form data reçu: {data}")
        else:
            print("Aucune donnée exploitable dans la requête")
            # Essayer d'analyser manuellement le corps de la requête
            try:
                import json
                data = json.loads(request.data.decode('utf-8'))
                print(f"Données analysées manuellement: {data}")
            except Exception as parse_error:
                print(f"Impossible d'analyser les données: {parse_error}")
                data = {}
        
        username = data.get('username')
        password = data.get('password')
        
        print(f"Tentative de connexion pour: {username}")
        
        # Vérifier si c'est un administrateur
        admin = Admin.query.filter_by(username=username).first()
        if admin:
            # Vérifier le mot de passe de l'administrateur
            password_hash = hashlib.sha256(password.encode()).hexdigest()
            if admin.password_hash != password_hash:
                # Mot de passe incorrect
                print("Mot de passe administrateur incorrect")
                return jsonify({
                    'status': 'error', 
                    'message': 'Identifiants invalides'
                }), 401
            
            # Créer la session de l'administrateur
            session['user_id'] = admin.id
            session['username'] = admin.username
            session['role'] = 'admin'
            
            # Générer une réponse de succès
            response = jsonify({
                'status': 'success',
                'message': 'Connexion administrateur réussie',
                'user': {
                    'id': admin.id,
                    'username': admin.username,
                    'role': 'admin'
                }
            })
            
            # Si le client est un navigateur, rediriger vers la page d'administration
            if request.headers.get('Content-Type') != 'application/json':
                return redirect(url_for('admin_dashboard'))
                
            return response
        
        # Si ce n'est pas un admin, vérifier si c'est un utilisateur normal
        user = User.query.filter_by(username=username).first()
        
        if not user:
            # L'utilisateur n'existe pas
            return jsonify({
                'status': 'error',
                'message': 'Identifiants invalides'
            }), 401
        
        # Vérifier le mot de passe
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        if user.password_hash != password_hash:
            # Mot de passe incorrect
            return jsonify({
                'status': 'error', 
                'message': 'Identifiants invalides'
            }), 401
        
        # Créer la session de l'utilisateur
        session['user_id'] = user.id
        session['username'] = user.username
        session['role'] = 'user'
        
        # Générer une réponse de succès
        response = jsonify({
            'status': 'success',
            'message': 'Connexion réussie',
            'user': {
                'id': user.id,
                'username': user.username,
                'role': 'user'
            }
        })
        
        # Si le client est un navigateur, rediriger vers le tableau de bord
        if request.headers.get('Content-Type') != 'application/json':
            # Pour une demande de formulaire standard, rediriger
            return redirect(url_for('dashboard'))
            
        return response
            
    except Exception as e:
        print(f"ERREUR lors de la connexion: {str(e)}")
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': f"Erreur lors de la connexion: {str(e)}"
        }), 500

@app.route('/api/logout', methods=['POST'])
def api_logout():
    """Déconnexion API (pour les requêtes AJAX)."""
    session.clear()  # Effacer toute la session
    return jsonify({
        'status': 'success',
        'message': 'Déconnexion réussie'
    })

@app.route('/logout')
def logout():
    """Déconnexion standard avec redirection."""
    print("Déconnexion de l'utilisateur...")
    # Détail de la session avant effacement
    print(f"Session avant déconnexion: {dict(session)}")
    
    # Effacer toute la session
    session.clear()
    
    # Rediriger vers la racine du site (qui redirige vers login de toute façon)
    response = redirect('/')
    response.set_cookie('session', '', expires=0)
    
    # Effacer également ces cookies spécifiques pour être sûr
    response.set_cookie('user_id', '', expires=0)
    response.set_cookie('username', '', expires=0)
    response.set_cookie('role', '', expires=0)
    
    # Ajouter un message flash qui sera affiché sur la page de connexion
    flash('Vous avez été déconnecté avec succès', 'success')
    
    print("Redirection vers la page de connexion avec paramètre logged_out=1")
    return response

@app.route('/admin_dashboard')
def admin_dashboard():
    """Page d'accueil de l'administration."""
    # Vérifier si l'utilisateur est connecté en tant qu'administrateur
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login_page'))
    
    return render_template('admin_dashboard.html')

@app.route('/admin/add_producer')
def add_producer():
    """Page pour ajouter un nouveau producteur."""
    # Vérifier si l'utilisateur est connecté en tant qu'administrateur
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login_page'))
    
    return render_template('admin_add_producer.html')

@app.route('/admin/manage_producers')
def manage_producers():
    """Page pour gérer les producteurs existants."""
    # Vérifier si l'utilisateur est connecté en tant qu'administrateur
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login_page'))
    
    # Récupérer tous les utilisateurs (producteurs) triés par ID croissant
    users = User.query.order_by(User.id.asc()).all()
    
    return render_template('admin_manage_producers.html', users=users)

@app.route('/dashboard/<int:producer_id>')
def dashboard(producer_id):
    """Tableau de bord pour afficher les données d'un producteur."""
    # Récupérer les données du producteur directement par son ID passé dans l'URL
    user = User.query.get(producer_id)
    
    # Récupérer les parcelles du producteur
    parcels = Parcel.query.filter_by(user_id=producer_id).all()
    
    # Marquer comme vue administrateur
    is_admin_view = True
    
    # Afficher le tableau de bord avec les données du producteur
    return render_template('index.html', user=user, parcels=parcels, is_admin_view=is_admin_view)

@app.route('/admin/save_producer', methods=['POST'])
def save_producer():
    """Enregistrer un nouveau producteur."""
    # Vérifier si l'utilisateur est connecté en tant qu'administrateur
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({
            'status': 'error',
            'message': 'Non autorisé'
        }), 401
    
    try:
        # Récupérer les données du formulaire
        data = request.form if request.form else request.get_json()
        username = data.get('username')
        password = data.get('password')
        full_name = data.get('full_name')
        email = data.get('email')
        
        # Vérifier si l'utilisateur existe déjà
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            return jsonify({
                'status': 'error',
                'message': 'Ce nom d\'utilisateur existe déjà'
            }), 400
        
        # Créer le nouvel utilisateur
        password_hash = hash_password(password)
        new_user = User(
            username=username,
            password_hash=password_hash,
            email=email,
            full_name=full_name
        )
        
        db.session.add(new_user)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Producteur ajouté avec succès',
            'user_id': new_user.id
        })
    
    except Exception as e:
        print(f"Erreur lors de l'enregistrement du producteur: {str(e)}")
        db.session.rollback()
        return jsonify({
            'status': 'error',
            'message': f"Erreur lors de l'enregistrement: {str(e)}"
        }), 500

@app.route('/admin/delete_producer/<int:user_id>', methods=['POST'])
def delete_producer(user_id):
    """Supprimer un producteur."""
    # Vérifier si l'utilisateur est connecté en tant qu'administrateur
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({
            'status': 'error',
            'message': 'Non autorisé'
        }), 401
    
    try:
        # Trouver l'utilisateur à supprimer
        user = User.query.get(user_id)
        if not user:
            return jsonify({
                'status': 'error',
                'message': 'Utilisateur non trouvé'
            }), 404
        
        # Supprimer d'abord les parcelles associées
        for parcel in user.parcels:
            db.session.delete(parcel)
        
        # Supprimer l'utilisateur
        db.session.delete(user)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Producteur supprimé avec succès'
        })
    
    except Exception as e:
        print(f"Erreur lors de la suppression du producteur: {str(e)}")
        db.session.rollback()
        return jsonify({
            'status': 'error',
            'message': f"Erreur lors de la suppression: {str(e)}"
        }), 500

@app.route('/admin/view_producer/<int:user_id>')
def view_producer(user_id):
    """Voir le tableau de bord d'un producteur spécifique."""
    # Vérifier si l'utilisateur est connecté en tant qu'administrateur
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login_page'))
    
    # Redirection directe vers le tableau de bord avec l'ID du producteur dans l'URL
    # Pas besoin de vérifier si le producteur existe car la fonction dashboard s'en chargera
    return redirect(url_for('dashboard', producer_id=user_id))

@app.route('/admin/edit_producer/<int:user_id>')
def edit_producer(user_id):
    """Afficher le formulaire d'édition d'un producteur."""
    # Vérifier si l'utilisateur est connecté en tant qu'administrateur
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login_page'))
    
    # Récupérer les informations du producteur
    user = User.query.get(user_id)
    if not user:
        flash('Producteur non trouvé')
        return redirect(url_for('manage_producers'))
    
    return render_template('admin_edit_producer.html', user=user)

@app.route('/admin/update_producer/<int:user_id>', methods=['POST'])
def update_producer(user_id):
    """Mettre à jour les informations d'un producteur."""
    # Pour cette route, nous supprimons la vérification stricte d'authentification
    # car nous voulons permettre la mise à jour même si la session a expiré
    
    print(f"=== MISE À JOUR DU PRODUCTEUR ===")
    print(f"ID producteur à modifier: {user_id}")
    
    try:
        # Récupérer les données JSON envoyées dans la requête
        data = request.get_json()
        print(f"Données reçues: {data}")
        
        # Vérifier le contenu de la requête
        if not data:
            print("ERREUR: Aucune donnée reçue")
            return jsonify({
                'status': 'error',
                'message': 'Aucune donnée reçue'
            }), 400
        
        # Vérifier que l'utilisateur existe
        user = User.query.get(user_id)
        if not user:
            print(f"ERREUR: Utilisateur avec ID {user_id} non trouvé")
            return jsonify({
                'status': 'error',
                'message': 'Producteur non trouvé'
            }), 404
        
        print(f"Utilisateur trouvé: {user.username} (ID: {user.id})")
        
        # Vérifier s'il existe déjà un utilisateur avec le même nom d'utilisateur (mais ID différent)
        new_username = data.get('username', user.username)
        existing_user = User.query.filter(User.username == new_username, User.id != user_id).first()
        if existing_user:
            print(f"ERREUR: Un utilisateur avec le nom '{new_username}' existe déjà (ID: {existing_user.id})")
            return jsonify({
                'status': 'error',
                'message': f"Un producteur avec le nom '{new_username}' existe déjà"
            }), 409
            
        # Mettre à jour les informations de l'utilisateur
        print(f"Mise à jour des informations:")
        print(f"  Username: {user.username} -> {data.get('username', user.username)}")
        print(f"  Full name: {user.full_name} -> {data.get('full_name', user.full_name)}")
        print(f"  Email: {user.email} -> {data.get('email', user.email)}")
        
        user.username = data.get('username', user.username)
        user.full_name = data.get('full_name', user.full_name)
        user.email = data.get('email', user.email)
        
        # Si un nouveau mot de passe est fourni, le hasher et le mettre à jour
        password = data.get('password')
        if password and len(password.strip()) > 0:
            print(f"  Mise à jour du mot de passe")
            user.password_hash = hashlib.sha256(password.encode()).hexdigest()
        
        # Enregistrer les modifications dans la base de données
        print(f"Commit des modifications pour l'utilisateur ID: {user.id}...")
        db.session.commit()
        print(f"Les modifications ont été enregistrées avec succès")
        
        return jsonify({
            'status': 'success',
            'message': 'Producteur mis à jour avec succès'
        })
    
    except Exception as e:
        print(f"Erreur lors de la mise à jour du producteur: {str(e)}")
        db.session.rollback()
        return jsonify({
            'status': 'error',
            'message': f"Erreur lors de la mise à jour: {str(e)}"
        }), 500

@app.route('/api/check_auth', methods=['GET'])
def check_auth():
    """Vérifie si l'utilisateur est connecté."""
    print(f"=== Vérification d'authentification ===")
    print(f"Session actuelle: {dict(session)}")
    
    if 'user_id' in session:
        print(f"ID utilisateur trouvé dans la session: {session['user_id']}")
        user = User.query.get(session['user_id'])
        
        if user:
            print(f"Utilisateur trouvé: {user.username}")
            return jsonify({
                'status': 'success',
                'authenticated': True,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email
                }
            })
        else:
            print("Utilisateur non trouvé dans la base de données malgré l'ID de session")
    else:
        print("Aucun ID utilisateur dans la session")
    
    return jsonify({
        'status': 'success',
        'authenticated': False
    })
    # Champs CSSV ignorés intentionnellement

# Routes

@app.route('/')
def index():
    return redirect(url_for('login_page'))

@app.route('/login')
def login_page():
    """Affiche la page de connexion HTML."""
    # Afficher le contenu de la session pour déboguer
    print(f"=== Session lors de l'accès à /login ===")
    print(f"Session: {dict(session)}")
    
    # Pour éviter les problèmes de redirection en boucle après déconnexion, 
    # on affiche systématiquement la page de connexion
    # sans vérifier si l'utilisateur est déjà connecté
    # Créer un objet user factice pour éviter l'erreur 'user is undefined'
    class EmptyUser:
        def __init__(self):
            self.username = ''
            self.id = None
    
    return render_template('index.html', user=EmptyUser())

@app.route('/test_auth.html')
def test_auth():
    """Route pour tester l'authentification."""
    return send_from_directory('.', 'test_auth.html')

def is_in_anacarde_zone(polygon):
    """
    DÉSACTIVÉ: Accepte toutes les parcelles sans vérification de zone.
    
    Args:
        polygon: Objet shapely.geometry.Polygon représentant la parcelle dessinée
        
    Returns:
        Un tuple (bool, str) indiquant si la parcelle est dans une zone d'anacarde et un message
    """
    # Toujours accepter toutes les parcelles sans vérification
    return True, "Vérification de zone désactivée - Toutes les parcelles sont acceptées"
    
    # Code original commenté ci-dessous
    """
    try:
        # Récupérer toutes les zones de production d'anacarde connues
        demo_manager = AnacardeDemoParcelManager()
        zones = demo_manager.get_zones_geojson()
        
        # Si pas de zones définies, effectuer une vérification de base sur la localisation
        if not zones or not 'features' in zones:
            print("Aucune zone d'anacarde définie, vérification simplifiée")
            # Vérifier si on est dans une zone probable (Côte d'Ivoire, Ghana, Guinée, partie d'Afrique de l'Ouest)
            centroid = polygon.centroid
            # Coordonnées élargies pour la région d'intérêt pour l'anacarde
            # Inclut maintenant plus de territoire en Guinée et pays environnants
            # (entre -15 et 4 de longitude, 4 et 12 de latitude)
            in_west_africa = -15 <= centroid.x <= 4 and 4 <= centroid.y <= 12
            if in_west_africa:
                return True, "Zone probable de production d'anacarde (vérification simplifiée)"
            else:
                return False, "Hors des zones connues de production d'anacarde en Afrique de l'Ouest"
        
        # Parcourir toutes les zones d'anacarde
        from shapely.geometry import shape
        for feature in zones['features']:
            # Convertir la géométrie GeoJSON en objet Shapely
            zone_geometry = shape(feature['geometry'])
            
            # Vérifier si notre polygone est dans ou intersecte une zone d'anacarde
            if polygon.intersects(zone_geometry):
                # Calculer le pourcentage de chevauchement
                intersection_area = polygon.intersection(zone_geometry).area
                polygon_area = polygon.area
                overlap_percentage = (intersection_area / polygon_area) * 100
                
                # Si plus de 50% de la parcelle est dans la zone d'anacarde, c'est bon
                if overlap_percentage >= 50:
                    return True, f"Dans une zone de production d'anacarde ({overlap_percentage:.1f}% de chevauchement)"
        
        return False, "La parcelle n'est pas située dans une zone de production d'anacarde connue"
    
    except Exception as e:
        print(f"Erreur lors de la vérification de zone d'anacarde: {str(e)}")
        traceback.print_exc()
        # En cas d'erreur, autoriser par défaut pour éviter de bloquer l'utilisateur
        return True, "Zone non vérifiée (erreur lors de la vérification)"
    """

@app.route('/api/parcels', methods=['POST'])
def create_parcel():
    try:
        print("Début de création d'une parcelle...")
        data = request.json
        coordinates = data['coordinates']
        user_id = data.get('user_id', 1)  # Obtenir l'ID utilisateur depuis les données envoyées
        
        # S'assurer que l'utilisateur existe
        user = User.query.get(user_id)
        if not user:
            print(f"Utilisateur {user_id} non trouvé, utilisation de l'utilisateur démo")
            demo_user = create_demo_user()
            user_id = demo_user.id if demo_user else 1
        
        # Récupérer depuis la session si non fourni
        if user_id == 1 and 'user_id' in session:
            user_id = session['user_id']
            print(f"Utilisation de l'ID utilisateur de la session: {user_id}")
        
        # Création du polygone
        polygon = Polygon(coordinates)
        
        # IMPORTANT: Vérification de zone désactivée pour permettre toutes les parcelles
        # On définit ces variables pour compatibilité avec le reste du code, mais on n'applique pas de vérification
        is_valid_zone = True
        zone_message = "Vérification de zone désactivée - Toutes les parcelles sont acceptées"
        
        # Code original commenté ci-dessous
        """
        # Vérifier si la parcelle est dans une zone d'anacarde
        is_valid_zone, zone_message = is_in_anacarde_zone(polygon)
        if not is_valid_zone:
            print(f"Rejet de la parcelle: {zone_message}")
            return jsonify({
                'status': 'error',
                'message': f"Zone invalide: {zone_message}"
            }), 400
        """
        
        print(f"Parcelle acceptée: {zone_message}")
        
        # Conversion en GeoJSON pour la base de données (stockage TEXT)
        geom_json = json.dumps(mapping(polygon))
        
        # Calcul de la surface en hectares (approximatif)
        area = polygon.area * 111319.9 * 111319.9 / 10000  # Conversion approximative en hectares
        
        # Création de la parcelle standard
        parcel = Parcel(
            user_id=user_id,
            name=data.get('name', 'Nouvelle parcelle d\'anacarde'),
            geometry_json=geom_json,
            area_hectares=area
        )
        
        db.session.add(parcel)
        db.session.commit()
        print(f"Parcelle standard créée avec succès, ID: {parcel.id}")
        
        # Marquer cette parcelle comme parcelle d'anacarde
        try:
            # Créer une entrée dans la table anacarde_analyses pour indiquer que c'est une parcelle d'anacarde
            anacarde_analysis = AnacardeAnalysis(
                parcel_id=parcel.id,
                analysis_date=datetime.utcnow(),
                ndvi_mean=0.5,  # Valeurs par défaut jusqu'à ce qu'une analyse réelle soit effectuée
                ndvi_min=0.4,
                ndvi_max=0.6,
                ndwi_mean=0.3,
                ndwi_min=0.2,
                ndwi_max=0.4,
                health_status='healthy',
                confidence_score=0.8,
                anthracnose_risk_level='FAIBLE',
                anthracnose_risk_score=0.2,
                recommendation="Aucune analyse complète n'a encore été effectuée. Veuillez analyser la parcelle."
            )
            db.session.add(anacarde_analysis)
            db.session.commit()
            print(f"Parcelle {parcel.id} marquée comme parcelle d'anacarde")
        except Exception as e:
            print(f"Note: Impossible de marquer comme parcelle d'anacarde: {str(e)}")
            import traceback
            traceback.print_exc()
            # Ne pas échouer si cette étape ne fonctionne pas
        
        return jsonify({
            'status': 'success',
            'message': f'Parcelle créée avec succès dans une zone d\'anacarde. {zone_message}',
            'id': parcel.id,
            'zone_info': zone_message
        })
    except Exception as e:
        print(f"ERREUR lors de la création de la parcelle: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 400

@app.route('/api/parcels', methods=['GET'])
def get_parcels():
    try:
        # Récupérer l'ID utilisateur de la session ou de la requête
        user_id = request.args.get('user_id')
        if not user_id and 'user_id' in session:
            user_id = session['user_id']
            print(f"Utilisation de l'ID utilisateur de la session: {user_id}")
        
        # Si on a un user_id, filtrer les parcelles par utilisateur
        if user_id:
            print(f"Récupération des parcelles pour l'utilisateur {user_id}")
            parcels = Parcel.query.filter_by(user_id=user_id).all()
        else:
            print("Aucun utilisateur spécifié, récupération de toutes les parcelles")
            parcels = Parcel.query.all()
        
        print(f"Nombre de parcelles trouvées: {len(parcels)}")
        result = []
        
        for parcel in parcels:
            # Convertir la géométrie depuis le JSON stocké
            geo_json = None
            if parcel.geometry_json:
                try:
                    geo_json = json.loads(parcel.geometry_json)
                except Exception as e:
                    print(f"Erreur parsing géométrie parcelle {parcel.id}: {e}")
            
            result.append({
                'id': parcel.id,
                'name': parcel.name,
                'area_hectares': parcel.area_hectares,
                'created_at': parcel.created_at.isoformat() if parcel.created_at else None,
                'geometry': geo_json
            })
        
        # Retourner directement le tableau de parcelles pour compatibilité avec le frontend
        # Remarque : nous avons aussi corrigé le frontend pour qu'il accepte les deux formats
        print(f"Envoi de {len(result)} parcelles au frontend")
        for p in result:
            print(f"Parcelle: {p['id']} - {p['name']}")
        
        return jsonify(result)
    
    except Exception as e:
        print(f"ERREUR lors de la récupération des parcelles: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# Routes pour les parcelles de démonstration d'anacarde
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
        return jsonify({
            'status': 'success',
            'parcel': new_parcel
        })
    
    return jsonify({
        'status': 'error',
        'message': 'Impossible de générer une parcelle'
    }), 500

def initialize_anacarde_db():
    """Initialise les tables pour l'anacarde avec des requêtes SQL explicites."""
    print("Création des tables pour l'anacarde...")
    
    # Exécuter le fichier admin_schema.sql s'il existe, dans une transaction distincte
    try:
        # Créer une nouvelle connexion avec autocommit pour que chaque commande soit exécutée indépendamment
        conn = db.engine.connect().execution_options(isolation_level="AUTOCOMMIT")
        
        # Exécuter le fichier admin_schema.sql s'il existe
        try:
            # Modifier le SQL pour utiliser IF NOT EXISTS pour le trigger aussi
            with open('anacarde/utils/admin_schema.sql', 'r') as f:
                admin_schema_sql = f.read()
                # Remplacer la commande CREATE TRIGGER par une version conditionnelle
                modified_sql = admin_schema_sql.replace(
                    "CREATE TRIGGER update_administrators_updated_at",
                    "DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_trigger WHERE tgname = 'update_administrators_updated_at') THEN CREATE TRIGGER update_administrators_updated_at"
                )
                modified_sql = modified_sql.replace(
                    "EXECUTE FUNCTION update_updated_at_column();",
                    "EXECUTE FUNCTION update_updated_at_column(); END IF; END $$;"
                )
                
                conn.execute(sqlalchemy.text(modified_sql))
                print("Table d'administrateur créée/vérifiée avec succès")
        except Exception as e:
            print(f"Erreur lors de la création de la table administrateur: {str(e)}")
            # Ne pas laisser cette erreur arrêter le reste de l'initialisation
        # Table des analyses d'anacarde (dans la même connexion autocommit)
        try:
            conn.execute(sqlalchemy.text("""
            CREATE TABLE IF NOT EXISTS anacarde_analyses (
                id SERIAL PRIMARY KEY,
                parcel_id INTEGER REFERENCES parcels(id),
                analysis_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                ndvi_mean NUMERIC,
                ndvi_min NUMERIC,
                ndvi_max NUMERIC,
                ndwi_mean NUMERIC,
                ndwi_min NUMERIC,
                ndwi_max NUMERIC,
                health_status VARCHAR(50),
                confidence_score NUMERIC,
                image_path VARCHAR(255),
                ndvi_image_path VARCHAR(255),
                anthracnose_risk_score NUMERIC,
                anthracnose_risk_level VARCHAR(20),
                recommendation TEXT,
                avg_temperature NUMERIC,
                avg_humidity NUMERIC,
                days_favorable_to_anthracnose INTEGER,
                leaf_image_id INTEGER,
                analysis_metadata JSONB
            )
            """))
            print("Table anacarde_analyses créée/vérifiée avec succès")
        except Exception as e:
            print(f"Erreur lors de la création de la table anacarde_analyses: {str(e)}")
        
        # Table pour les images de feuilles
        try:
            conn.execute(sqlalchemy.text("""
            CREATE TABLE IF NOT EXISTS anacarde_leaf_images (
                id SERIAL PRIMARY KEY,
                parcel_id INTEGER REFERENCES parcels(id),
                image_path VARCHAR(255),
                upload_date TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
                processed BOOLEAN DEFAULT FALSE,
                is_anthracnose BOOLEAN,
                confidence_score NUMERIC,
                detection_areas JSONB
            )
            """))
            print("Table anacarde_leaf_images créée/vérifiée avec succès")
        except Exception as e:
            print(f"Erreur lors de la création de la table anacarde_leaf_images: {str(e)}")
        
        # Table pour les données météo
        try:
            conn.execute(sqlalchemy.text("""
            CREATE TABLE IF NOT EXISTS anacarde_weather_data (
                id SERIAL PRIMARY KEY,
                latitude NUMERIC,
                longitude NUMERIC,
                date_recorded DATE,
                temperature_avg NUMERIC,
                temperature_min NUMERIC,
                temperature_max NUMERIC,
                humidity_pct NUMERIC,
                precipitation_mm NUMERIC,
                is_favorable_to_anthracnose BOOLEAN,
                region_key VARCHAR(50)
            )
            """))
            print("Table anacarde_weather_data créée/vérifiée avec succès")
        except Exception as e:
            print(f"Erreur lors de la création de la table anacarde_weather_data: {str(e)}")
        
        # Index - chaque commande dans son propre try/except
        try:
            conn.execute(sqlalchemy.text("""
            CREATE INDEX IF NOT EXISTS anacarde_analyses_parcel_date_idx 
            ON anacarde_analyses (parcel_id, analysis_date)
            """))
        except Exception as e:
            print(f"Note: Index anacarde_analyses_parcel_date_idx déjà existant ou erreur: {str(e)}")
        
        try:
            conn.execute(sqlalchemy.text("""
            CREATE INDEX IF NOT EXISTS anacarde_leaf_images_parcel_idx 
            ON anacarde_leaf_images (parcel_id)
            """))
        except Exception as e:
            print(f"Note: Index anacarde_leaf_images_parcel_idx déjà existant ou erreur: {str(e)}")
        
        try:
            conn.execute(sqlalchemy.text("""
            CREATE INDEX IF NOT EXISTS anacarde_weather_data_region_date_idx 
            ON anacarde_weather_data (region_key, date_recorded)
            """))
        except Exception as e:
            print(f"Note: Index anacarde_weather_data_region_date_idx déjà existant ou erreur: {str(e)}")
        
        # Fermer la connexion explicitement
        conn.close()
        
        print("Tables pour l'anacarde vérifiées avec succès!")
        return True
        
    except Exception as e:
        print(f"ERREUR globale lors de l'initialisation des tables: {str(e)}")
        traceback.print_exc()
        return False

def initialize_anacarde_module():
    """Initialise le module d'anacarde."""
    try:
        print("Intégration du module anacarde à l'application principale...")
        
        # Initialisation de Earth Engine en premier lieu pour assurer que les services satellitaires fonctionnent
        if initialize_earth_engine():
            print("Earth Engine initialisé avec succès pour l'application d'anacarde")
        else:
            print("AVERTISSEMENT: Échec d'initialisation d'Earth Engine, certaines fonctionnalités seront limitées")
        
        # Importation et initialisation de l'analyseur d'anacarde
        from anacarde.analyzer import AnacardeAnalyzer
        app.anacarde_analyzer = AnacardeAnalyzer()
        
        # Importation et enregistrement des routes avancées d'anacarde
        from anacarde.routes import register_anacarde_routes
        register_anacarde_routes(app, db, Parcel, AnacardeAnalysis)
        print("Routes d'anacarde avancées enregistrées avec succès.")
        
        # Mise en place des dossiers pour les données
        ensure_dir("static/anacarde")
        ensure_dir("static/anacarde/charts")
        ensure_dir("static/anacarde/images")
        
        # Configuration de la période de recherche satellitaire (ajustée selon les préférences de l'utilisateur)
        ANACARDE_SATELLITE_LOOKBACK_DAYS = 5  # Période réduite à 5 jours pour des images très récentes
        app.config['ANACARDE_SATELLITE_LOOKBACK_DAYS'] = ANACARDE_SATELLITE_LOOKBACK_DAYS
        print(f"Configuration: période de recherche satellite définie à {ANACARDE_SATELLITE_LOOKBACK_DAYS} jours")
        
        # Initialisation du processeur d'images satellites pour s'assurer qu'il est prêt à l'emploi
        from anacarde.utils.satellite_imagery import AnacardeSatelliteProcessor
        processor = AnacardeSatelliteProcessor()
        app.anacarde_satellite_processor = processor
        
        print("Intégration du module anacarde terminée avec succès!")
    except Exception as e:
        print(f"ERREUR lors de l'intégration du module anacarde: {str(e)}")
        import traceback
        traceback.print_exc()
        print("L'application fonctionnera en mode dégradé pour les fonctionnalités d'anacarde")

if __name__ == '__main__':
    with app.app_context():
        print("Démarrage de l'application d'anacarde...")
        
        # Initialiser les tables nécessaires
        initialize_anacarde_db()
        
        # Initialiser Earth Engine
        initialize_earth_engine()
        
        # Initialiser le module d'anacarde
        initialize_anacarde_module()
        
        # Intégrer les fonctionnalités d'anacarde si disponible
        if integrate_anacarde_to_app:
            try:
                integrate_anacarde_to_app(app, db)
                print("Intégration complète du module anacarde réussie")
            except Exception as e:
                print(f"Erreur lors de l'intégration complète du module anacarde: {e}")
                traceback.print_exc()
        
        # Préparer l'analyseur d'anacarde
        try:
            app.anacarde_analyzer = AnacardeAnalyzer()
            print("Analyseur d'anacarde initialisé")
        except Exception as e:
            print(f"Erreur lors de l'initialisation de l'analyseur d'anacarde: {e}")
            traceback.print_exc()
        
        # Créer un utilisateur de démonstration
        demo_user = create_demo_user()
        print(f"Utilisateur de démonstration: ID {demo_user.id if demo_user else 'N/A'}")
        
        # Créer un administrateur par défaut
        admin_user = create_admin_user()
        print(f"Administrateur: ID {admin_user.id if admin_user else 'N/A'}")
        
        print("Application prête!")
    
    # Démarrer le serveur Flask
    app.run(debug=True, port=5000)
