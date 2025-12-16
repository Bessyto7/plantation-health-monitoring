# Système d'Analyse Temporelle pour la Détection du CSSV

Ce système implémente une approche avancée d'analyse temporelle des indices de végétation (NDVI, NDWI) pour la détection précoce du virus du Swollen Shoot (CSSV) dans les parcelles de cacao.

## Caractéristiques principales

- **Analyse temporelle multi-fenêtres** : Détection des patterns caractéristiques du CSSV sur deux fenêtres temporelles complémentaires :
  - Fenêtre courte (7-14 jours) : Détection des changements récents et rapides
  - Fenêtre de référence (30-60 jours) : Identification des tendances de fond

- **Filtrage contextuel** : Distinction entre les changements dus au CSSV et d'autres facteurs (sécheresse, saison de récolte) grâce à l'analyse des variables environnementales.

- **Communication prudente** : Utilisation délibérée de la terminologie "présence suspectée" plutôt que "diagnostic confirmé" pour reconnaître les limites du diagnostic à distance.

- **Visualisations adaptées** : Génération de rapports clairs pour les agriculteurs, avec des explications accessibles et des recommandations adaptées.

## Composants du système

Le système comporte trois modules principaux :

1. **cssv_temporal_analyzer.py** - Le cœur analytique du système
   - Analyse les indices NDVI/NDWI sur différentes fenêtres temporelles
   - Détecte les patterns caractéristiques du CSSV
   - Calcule un score de risque composite (0-100)

2. **cssv_result_visualizer.py** - Générateur de visualisations
   - Graphiques d'évolution temporelle du NDVI/NDWI
   - Rapports détaillés et simplifiés
   - Cartes de risque (vert/orange/rouge)

3. **cssv_integration.py** - Connecteur à l'application Flask
   - API pour l'intégration dans l'interface utilisateur
   - Stockage des résultats dans la base de données PostgreSQL

## Configuration pour les images récentes

Le système est optimisé pour utiliser des images très récentes, avec une période d'acquisition configurée à 5 jours (au lieu des 30 jours standards). Cela permet :

- Une détection plus rapide des premiers signes du CSSV
- Un suivi de l'évolution des parcelles à intervalles courts (3-5 jours)
- Une meilleure capacité à distinguer les changements subtils dans les indices de végétation

## Utilisation

### Lancer une démonstration complète

```bash
python demo_cssv_system.py
```

Cette commande exécute une démo complète incluant :
1. Génération des visualisations de démonstration
2. Simulation d'analyse d'une parcelle
3. Affichage des rapports agriculteur
4. Lancement de l'application Flask

### Générer uniquement les visualisations

```bash
python demo_cssv_system.py --visualizations-only
```

### Lancer uniquement l'application

```bash
python demo_cssv_system.py --app-only
```

## Intégration à l'application existante

Le système est déjà intégré à l'application Flask existante via le script `initialize_cssv_detection.py`. Cette intégration remplace l'ancien détecteur CSSV par notre système d'analyse temporelle plus avancé.

## Interprétation des résultats

Le système classifie les parcelles en trois niveaux de risque :

- **Vert - Parcelle probablement saine** : Aucun signe suspect de CSSV détecté
- **Orange - À surveiller** : Signes potentiels de CSSV, une surveillance accrue est recommandée
- **Rouge - Présence de CSSV suspectée** : Patterns caractéristiques du CSSV détectés, inspection sur le terrain recommandée

## Personnalisation

Pour ajuster les paramètres du système selon vos besoins spécifiques :

- Modifier les seuils de détection dans `cssv_temporal_analyzer.py`
- Ajuster les périodes d'analyse (périodes courte et longue)
- Personnaliser les recommandations dans `cssv_result_visualizer.py`
