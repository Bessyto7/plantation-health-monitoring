# 🥜 Anacarde Anthracnose Detector

<p align="center">
  <img src="static/images/logo.png" alt="Logo" width="200"/>
</p>

<p align="center">
  <strong>🛰️ L'IA et les Technologies Spatiales au Service d'une Agriculture Intelligente</strong>
</p>

<p align="center">
  <em>Application web de surveillance des plantations d'anacarde (noix de cajou) en Côte d'Ivoire</em>
</p>

<p align="center">
  <a href="#problématique">Problématique</a> •
  <a href="#solution">Solution</a> •
  <a href="#technologies-spatiales">Technologies Spatiales</a> •
  <a href="#intelligence-artificielle">Intelligence Artificielle</a> •
  <a href="#installation">Installation</a> •
  <a href="#utilisation">Utilisation</a>
</p>

---

## 🎯 Contexte du Hackathon

Ce projet a été développé dans le cadre d'un **hackathon sur l'IA et les technologies spatiales au service d'une agriculture intelligente**. Notre objectif : créer une solution applicative interactive pour accompagner les producteurs d'anacarde dans le suivi de l'état de santé de leurs plantations.

---

## 📋 Problématique

### L'anthracnose : une menace pour l'anacarde ivoirien

La Côte d'Ivoire est le **1er producteur mondial de noix de cajou** 🇨🇮. Cependant, les plantations d'anacarde sont menacées par l'**anthracnose**, une maladie fongique causée par *Colletotrichum gloeosporioides* qui peut entraîner :

- 🔴 **Pertes de récolte jusqu'à 40%**
- 🍂 Nécrose des feuilles et des inflorescences
- 📉 Réduction de la qualité des noix
- 💰 Impact économique majeur sur les producteurs

### Les défis des producteurs

- **Détection tardive** : symptômes visibles seulement à un stade avancé
- **Manque d'outils** : pas de système de surveillance accessible
- **Coût des traitements** : interventions non ciblées et coûteuses
- **Superficie importante** : difficulté à surveiller de grandes plantations

---

## 💡 Solution

Notre solution combine **4 piliers technologiques** pour une surveillance intelligente :

```
┌─────────────────────────────────────────────────────────────────────┐
│                    🛰️ IMAGES SATELLITES                            │
│            (Sentinel-2 via Google Earth Engine)                    │
└─────────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────────┐
│                 📊 INDICES DE VÉGÉTATION                           │
│                    NDVI • NDWI • EVI                                │
└─────────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────────┐
│                   🗺️ ANALYSE SPATIALE (SIG)                        │
│              PostGIS • Géométries • Centroïdes                     │
└─────────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────────┐
│                  🤖 MODÈLE D'INTELLIGENCE ARTIFICIELLE              │
│        Prédiction du risque d'anthracnose (CNN + MaxEnt)           │
└─────────────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────────────┐
│                   📱 INTERFACE PRODUCTEUR                          │
│          Dashboard interactif + Alertes + Recommandations          │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 🛰️ Technologies Spatiales

### Télédétection Satellitaire

Notre application exploite les **images multispectrales** du satellite **Sentinel-2** (ESA) via l'API **Google Earth Engine** :

| Bande | Longueur d'onde | Utilisation |
|-------|-----------------|-------------|
| B4 (Rouge) | 665 nm | Calcul NDVI |
| B8 (NIR) | 842 nm | Calcul NDVI/NDWI |
| B3 (Vert) | 560 nm | Imagerie RGB |
| B11 (SWIR) | 1610 nm | Calcul NDWI |

### Indices de Végétation

#### 🌿 NDVI (Normalized Difference Vegetation Index)
```
NDVI = (NIR - Rouge) / (NIR + Rouge)
```
- **Principe** : Les plantes saines réfléchissent fortement le proche infrarouge
- **Interprétation** :
  - `0.7 - 1.0` : Végétation dense et saine ✅
  - `0.5 - 0.7` : Végétation modérée ⚠️
  - `< 0.5` : Végétation stressée ou malade 🔴

#### 💧 NDWI (Normalized Difference Water Index)
```
NDWI = (NIR - SWIR) / (NIR + SWIR)
```
- **Principe** : Mesure le contenu en eau des végétaux
- **Interprétation** :
  - `> 0.3` : Bon état hydrique ✅
  - `0.1 - 0.3` : Stress hydrique modéré ⚠️
  - `< 0.1` : Stress hydrique sévère 🔴

### Analyse Temporelle (30 jours)

L'application analyse l'**évolution des indices sur 30 jours** pour détecter :
- 📉 **Tendances à la baisse** : signe précoce de stress
- 📈 **Corrélations météo** : lien précipitations/risque fongique
- ⚡ **Anomalies soudaines** : alertes en temps réel

### Système d'Information Géographique (SIG)

- **PostGIS** : Extension PostgreSQL pour données géospatiales
- **Géométries** : Stockage des contours de parcelles (Polygones)
- **Calculs spatiaux** : Surface, centroïde, intersection
- **Visualisation** : Carte interactive Leaflet avec couches superposées

---

## 🤖 Intelligence Artificielle

### Architecture IA du Projet

Notre approche IA combine **deux types de modèles** complémentaires :

```
┌─────────────────────────────────────────────────────────────────────┐
│                      MODÈLE 1 : CNN (Deep Learning)                │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────────────────┐ │
│  │   Images    │ →  │ MobileNetV2 │ →  │  Classification binaire │ │
│  │  de feuilles│    │ EfficientNet│    │  Sain vs Anthracnose   │ │
│  └─────────────┘    └─────────────┘    └─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                    MODÈLE 2 : MaxEnt (ML Classique)                │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────────────────┐ │
│  │  Variables  │ →  │   MaxEnt    │ →  │   Score de risque       │ │
│  │environnement│    │  Classifier │    │   environnemental       │ │
│  └─────────────┘    └─────────────┘    └─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────┘
```

### Modèle CNN pour la Détection sur Images

**Objectif** : Classifier les images de feuilles d'anacarde (sain/infecté)

| Caractéristique | Détail |
|-----------------|--------|
| **Architecture** | MobileNetV2 / EfficientNet-B0 |
| **Approche** | Transfer Learning (poids ImageNet) |
| **Classes** | Sain, Anthracnose précoce, Anthracnose avancée |
| **Input** | Images 224×224 RGB |
| **Framework** | TensorFlow / Keras |

**Datasets identifiés** :
- Mendeley "Crop pest and disease" (cashew)
- Kaggle "Cashew Disease Identification (CADI-AI)"
- Cashew Leaf Dataset (~10 000 images)

**Code disponible** : `anacarde/ia_model/models/cnn_model.py`

### Modèle MaxEnt pour le Risque Environnemental

**Objectif** : Prédire le risque basé sur les conditions environnementales

| Variable | Source | Poids |
|----------|--------|-------|
| NDVI moyen | Sentinel-2 | 25% |
| NDWI moyen | Sentinel-2 | 15% |
| Température | NASA POWER | 20% |
| Humidité | NASA POWER | 20% |
| Précipitations | NASA POWER | 10% |
| Tendance NDVI | Analyse temporelle | 10% |

**Modèle entraîné** : `ml_model/models/maxent_model.pkl`

### État Actuel de l'IA

| Composant | Statut | Description |
|-----------|--------|-------------|
| Architecture CNN | ✅ Prêt | Code complet dans `ia_model/models/` |
| Scripts d'entraînement | ✅ Prêt | `train.py`, notebook Colab |
| Augmentation de données | ✅ Prêt | Rotations, flips, zoom, brightness |
| Modèle MaxEnt | ✅ Entraîné | Fichier `.pkl` disponible |
| Intégration dans l'app | 🔶 En cours | Score actuel basé sur règles |
| Entraînement CNN | ⏳ À venir | Nécessite GPU (Colab/Cloud) |

### Évolutions Prévues

1. **Court terme** : Entraîner le CNN sur Google Colab avec les datasets
2. **Moyen terme** : Intégrer l'inférence CNN dans l'application
3. **Long terme** : Ajout d'upload d'images pour diagnostic instantané

---

## ✨ Fonctionnalités Implémentées

### 🗺️ Gestion des Parcelles
- ✅ Création et gestion de parcelles géolocalisées
- ✅ Visualisation sur carte interactive (Leaflet)
- ✅ Historique des analyses par parcelle
- ✅ Calcul automatique des surfaces (hectares)

### 📡 Analyse Satellite
- ✅ Intégration avec **Google Earth Engine**
- ✅ Acquisition d'images **Sentinel-2**
- ✅ Calcul des indices **NDVI** et **NDWI**
- ✅ Analyse sur 30 jours avec détection de tendances
- ✅ Génération d'images RGB et NDVI pour chaque parcelle

### 🌤️ Données Météorologiques
- ✅ Intégration **API NASA POWER**
- ✅ Température, humidité, précipitations en temps réel
- ✅ Historique météo sur 30 jours
- ✅ Corrélation avec le risque fongique

### 📊 Analyse des Risques
- ✅ Score de risque d'anthracnose (0-100%)
- ✅ Décomposition des facteurs (NDVI, NDWI, météo, tendances)
- ✅ Jauges visuelles interactives
- ✅ Code couleur : Vert/Jaune/Orange/Rouge

### 📈 Analyse Temporelle
- ✅ Graphiques d'évolution sur 30 jours
- ✅ Corrélation précipitations/risque
- ✅ Détection automatique des anomalies
- ✅ Indicateurs de tendance (↑ ↓ →)

### 👤 Gestion Utilisateurs
- ✅ Authentification sécurisée (session Flask)
- ✅ Interface administrateur
- ✅ Gestion des producteurs
- ✅ Rôles : Administrateur, Producteur

---

## 🛠️ Stack Technique

### Backend
| Technologie | Version | Usage |
|-------------|---------|-------|
| **Python** | 3.8+ | Langage principal |
| **Flask** | 2.x | Framework web |
| **PostgreSQL** | 13+ | Base de données |
| **PostGIS** | 3.x | Extension géospatiale |
| **Google Earth Engine** | API Python | Données satellites |
| **NASA POWER** | API REST | Données météo |

### Frontend
| Technologie | Version | Usage |
|-------------|---------|-------|
| **HTML5/CSS3** | - | Structure et style |
| **JavaScript** | ES6+ | Logique client |
| **Chart.js** | 4.x | Graphiques interactifs |
| **Leaflet** | 1.9 | Cartes interactives |
| **Bootstrap** | 5.x | Framework CSS |

### Machine Learning
| Technologie | Version | Usage |
|-------------|---------|-------|
| **TensorFlow** | 2.x | Deep Learning (CNN) |
| **scikit-learn** | 1.x | MaxEnt, preprocessing |
| **PyTorch** | 2.x | Alternative CNN |
| **Albumentations** | 1.x | Augmentation d'images |

---

## 📁 Structure du Projet

```
anacarde-anthracnose-detector/
├── 📄 anacarde_app.py          # 🚀 Application Flask principale
├── 📄 requirements.txt         # 📦 Dépendances Python
├── 📄 .gitignore              # 🙈 Fichiers ignorés
├── 📄 LICENSE                 # 📜 Licence MIT
│
├── 📂 anacarde/               # Module principal anacarde
│   ├── analyzer.py            # Analyseur avec NDVI/NDWI/météo
│   ├── routes.py              # Routes API Flask
│   ├── integration.py         # Intégration Earth Engine
│   ├── 📂 api/                # Endpoints REST
│   ├── 📂 models/             # Modèles de données
│   ├── 📂 utils/              # Utilitaires (satellite, météo)
│   ├── 📂 data/               # Données géographiques CI
│   └── 📂 ia_model/           # 🤖 Modèle IA (CNN)
│       ├── train.py           # Script d'entraînement
│       ├── 📂 models/         # Architecture CNN
│       ├── 📂 data/           # Datasets
│       └── 📂 utils/          # Prétraitement images
│
├── 📂 ml_model/               # 🤖 Modèle ML (MaxEnt)
│   ├── 📂 models/             # Modèles entraînés (.pkl)
│   ├── 📂 scripts/            # Scripts ML
│   ├── 📂 notebooks/          # Jupyter notebooks
│   └── 📂 data/               # Features et prédictions
│
├── 📂 src/                    # Module satellite legacy
│   ├── satellite_imagery.py   # Traitement Earth Engine
│   └── schema.sql             # Schéma BDD
│
├── 📂 static/                 # 🎨 Fichiers statiques
│   ├── 📂 css/                # Feuilles de style
│   ├── 📂 js/                 # Scripts JavaScript
│   └── 📂 images/             # Images et icônes
│
└── 📂 templates/              # 📄 Templates HTML Jinja2
    ├── index.html             # Dashboard principal
    └── admin_*.html           # Interfaces admin
```

---

## 🚀 Installation

### Prérequis

- **Python 3.8+**
- **PostgreSQL 13+** avec extension PostGIS
- **Compte Google Earth Engine** (gratuit pour la recherche)

### 1. Cloner le repository

```bash
git clone https://github.com/Bessyto7/plantation-health-monitoring.git
cd plantation-health-monitoring
```

### 2. Créer un environnement virtuel

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

### 3. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 4. Configurer PostgreSQL

```sql
-- Créer la base de données
CREATE DATABASE cacao_surveillance;

-- Activer PostGIS
\c cacao_surveillance
CREATE EXTENSION postgis;
```

```bash
# Importer le schéma
psql -d cacao_surveillance -f src/schema.sql
```

### 5. Configurer Google Earth Engine

```bash
# Authentification (ouvre un navigateur)
earthengine authenticate
```

### 6. Configuration

Modifier les paramètres dans `anacarde_app.py` :

```python
# Base de données
DB_HOST = 'localhost'
DB_NAME = 'cacao_surveillance'
DB_USER = 'postgres'
DB_PASSWORD = 'votre_mot_de_passe'

# Flask
SECRET_KEY = 'votre_cle_secrete'
```

### 7. Lancer l'application

```bash
python anacarde_app.py
```

L'application sera accessible sur : **http://localhost:5001**

---

## 📖 Utilisation

### Comptes de démonstration

| Rôle | Identifiant | Mot de passe |
|------|-------------|--------------|
| Administrateur | `admin` | `admin123` |
| Producteur (démo) | `demo` | `password` |

### Workflow de surveillance

```
1️⃣ CONNEXION
   └→ Se connecter avec les identifiants

2️⃣ SÉLECTION PARCELLE
   └→ Cliquer sur une parcelle sur la carte

3️⃣ ANALYSE
   └→ Cliquer sur "Analyser la parcelle"
   └→ Attente du traitement satellite (~10-30s)

4️⃣ CONSULTATION DES RÉSULTATS
   ├→ 📊 Score de risque global
   ├→ 🌤️ Onglet Météo (température, humidité, pluie)
   ├→ 🌿 Onglet Végétation (NDVI, NDWI, santé)
   └→ 📈 Onglet Analyse temporelle (tendances 30j)

5️⃣ ACTIONS
   └→ Suivre les recommandations selon le niveau de risque
```

### Interprétation du Score de Risque

| Score | Niveau | Couleur | Action recommandée |
|-------|--------|---------|-------------------|
| 0-25% | Faible | 🟢 Vert | Surveillance normale |
| 26-50% | Modéré | 🟡 Jaune | Surveillance accrue |
| 51-75% | Élevé | 🟠 Orange | Inspection terrain recommandée |
| 76-100% | Critique | 🔴 Rouge | Intervention urgente |

---

## 🔌 API REST

### Endpoints principaux

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `GET` | `/api/parcelles` | Liste des parcelles |
| `GET` | `/api/parcelle/<id>` | Détails d'une parcelle |
| `POST` | `/api/analyze/<id>` | Lancer une analyse |
| `GET` | `/api/analysis/<id>` | Récupérer les résultats |

### Exemple de réponse d'analyse

```json
{
  "success": true,
  "parcel_id": "P001",
  "risque_anthracnose": 65,
  "ndvi_mean": 0.72,
  "ndwi_mean": 0.45,
  "facteurs_risque": {
    "ndvi_factor": 25,
    "ndwi_factor": 15,
    "weather_factor": 15,
    "trend_factor": 10
  },
  "weather_data": {
    "temperature": 28.5,
    "humidity": 78,
    "precipitation": 12.3
  },
  "recommandations": [
    "Surveillance accrue recommandée",
    "Conditions favorables au développement fongique"
  ]
}
```

---

## 🗺️ Roadmap

### ✅ Phase 1 - MVP (Complété)
- [x] Interface utilisateur responsive
- [x] Intégration Google Earth Engine
- [x] Calcul NDVI/NDWI
- [x] Données météorologiques
- [x] Score de risque basé sur règles

### 🔶 Phase 2 - IA (En cours)
- [x] Architecture CNN définie
- [x] Datasets identifiés
- [ ] Entraînement du modèle CNN
- [ ] Intégration de l'inférence

### ⏳ Phase 3 - Production (À venir)
- [ ] Upload d'images pour diagnostic
- [ ] Notifications push/SMS
- [ ] Application mobile
- [ ] API publique

---

## 👥 Équipe

- **Développeur Full-Stack** - Architecture, Backend Flask, Frontend
- **Data Scientist** - Modèles IA, analyse de données
- **Expert SIG** - Intégration Earth Engine, PostGIS

---

## 📄 Licence

Ce projet est sous licence MIT. Voir le fichier [LICENSE](LICENSE) pour plus de détails.

---

## 🙏 Remerciements

- [Google Earth Engine](https://earthengine.google.com/) - Plateforme d'analyse géospatiale
- [NASA POWER](https://power.larc.nasa.gov/) - Données météorologiques
- [ESA Copernicus](https://www.copernicus.eu/) - Programme Sentinel-2
- [OpenStreetMap](https://www.openstreetmap.org/) - Données cartographiques
- La communauté agricole de Côte d'Ivoire 🇨🇮

---

<p align="center">
  <strong>🌱 L'IA au service des agriculteurs ivoiriens 🇨🇮</strong>
</p>

<p align="center">
  Made with ❤️ for Côte d'Ivoire
</p>
