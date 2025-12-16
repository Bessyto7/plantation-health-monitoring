"""
Module de visualisation des résultats pour la détection du CSSV (Cocoa Swollen Shoot Virus).

Ce module génère des visualisations accessibles et compréhensibles pour les agriculteurs
à partir des résultats de l'analyse temporelle. Il utilise une terminologie prudente
et adaptée, mettant l'accent sur la notion de "suspicion" plutôt que de "diagnostic confirmé".
"""

import os
import sys
import json
import datetime
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.ticker import MaxNLocator
import seaborn as sns
from PIL import Image, ImageDraw, ImageFont
import warnings
warnings.filterwarnings('ignore')

# Ajouter le répertoire parent au path pour pouvoir importer les modules existants
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.append(parent_dir)

# Chemins des données
DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))
OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'outputs'))
VISUALIZATION_DIR = os.path.join(OUTPUT_DIR, 'visualization')
REPORT_DIR = os.path.join(OUTPUT_DIR, 'reports')

# S'assurer que les répertoires existent
os.makedirs(VISUALIZATION_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

# Constantes pour la visualisation
RISK_COLORS = {
    'high_risk': '#d9534f',      # Rouge
    'medium_risk': '#f0ad4e',    # Orange
    'low_risk': '#5cb85c'        # Vert
}

RISK_LABELS = {
    'high_risk': 'Présence de CSSV suspectée',
    'medium_risk': 'Signes à surveiller',
    'low_risk': 'Parcelle probablement saine'
}

class CSSVResultVisualizer:
    """
    Classe pour générer des visualisations adaptées aux agriculteurs
    à partir des résultats de l'analyse de détection du CSSV.
    """
    
    def __init__(self):
        """Initialise le visualiseur de résultats."""
        self.output_dir = OUTPUT_DIR
        print("Visualiseur de résultats CSSV initialisé.")
    
    def create_parcel_report(self, analysis_result):
        """
        Crée un rapport visuel complet pour une parcelle.
        
        Args:
            analysis_result: Dictionnaire contenant les résultats d'analyse
            
        Returns:
            Chemin vers le rapport généré (PNG)
        """
        if not analysis_result:
            print("Aucun résultat d'analyse fourni.")
            return None
        
        parcel_id = analysis_result['parcel_id']
        risk_score = analysis_result['risk_score']
        status = analysis_result['status']
        message = analysis_result['message']
        
        # Créer une figure avec plusieurs sous-graphiques
        fig = plt.figure(figsize=(12, 10))
        fig.suptitle(f"Rapport de surveillance - Parcelle {parcel_id}", fontsize=16)
        
        # 1. Jauge de risque
        ax1 = plt.subplot2grid((3, 3), (0, 0), colspan=1)
        self._create_risk_gauge(ax1, risk_score)
        
        # 2. Message principal
        ax2 = plt.subplot2grid((3, 3), (0, 1), colspan=2)
        self._create_status_box(ax2, status, message, analysis_result.get('confidence', 0))
        
        # 3. Évolution des indices (graphique temporel)
        # Pour cela, nous devons récupérer les données temporelles
        ax3 = plt.subplot2grid((3, 3), (1, 0), colspan=3)
        self._load_and_plot_time_series(ax3, parcel_id)
        
        # 4. Facteurs de risque (graphique en barres)
        ax4 = plt.subplot2grid((3, 3), (2, 0), colspan=3)
        self._create_factor_analysis(ax4, analysis_result)
        
        plt.tight_layout(rect=[0, 0, 1, 0.96])  # Ajuster pour le titre principal
        
        # Sauvegarder le rapport
        output_path = os.path.join(REPORT_DIR, f"rapport_parcelle_{parcel_id}.png")
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        print(f"Rapport créé: {output_path}")
        return output_path
    
    def create_multi_parcel_summary(self, results_df):
        """
        Crée un résumé visuel pour plusieurs parcelles.
        
        Args:
            results_df: DataFrame contenant les résultats d'analyse
            
        Returns:
            Chemin vers le résumé généré (PNG)
        """
        if results_df is None or len(results_df) == 0:
            print("Aucun résultat à visualiser.")
            return None
        
        # Créer une figure
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 7))
        fig.suptitle("Résumé de surveillance des parcelles", fontsize=16)
        
        # 1. Distribution des niveaux de risque (camembert)
        status_counts = results_df['status'].value_counts()
        labels = [RISK_LABELS.get(s, s) for s in status_counts.index]
        colors = [RISK_COLORS.get(s, '#aaaaaa') for s in status_counts.index]
        
        ax1.pie(status_counts, labels=labels, colors=colors, autopct='%1.1f%%', 
                shadow=False, startangle=90)
        ax1.set_title('Distribution des niveaux de risque')
        
        # 2. Scores de risque par parcelle (graphique en barres)
        sorted_df = results_df.sort_values('risk_score', ascending=False).head(10)
        
        # Définir les couleurs en fonction du statut
        bar_colors = [RISK_COLORS.get(status, '#aaaaaa') for status in sorted_df['status']]
        
        ax2.barh(sorted_df['parcel_id'].astype(str), sorted_df['risk_score'], color=bar_colors)
        ax2.set_xlabel('Score de risque CSSV')
        ax2.set_ylabel('Parcelle ID')
        ax2.set_title('Top 10 parcelles par score de risque')
        ax2.set_xlim(0, 100)
        
        # Ajouter une légende
        patches = [mpatches.Patch(color=color, label=label) 
                   for label, color in zip(labels, colors)]
        ax2.legend(handles=patches, loc='lower right')
        
        plt.tight_layout(rect=[0, 0, 1, 0.96])  # Ajuster pour le titre principal
        
        # Sauvegarder le résumé
        output_path = os.path.join(REPORT_DIR, "resume_surveillance_parcelles.png")
        plt.savefig(output_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        print(f"Résumé créé: {output_path}")
        return output_path
    
    def create_farmer_friendly_report(self, analysis_result):
        """
        Crée un rapport simplifié et adapté aux agriculteurs, avec plus d'explications
        et moins de données techniques.
        
        Args:
            analysis_result: Dictionnaire contenant les résultats d'analyse
            
        Returns:
            Chemin vers le rapport généré (PNG)
        """
        if not analysis_result:
            print("Aucun résultat d'analyse fourni.")
            return None
        
        parcel_id = analysis_result['parcel_id']
        risk_score = analysis_result['risk_score']
        status = analysis_result['status']
        
        # Créer une image de base (fond blanc)
        width, height = 800, 1000
        image = Image.new('RGB', (width, height), color='white')
        draw = ImageDraw.Draw(image)
        
        try:
            # Charger les polices (fallback sur une police par défaut si nécessaire)
            try:
                title_font = ImageFont.truetype("Arial Bold", 36)
                heading_font = ImageFont.truetype("Arial Bold", 24)
                body_font = ImageFont.truetype("Arial", 20)
            except IOError:
                title_font = ImageFont.load_default()
                heading_font = ImageFont.load_default()
                body_font = ImageFont.load_default()
            
            # Titre
            draw.text((width//2, 50), f"État de la Parcelle #{parcel_id}", 
                      fill='black', font=title_font, anchor="mm")
            
            # Date
            date_str = datetime.datetime.now().strftime("%d/%m/%Y")
            draw.text((width//2, 90), f"Rapport généré le {date_str}", 
                      fill='gray', font=body_font, anchor="mm")
            
            # Statut (rectangle coloré avec texte)
            status_color = RISK_COLORS.get(status, '#aaaaaa')
            status_text = RISK_LABELS.get(status, status)
            
            # Dessiner le rectangle de statut
            draw.rectangle([(100, 150), (width-100, 220)], fill=status_color)
            draw.text((width//2, 185), status_text, 
                      fill='white', font=heading_font, anchor="mm")
            
            # Message d'explication adapté au niveau de risque
            if status == 'high_risk':
                explanation = [
                    "• Des signes de stress végétatif pouvant correspondre au",
                    "  Swollen Shoot ont été détectés dans votre parcelle.",
                    "",
                    "• Ce résultat est basé sur l'analyse des images satellites des",
                    "  dernières semaines, qui montrent une diminution importante",
                    "  de la vigueur des cacaoyers.",
                    "",
                    "• IMPORTANT: Ce système détecte des signes suspects,",
                    "  mais seule une inspection sur le terrain peut confirmer",
                    "  définitivement la présence de la maladie."
                ]
                
                recommendations = [
                    "1. Inspectez rapidement la parcelle pour rechercher les",
                    "   symptômes visuels du Swollen Shoot (gonflement des tiges,",
                    "   décoloration des feuilles).",
                    "",
                    "2. Consultez un technicien agricole pour une confirmation.",
                    "",
                    "3. Isolez cette zone pour éviter une propagation potentielle.",
                    "",
                    "4. Envisagez de prendre des photos de symptômes suspects",
                    "   pour les montrer à des experts."
                ]
            
            elif status == 'medium_risk':
                explanation = [
                    "• Certains changements dans votre parcelle pourraient",
                    "  indiquer un début de stress des cacaoyers.",
                    "",
                    "• Ces changements pourraient être liés au Swollen Shoot,",
                    "  mais aussi à d'autres facteurs comme le manque d'eau",
                    "  ou des problèmes nutritionnels.",
                    "",
                    "• Une surveillance accrue est recommandée pour détecter",
                    "  toute évolution négative."
                ]
                
                recommendations = [
                    "1. Surveillez cette zone lors de vos prochaines visites",
                    "   de la parcelle.",
                    "",
                    "2. Vérifiez si les arbres présentent des signes visibles",
                    "   de stress ou de maladie.",
                    "",
                    "3. Si possible, assurez un bon approvisionnement en eau",
                    "   et vérifiez l'état nutritionnel des sols."
                ]
            
            else:  # low_risk
                explanation = [
                    "• Votre parcelle semble montrer des signes normaux",
                    "  de santé végétale d'après les dernières images satellites.",
                    "",
                    "• Aucun pattern typique du Swollen Shoot n'a été détecté",
                    "  dans les indices de végétation analysés.",
                    "",
                    "• Continuez vos bonnes pratiques agricoles pour maintenir",
                    "  la santé de vos cacaoyers."
                ]
                
                recommendations = [
                    "1. Maintenez vos pratiques régulières d'entretien",
                    "   de la parcelle.",
                    "",
                    "2. Restez vigilant lors de vos visites pour détecter",
                    "   tout changement.",
                    "",
                    "3. Consultez les prochains rapports pour suivre",
                    "   l'évolution de votre parcelle."
                ]
            
            # Dessiner l'explication
            draw.text((100, 260), "Ce que ce rapport signifie:", 
                      fill='black', font=heading_font)
            
            y_position = 310
            for line in explanation:
                draw.text((120, y_position), line, fill='black', font=body_font)
                y_position += 30
            
            # Dessiner les recommandations
            draw.text((100, y_position + 20), "Actions recommandées:", 
                      fill='black', font=heading_font)
            
            y_position += 70
            for line in recommendations:
                draw.text((120, y_position), line, fill='black', font=body_font)
                y_position += 30
            
            # Note de bas de page
            footer_text = "Ce rapport est généré automatiquement par un système d'analyse d'images satellites."
            footer_text2 = "Il doit être utilisé comme outil d'aide, et non comme diagnostic définitif."
            
            draw.text((width//2, height-70), footer_text, 
                      fill='gray', font=body_font, anchor="mm")
            draw.text((width//2, height-40), footer_text2, 
                      fill='gray', font=body_font, anchor="mm")
            
            # Sauvegarder l'image
            output_path = os.path.join(REPORT_DIR, f"rapport_simplifie_parcelle_{parcel_id}.png")
            image.save(output_path)
            
            print(f"Rapport simplifié créé: {output_path}")
            return output_path
            
        except Exception as e:
            print(f"Erreur lors de la création du rapport simplifié: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def _create_risk_gauge(self, ax, risk_score):
        """Crée une jauge visuelle pour le score de risque."""
        
        # Vérifier si risk_score est None et le remplacer par une valeur par défaut si nécessaire
        if risk_score is None:
            print("AVERTISSEMENT: risk_score est None dans _create_risk_gauge, utilisation d'une valeur par défaut de 0")
            risk_score = 0
        
        # S'assurer que risk_score est un nombre valide
        try:
            risk_score = float(risk_score)  # Conversion sécurisée
        except (TypeError, ValueError):
            print(f"ERREUR: Impossible de convertir risk_score '{risk_score}' en nombre dans _create_risk_gauge")
            risk_score = 0
            
        # Configurer la jauge
        ax.set_aspect('equal')
        ax.set_xlim(-1.1, 1.1)
        ax.set_ylim(-1.1, 1.1)
        
        # Fond de la jauge (arc gris)
        theta = np.linspace(np.pi, 0, 100)
        r = 0.9
        x = r * np.cos(theta)
        y = r * np.sin(theta)
        ax.plot(x, y, color='lightgray', linewidth=20, solid_capstyle='round')
        
        # Segments colorés (vert, jaune, rouge)
        theta_green = np.linspace(np.pi, np.pi*2/3, 100)
        x_green = r * np.cos(theta_green)
        y_green = r * np.sin(theta_green)
        ax.plot(x_green, y_green, color='#5cb85c', linewidth=20, solid_capstyle='round')
        
        theta_yellow = np.linspace(np.pi*2/3, np.pi/3, 100)
        x_yellow = r * np.cos(theta_yellow)
        y_yellow = r * np.sin(theta_yellow)
        ax.plot(x_yellow, y_yellow, color='#f0ad4e', linewidth=20, solid_capstyle='round')
        
        theta_red = np.linspace(np.pi/3, 0, 100)
        x_red = r * np.cos(theta_red)
        y_red = r * np.sin(theta_red)
        ax.plot(x_red, y_red, color='#d9534f', linewidth=20, solid_capstyle='round')
        
        # Convertir le score (0-100) en angle (pi-0)
        # Nous avons déjà vérifié que risk_score est un nombre valide
        theta_needle = np.pi * (1 - risk_score/100)
        
        # Aiguille
        needle_length = 0.8
        ax.arrow(0, 0, needle_length * np.cos(theta_needle), needle_length * np.sin(theta_needle),
                 width=0.02, head_width=0.1, head_length=0.15, fc='black', ec='black')
        
        # Point central
        circle = plt.Circle((0, 0), 0.1, fc='black')
        ax.add_patch(circle)
        
        # Texte du score
        ax.text(0, -0.4, f"{risk_score:.0f}", fontsize=24, ha='center', va='center')
        ax.text(0, -0.55, "Score de risque", fontsize=12, ha='center', va='center')
        
        # Supprimer les axes
        ax.set_axis_off()
    
    def _create_status_box(self, ax, status, message, confidence):
        """Crée une boîte de statut avec le message principal."""
        
        # Configurer la zone de texte
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 10)
        
        # Couleur de fond selon le statut
        rect_color = RISK_COLORS.get(status, '#aaaaaa')
        rect = plt.Rectangle((0.5, 0.5), 9, 9, fc=rect_color, alpha=0.2)
        ax.add_patch(rect)
        
        # Message principal
        if message is None:
            message = "Information non disponible"
        ax.text(5, 7, message, fontsize=16, weight='bold', ha='center', va='center')
        
        # Niveau de confiance - vérifier si la valeur est None
        if confidence is None:
            confidence_text = "Niveau de confiance: Non disponible"
        else:
            # S'assurer que confidence est un nombre valide
            try:
                confidence = float(confidence)
                confidence_text = f"Niveau de confiance: {confidence:.0f}%"
            except (TypeError, ValueError):
                confidence_text = "Niveau de confiance: Non disponible"
                
        ax.text(5, 5, confidence_text, fontsize=12, ha='center', va='center')
        
        # Note explicative
        note = "Cette évaluation est basée sur l'analyse des images satellites et\n"
        note += "des variables environnementales. Seule une inspection sur le terrain\n"
        note += "peut confirmer définitivement la présence de la maladie."
        
        ax.text(5, 3, note, fontsize=10, ha='center', va='center', style='italic')
        
        # Supprimer les axes
        ax.set_axis_off()
    
    def _load_and_plot_time_series(self, ax, parcel_id):
        """
        Charge et trace les données temporelles des indices NDVI/NDWI.
        Cette fonction simule les données si le fichier n'existe pas.
        """
        
        # Vérifier si le fichier existe déjà
        time_series_path = os.path.join(VISUALIZATION_DIR, f'parcel_{parcel_id}_time_series.png')
        
        if os.path.exists(time_series_path):
            # Si le graphique existe, l'afficher directement
            try:
                img = plt.imread(time_series_path)
                ax.imshow(img)
                ax.set_axis_off()
                return
            except:
                pass  # En cas d'erreur, continuer et simuler les données
        
        # Simuler des données temporelles
        # Dans une implémentation réelle, ces données viendraient de la base de données
        dates = pd.date_range(end=datetime.datetime.now(), periods=8, freq='7D')
        
        # Simuler des tendances de NDVI/NDWI selon un pattern réaliste
        np.random.seed(parcel_id)  # Pour la reproductibilité
        
        # NDVI de base entre 0.6 et 0.8 (typique pour le cacao)
        base_ndvi = 0.7 + np.random.uniform(-0.1, 0.1)
        
        # NDWI de base entre 0.3 et 0.5
        base_ndwi = 0.4 + np.random.uniform(-0.1, 0.1)
        
        # Générer des tendances avec un peu de bruit
        # Pour les parcelles à ID pair, simuler un déclin (potentiellement CSSV)
        if parcel_id % 2 == 0:
            ndvi_trend = np.linspace(0, -0.15, len(dates))  # Déclin du NDVI
            ndwi_trend = np.linspace(0, -0.05, len(dates))  # Déclin plus léger du NDWI
        else:
            ndvi_trend = np.linspace(0, -0.05, len(dates))  # Déclin léger (normal)
            ndwi_trend = np.linspace(0, -0.04, len(dates))  # Déclin similaire du NDWI
        
        # Ajouter du bruit
        ndvi_noise = np.random.normal(0, 0.02, len(dates))
        ndwi_noise = np.random.normal(0, 0.015, len(dates))
        
        # Combiner les tendances et le bruit
        ndvi_values = base_ndvi + ndvi_trend + ndvi_noise
        ndwi_values = base_ndwi + ndwi_trend + ndwi_noise
        
        # Créer le DataFrame
        time_series = pd.DataFrame({
            'date': dates,
            'ndvi': ndvi_values,
            'ndwi': ndwi_values
        })
        
        # Tracer le NDVI
        ax.plot(time_series['date'], time_series['ndvi'], 'g-', marker='o', label='NDVI')
        
        # Tracer le NDWI sur le même axe
        ax.plot(time_series['date'], time_series['ndwi'], 'b-', marker='s', label='NDWI')
        
        # Ajouter un titre et une légende
        ax.set_title('Évolution des indices de végétation')
        ax.set_ylabel('Valeur de l\'indice')
        ax.legend()
        
        # Ajouter une grille
        ax.grid(True, linestyle='--', alpha=0.6)
        
        # Formater l'axe des dates
        plt.xticks(rotation=45)
        
        # Zone critique pour le NDVI (seuil approximatif pour le CSSV)
        ax.axhline(y=0.6, color='r', linestyle='--', alpha=0.5)
        ax.text(time_series['date'].iloc[0], 0.6, 'Seuil critique NDVI', 
                color='r', fontsize=8, va='bottom', ha='left')
    
    def _create_factor_analysis(self, ax, analysis_result):
        """Crée un graphique des facteurs de risque identifiés."""
        
        # Définir des fonctions helper pour un accès sécurisé aux données
        def safe_get(dict_obj, key, default=0):
            """Récupère une valeur du dictionnaire de manière sécurisée."""
            value = dict_obj.get(key, default)
            if value is None:
                return default
            try:
                return float(value)
            except (TypeError, ValueError):
                return default
        
        # Facteurs à afficher (extraits des résultats de manière sécurisée)
        factors = {
            'Baisse récente NDVI': abs(safe_get(analysis_result, 'ndvi_short_change')) * 100,
            'Ratio NDVI/NDWI': min(safe_get(analysis_result, 'short_term_ratio', 1) / 3, 1) * 100,
            'Tendance long terme': abs(safe_get(analysis_result, 'ndvi_long_trend')) * 5000,
            'Facteur sécheresse': (1 - safe_get(analysis_result, 'drought_factor')) * 100,
            'Saisonnalité': (1 - safe_get(analysis_result, 'harvest_factor')) * 100
        }
        
        # Trier les facteurs par importance
        sorted_factors = {k: v for k, v in sorted(factors.items(), key=lambda item: item[1], reverse=True)}
        
        # Tracer les barres
        colors = ['#3498db', '#2ecc71', '#e74c3c', '#f39c12', '#9b59b6']
        y_pos = np.arange(len(sorted_factors))
        performance = list(sorted_factors.values())
        
        # Limite à 100%
        performance = [min(p, 100) for p in performance]
        
        # Tracer les barres horizontales
        bars = ax.barh(y_pos, performance, align='center', color=colors)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(list(sorted_factors.keys()))
        
        # Ajouter les valeurs à la fin des barres
        for i, v in enumerate(performance):
            ax.text(v + 2, i, f"{v:.0f}%", va='center')
        
        # Configurer les axes
        ax.set_xlim(0, 120)  # Pour laisser de l'espace pour les étiquettes
        ax.set_title('Facteurs contribuant au score de risque')
        ax.set_xlabel('Importance relative (%)')
        
        # Inverser l'axe Y pour que le facteur le plus important soit en haut
        ax.invert_yaxis()

def main():
    """Fonction principale pour tester le visualiseur."""
    
    visualizer = CSSVResultVisualizer()
    
    # Exemple de résultat d'analyse
    sample_result = {
        'parcel_id': 1,
        'date': datetime.datetime.now(),
        'status': 'medium_risk',
        'message': 'Signes potentiels de CSSV - À surveiller',
        'risk_score': 45.3,
        'confidence': 68.5,
        'ndvi_short_change': -0.07,
        'ndwi_short_change': -0.02,
        'ndvi_long_trend': -0.002,
        'ndwi_long_trend': -0.001,
        'drought_factor': 0.2,
        'harvest_factor': 0.3
    }
    
    # Créer les visualisations
    report_path = visualizer.create_parcel_report(sample_result)
    farmer_report_path = visualizer.create_farmer_friendly_report(sample_result)
    
    print(f"Rapports créés:")
    print(f"- Rapport détaillé: {report_path}")
    print(f"- Rapport agriculteur: {farmer_report_path}")
    
    # Exemple de résumé multi-parcelles
    # Simuler un DataFrame de résultats
    results_data = []
    for i in range(1, 11):
        # Simuler des scores de risque variés
        risk_score = np.random.uniform(10, 90)
        
        # Déterminer le statut en fonction du score
        if risk_score >= 70:
            status = 'high_risk'
            message = 'Présence de CSSV fortement suspectée'
        elif risk_score >= 40:
            status = 'medium_risk'
            message = 'Signes potentiels de CSSV - À surveiller'
        else:
            status = 'low_risk'
            message = 'Aucun signe suspect de CSSV détecté'
            
        results_data.append({
            'parcel_id': i,
            'risk_score': risk_score,
            'status': status,
            'message': message
        })
    
    results_df = pd.DataFrame(results_data)
    summary_path = visualizer.create_multi_parcel_summary(results_df)
    print(f"- Résumé multi-parcelles: {summary_path}")

if __name__ == "__main__":
    main()
