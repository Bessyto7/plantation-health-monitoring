"""
Module pour la récupération et l'analyse des données météorologiques pertinentes
pour la détection de l'anthracnose sur l'anacardier.

Les conditions favorables à l'anthracnose sont:
- Humidité relative > 90%
- Températures entre 22-32°C
"""

import requests
import json
from datetime import datetime, timedelta
import numpy as np
import os
from io import BytesIO
import matplotlib.pyplot as plt
import pandas as pd

class WeatherDataManager:
    def __init__(self):
        """Initialise le gestionnaire de données météorologiques."""
        self.cache = {}  # Cache simple pour éviter des requêtes redondantes
        
    def get_nasa_power_data(self, latitude, longitude, start_date=None, end_date=None):
        """
        Récupère les données météorologiques de l'API NASA POWER.
        Cette API est gratuite et ne nécessite pas de clé API.
        
        Args:
            latitude: Latitude du point d'intérêt
            longitude: Longitude du point d'intérêt
            start_date: Date de début au format 'YYYYMMDD'
            end_date: Date de fin au format 'YYYYMMDD'
            
        Returns:
            Dictionnaire contenant les données météorologiques ou None en cas d'erreur
        """
        try:
            # Définir les dates par défaut si non spécifiées
            if end_date is None:
                end_date = datetime.now().strftime('%Y%m%d')
            if start_date is None:
                # Utiliser la période de 45 jours comme demandé pour l'anacarde
                start_date = (datetime.now() - timedelta(days=45)).strftime('%Y%m%d')
            
            # Vérifier si on a déjà les données en cache
            cache_key = f"{latitude}_{longitude}_{start_date}_{end_date}"
            if cache_key in self.cache:
                print(f"Utilisation des données météo en cache pour {cache_key}")
                return self.cache[cache_key]
            
            # URL de l'API NASA POWER
            base_url = "https://power.larc.nasa.gov/api/temporal/daily/point"
            
            # Paramètres de la requête
            params = {
                'parameters': 'T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M',  # Température moyenne, max, min, précipitations, humidité
                'community': 'AG',  # Communauté agricole (données optimisées pour l'agriculture)
                'longitude': longitude,
                'latitude': latitude,
                'start': start_date,
                'end': end_date,
                'format': 'JSON'
            }
            
            print(f"Récupération des données météo pour ({latitude}, {longitude}) du {start_date} au {end_date}")
            
            # Effectuer la requête
            response = requests.get(base_url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                
                # Extraire et reformater les données pertinentes
                weather_data = self._process_nasa_power_data(data)
                
                # Mettre en cache les données
                self.cache[cache_key] = weather_data
                
                return weather_data
            else:
                print(f"ERREUR: L'API NASA POWER a retourné le code {response.status_code}")
                return None
                
        except Exception as e:
            print(f"ERREUR lors de la récupération des données météo: {str(e)}")
            return None
    
    def _process_nasa_power_data(self, data):
        """
        Traite les données brutes de l'API NASA POWER.
        
        Args:
            data: Données JSON retournées par l'API
            
        Returns:
            Dictionnaire formaté avec les données météorologiques
        """
        weather_data = {
            'daily_data': [],
            'summary': {},
            'anthracnose_risk': {}
        }
        
        try:
            # Vérifier la structure des données
            if 'properties' not in data or 'parameter' not in data['properties']:
                print("ERREUR: Format de données NASA POWER invalide")
                return weather_data
            
            parameters = data['properties']['parameter']
            
            # Récupérer les dates (tri pour s'assurer de l'ordre chronologique)
            dates = sorted([d for d in parameters['T2M'].keys() if d.isdigit()])
            
            # Parcourir les données quotidiennes
            for date in dates:
                # Vérifier si la date est une clé valide dans tous les paramètres
                if (date in parameters['T2M'] and date in parameters['PRECTOTCORR'] 
                    and date in parameters['RH2M']):
                    
                    # Récupérer les valeurs
                    temp = parameters['T2M'][date]
                    humidity = parameters['RH2M'][date]
                    temp_max = parameters['T2M_MAX'][date]
                    temp_min = parameters['T2M_MIN'][date]
                    precip = parameters['PRECTOTCORR'][date]
                    
                    # IMPORTANT: NASA POWER utilise -999 comme valeur pour les données manquantes
                    # On ignore les jours avec des données manquantes
                    if temp == -999 or humidity == -999 or temp_max == -999 or temp_min == -999 or precip == -999:
                        print(f"Données manquantes pour {date}, ignoré")
                        continue
                    
                    # Vérifier les conditions favorables à l'anthracnose
                    # (humidité >90% et températures 22-32°C)
                    is_favorable = (humidity > 90 and temp >= 22 and temp <= 32)
                    
                    daily_data = {
                        'date': datetime.strptime(date, '%Y%m%d').strftime('%Y-%m-%d'),
                        'temp_avg': temp,
                        'temp_max': temp_max,
                        'temp_min': temp_min,
                        'precipitation_mm': precip,
                        'humidity_pct': humidity,
                        'anthracnose_favorable': is_favorable
                    }
                    
                    weather_data['daily_data'].append(daily_data)
            
            # Calculer les statistiques sur la période
            if weather_data['daily_data']:
                # Nombre de jours avec conditions favorables
                favorable_days = sum(1 for day in weather_data['daily_data'] if day['anthracnose_favorable'])
                total_days = len(weather_data['daily_data'])
                
                # Calculer les moyennes
                avg_temp = sum(day['temp_avg'] for day in weather_data['daily_data']) / total_days
                avg_humidity = sum(day['humidity_pct'] for day in weather_data['daily_data']) / total_days
                total_precip = sum(day['precipitation_mm'] for day in weather_data['daily_data'])
                
                # Calculer le risque d'anthracnose basé sur les conditions météo
                risk_pct = (favorable_days / total_days * 100) if total_days > 0 else 0
                risk_level = 'FAIBLE'
                if risk_pct > 50:
                    risk_level = 'ÉLEVÉ'
                elif risk_pct > 25:
                    risk_level = 'MOYEN'
                
                # Ajouter le résumé météo
                weather_data['summary'] = {
                    'period_start': weather_data['daily_data'][0]['date'],
                    'period_end': weather_data['daily_data'][-1]['date'],
                    'days_analyzed': total_days,
                    'avg_temperature': avg_temp,
                    'avg_humidity': avg_humidity,
                    'total_precipitation': total_precip,
                    'anthracnose_favorable_days': favorable_days
                }
                
                # Ajouter l'évaluation du risque
                weather_data['anthracnose_risk'] = {
                    'risk_percentage': risk_pct,
                    'risk_level': risk_level,
                    'consecutive_favorable_days': self._find_max_consecutive_favorable_days(weather_data['daily_data']),
                    'recommendation': self._generate_weather_recommendation(risk_level, favorable_days, total_days)
                }
        
        except Exception as e:
            print(f"ERREUR lors du traitement des données météo: {str(e)}")
        
        return weather_data
    
    def _find_max_consecutive_favorable_days(self, daily_data):
        """
        Trouve le nombre maximum de jours consécutifs favorables à l'anthracnose.
        
        Args:
            daily_data: Liste des données quotidiennes
            
        Returns:
            Nombre maximum de jours consécutifs favorables
        """
        max_consecutive = current_streak = 0
        
        for day in daily_data:
            if day['anthracnose_favorable']:
                current_streak += 1
                max_consecutive = max(max_consecutive, current_streak)
            else:
                current_streak = 0
                
        return max_consecutive
    
    def _generate_weather_recommendation(self, risk_level, favorable_days, total_days):
        """
        Génère une recommandation basée sur les conditions météorologiques.
        
        Args:
            risk_level: Niveau de risque ('FAIBLE', 'MOYEN', 'ÉLEVÉ')
            favorable_days: Nombre de jours favorables à l'anthracnose
            total_days: Nombre total de jours analysés
            
        Returns:
            Texte de recommandation
        """
        if risk_level == 'ÉLEVÉ':
            return (f"ALERTE MÉTÉO: Les conditions récentes ont été très favorables à l'anthracnose "
                   f"pendant {favorable_days} jours sur {total_days}. Inspectez régulièrement vos arbres "
                   f"et envisagez un traitement préventif. L'humidité élevée combinée aux températures "
                   f"favorables (22-32°C) crée un environnement optimal pour le développement du champignon.")
        
        elif risk_level == 'MOYEN':
            return (f"VIGILANCE: Les conditions météorologiques ont été moyennement favorables à l'anthracnose "
                   f"pendant {favorable_days} jours sur {total_days}. Surveillez l'apparition de taches noires "
                   f"sur les feuilles et les jeunes pousses. Assurez une bonne aération des arbres pour réduire "
                   f"l'humidité ambiante.")
        
        else:  # FAIBLE
            return (f"RISQUE MÉTÉO FAIBLE: Les conditions récentes n'ont été favorables à l'anthracnose que "
                   f"pendant {favorable_days} jours sur {total_days}. Continuez les pratiques agricoles "
                   f"habituelles et la surveillance de routine.")
    
    def generate_weather_risk_chart(self, weather_data, output_path=None):
        """
        Génère un graphique montrant l'évolution des conditions favorables à l'anthracnose.
        
        Args:
            weather_data: Données météo au format retourné par get_nasa_power_data
            output_path: Chemin pour sauvegarder l'image (optionnel)
            
        Returns:
            BytesIO contenant l'image si output_path est None, sinon le chemin de l'image
        """
        try:
            if not weather_data or 'daily' not in weather_data or not weather_data['daily']:
                print("ERREUR: Données météo invalides pour générer le graphique")
                return None
            
            # Créer un dataframe à partir des données quotidiennes
            df = pd.DataFrame(weather_data['daily'])
            df['date'] = pd.to_datetime(df['date'])
            
            # Créer la figure
            plt.figure(figsize=(12, 8))
            
            # Premier sous-graphique: Température et humidité
            ax1 = plt.subplot(2, 1, 1)
            ax1.plot(df['date'], df['temp_avg'], 'r-', label='Température moyenne (°C)')
            ax1.set_ylabel('Température (°C)', color='r')
            ax1.tick_params(axis='y', labelcolor='r')
            ax1.set_ylim(min(df['temp_min']) - 5, max(df['temp_max']) + 5)
            
            # Ajouter les zones de température favorable à l'anthracnose (22-32°C)
            ax1.axhspan(22, 32, color='r', alpha=0.2, label='Zone favorable à l\'anthracnose (22-32°C)')
            
            # Créer un axe secondaire pour l'humidité
            ax2 = ax1.twinx()
            ax2.plot(df['date'], df['humidity_pct'], 'b-', label='Humidité (%)')
            ax2.set_ylabel('Humidité (%)', color='b')
            ax2.tick_params(axis='y', labelcolor='b')
            ax2.set_ylim(0, 100)
            
            # Ajouter la zone d'humidité favorable à l'anthracnose (>90%)
            ax2.axhspan(90, 100, color='b', alpha=0.2, label='Zone favorable à l\'anthracnose (>90%)')
            
            # Ajouter la légende
            lines1, labels1 = ax1.get_legend_handles_labels()
            lines2, labels2 = ax2.get_legend_handles_labels()
            ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left')
            
            # Deuxième sous-graphique: Précipitations et indicateur de conditions favorables
            ax3 = plt.subplot(2, 1, 2, sharex=ax1)
            ax3.bar(df['date'], df['precipitation_mm'], color='skyblue', label='Précipitations (mm)')
            ax3.set_ylabel('Précipitations (mm)')
            ax3.set_ylim(0, max(df['precipitation_mm']) * 1.2 if max(df['precipitation_mm']) > 0 else 10)
            
            # Créer un axe secondaire pour l'indicateur de conditions favorables
            ax4 = ax3.twinx()
            # Convertir les booléens en 0 et 1 pour l'affichage
            favorable_indicator = [1 if x else 0 for x in df['anthracnose_favorable']]
            ax4.plot(df['date'], favorable_indicator, 'g-', linewidth=2, label='Conditions favorables à l\'anthracnose')
            ax4.set_ylabel('Conditions favorables', color='g')
            ax4.tick_params(axis='y', labelcolor='g')
            ax4.set_ylim(-0.1, 1.1)
            ax4.set_yticks([0, 1])
            ax4.set_yticklabels(['Non', 'Oui'])
            
            # Ajouter la légende
            lines3, labels3 = ax3.get_legend_handles_labels()
            lines4, labels4 = ax4.get_legend_handles_labels()
            ax3.legend(lines3 + lines4, labels3 + labels4, loc='upper left')
            
            # Ajouter le titre
            risk_level = weather_data['anthracnose_risk']['risk_level'] if 'anthracnose_risk' in weather_data else 'INCONNU'
            risk_pct = weather_data['anthracnose_risk']['risk_percentage'] if 'anthracnose_risk' in weather_data else 0
            plt.suptitle(f"Analyse du risque d'anthracnose basée sur les conditions météorologiques\n"
                         f"Niveau de risque: {risk_level} ({risk_pct:.1f}%)", 
                         fontsize=14)
            
            # Ajuster la mise en page
            plt.tight_layout(rect=[0, 0, 1, 0.95])
            
            # Enregistrer ou retourner l'image
            if output_path:
                plt.savefig(output_path, dpi=100)
                plt.close()
                return output_path
            else:
                img_data = BytesIO()
                plt.savefig(img_data, format='png', dpi=100)
                plt.close()
                img_data.seek(0)
                return img_data
                
        except Exception as e:
            print(f"ERREUR lors de la génération du graphique météo: {str(e)}")
            return None
