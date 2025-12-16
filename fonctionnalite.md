# Fonctionnalités de l'Application de Surveillance des Plantations d'Anacardier

Ce document présente l'ensemble des fonctionnalités de l'application de surveillance des plantations d'anacardier, une solution conçue pour aider les producteurs et administrateurs à surveiller et gérer efficacement leurs parcelles, avec un accent particulier sur la détection précoce et la gestion de l'anthracnose.

## 1. Système d'Authentification et Gestion des Utilisateurs

### Connexion sécurisée
L'application propose un système d'authentification multi-niveaux permettant de distinguer les administrateurs des producteurs (utilisateurs standard). Les mots de passe sont hachés et stockés de manière sécurisée dans la base de données.
> **Pourquoi ?** La sécurité des données agricoles est primordiale. Les producteurs ont besoin d'un accès privé à leurs propres données de parcelles sans que d'autres n'y aient accès, tandis que les administrateurs doivent pouvoir superviser l'ensemble des producteurs.

### Interface administrateur
Les administrateurs ont accès à une interface dédiée leur permettant de :
- Ajouter de nouveaux producteurs (création de comptes)
- Modifier les informations des producteurs existants
- Supprimer des producteurs du système
- Consulter le tableau de bord de n'importe quel producteur
> **Pourquoi ?** Les coopératives et organisations agricoles ont besoin d'une vue d'ensemble de tous leurs producteurs pour coordonner les actions de prévention et formation à l'échelle régionale.

### Gestion des profils
Chaque producteur dispose d'un profil individuel contenant ses informations personnelles (nom, email, etc.) et la liste de ses parcelles. Les utilisateurs peuvent mettre à jour leurs informations et gérer leurs propres données.
> **Pourquoi ?** Les coordonnées à jour sont essentielles pour communiquer rapidement des alertes critiques concernant les maladies ou pour le support technique.

## 2. Gestion des Parcelles

### Création de parcelles
L'application permet de délimiter précisément les parcelles d'anacardier sur une carte interactive. Les utilisateurs peuvent :
- Dessiner le contour de leur parcelle directement sur une carte
- Nommer et décrire chaque parcelle
- Visualiser automatiquement la superficie calculée en hectares
> **Pourquoi ?** Pour pouvoir surveiller une plantation, il est d'abord nécessaire de définir précisément ses contours géographiques. Cela permet au système de cibler exactement la zone à analyser, excluant les zones environnantes qui pourraient fausser les résultats.

### Visualisation cartographique
L'ensemble des parcelles sont visualisables sur une carte interactive qui :
- Affiche les limites précises de chaque parcelle
- Permet de voir des informations de base (nom, superficie)
- Facilite la navigation entre différentes parcelles
> **Pourquoi ?** Les producteurs ont besoin de contextualiser leurs parcelles dans l'environnement (proximité de l'eau, des routes, d'autres cultures) et de comprendre visuellement la distribution des problèmes lorsqu'ils apparaissent dans certaines zones spécifiques.

### Gestion des parcelles existantes
Les utilisateurs et administrateurs peuvent :
- Consulter la liste complète des parcelles
- Sélectionner une parcelle spécifique pour analyse
- Visualiser l'historique des analyses pour chaque parcelle
> **Pourquoi ?** Les plantations évoluent avec le temps (expansion, division, vente partielle), nécessitant des mises à jour de leurs limites pour maintenir la précision des analyses.

## 3. Analyse Satellite des Parcelles

### Acquisition d'images satellites
L'application utilise Google Earth Engine pour obtenir des images satellites récentes (Sentinel-2) des parcelles, permettant :
- L'obtention d'images haute résolution des parcelles
- Le filtrage automatique pour minimiser la couverture nuageuse
- Le traitement des images pour en extraire des informations pertinentes
> **Pourquoi ?** L'acquisition manuelle d'images serait prohibitive en coût et impraticable pour les producteurs. L'automatisation permet d'obtenir régulièrement des données actualisées sans intervention humaine. Ces images fournissent une vue objective et complète de grandes surfaces, impossibles à surveiller manuellement.

### Calcul d'indices de végétation
Pour chaque parcelle analysée, l'application calcule automatiquement :
- L'indice NDVI (Normalized Difference Vegetation Index) qui reflète la vigueur de la végétation
- L'indice NDWI (Normalized Difference Water Index) qui mesure la teneur en eau des plantes
- Des statistiques détaillées (valeurs moyennes, minimales, maximales) pour l'ensemble de la parcelle
> **Pourquoi ?** Ces indices transforment les données brutes en indicateurs pertinents :
> - **NDVI (Normalized Difference Vegetation Index)** : Mesure la vigueur de la végétation, c'est-à-dire l'activité photosynthétique et la densité du feuillage. Une valeur élevée (proche de 1) indique une végétation dense et en bonne santé, tandis qu'une valeur faible signale une végétation clairsemée ou stressée.
> - **NDWI (Normalized Difference Water Index)** : Évalue la teneur en eau des plantes, reflétant l'hydratation des tissus végétaux et non l'humidité du sol. Un indice faible peut révéler un stress hydrique avant même que des symptômes visuels n'apparaissent.
>
> Ces indices permettent de détecter des problèmes invisibles à l'œil nu et bien avant qu'ils ne deviennent critiques et irréversibles.

### Visualisation des résultats d'analyse
Les résultats sont présentés visuellement sous forme de :
- Cartes colorées montrant la distribution spatiale des indices NDVI et NDWI
- Graphiques et jauges présentant les différentes métriques de santé des plants
> **Pourquoi ?** La visualisation par code couleur des indices sur l'image permet d'identifier immédiatement les zones problématiques et leur répartition spatiale, facilitant l'organisation des interventions ciblées sur le terrain.

## 4. Analyse Temporelle et Détection de l'Anthracnose

### Suivi temporel des parcelles
Cette fonctionnalité avancée permet de :
- Récupérer et analyser des images satellites sur une période définie (idéalement 45 jours)
- Comparer l'évolution des indices NDVI et NDWI dans le temps
- Détecter les tendances négatives pouvant indiquer un début d'anthracnose

### Système de scoring multi-factoriel
L'application intègre un algorithme complexe qui combine plusieurs facteurs pour évaluer le risque d'anthracnose :
- Évolution de l'état végétatif (NDVI) dans le temps
- Variation de la teneur en eau (NDWI)
- Données météorologiques favorables au développement de l'anthracnose
- Corrélation entre les différents indices pour une détection plus fiable

### Alertes et recommandations
En fonction des résultats de l'analyse temporelle, l'application fournit :
- Une évaluation du risque d'anthracnose sur une échelle de trois niveaux (FAIBLE, MOYEN, ÉLEVÉ)
- Des recommandations personnalisées basées sur l'état spécifique de la parcelle
- Des suggestions d'actions préventives ou correctives à entreprendre

## 5. Tableau de Bord Analytique

### Indicateurs de performance des parcelles
Le tableau de bord principal présente un ensemble d'indicateurs clés pour chaque parcelle :
- Croissance estimée (pourcentage calculé à partir des indices de végétation)
- Santé globale (score combinant plusieurs facteurs biologiques)
- Risque d'anthracnose (pourcentage et niveau de risque)

### Visualisation graphique des données
L'application propose une visualisation riche des données via :
- Des graphiques temporels montrant l'évolution des indices
- Des jauges pour les indicateurs principaux
- Des cartes de chaleur pour visualiser la distribution spatiale des problèmes

### Analyse de l'état de santé
Pour chaque parcelle, un texte descriptif précis est généré, indiquant :
- La qualité de la végétation (basée sur le NDVI)
- Le niveau de stress hydrique (basé sur le NDWI)
- Une évaluation globale de l'état de la parcelle

## 6. Interface Multi-onglets

### Organisation des fonctionnalités
L'interface utilisateur est organisée en onglets thématiques permettant d'accéder facilement à :
- L'analyse standard (vue principale des parcelles)
- L'analyse temporelle (suivi de l'évolution et détection de l'anthracnose)
- Les données météorologiques
- Les informations détaillées sur la végétation

### Navigation intuitive
L'application propose :
- Une barre de navigation claire
- Des transitions fluides entre les différentes fonctionnalités
- Une adaptation automatique aux différentes tailles d'écran

## 7. Intégration des Données Météorologiques

### Récupération des données météo
L'application intègre des données météorologiques pour chaque parcelle, issues de :
- Services météorologiques spécialisés (NASA POWER)
- Données historiques pour établir des tendances
- Prévisions pour anticiper les risques

### Analyse des conditions favorables à l'anthracnose
Le système identifie automatiquement :
- Les périodes où les conditions sont favorables au développement de l'anthracnose
- Le nombre de jours à risque dans la période analysée
- La corrélation entre conditions météo et signes visuels d'infection

## 8. Partage et Exportation des Données

### Rapports personnalisés
Les utilisateurs peuvent générer des rapports d'analyse contenant :
- Un résumé des indicateurs clés de la parcelle
- Des graphiques et visualisations pertinentes
- Des recommandations spécifiques pour améliorer la gestion

### Stockage des analyses
Chaque analyse est automatiquement sauvegardée et accessible ultérieurement, permettant :
- De consulter l'historique des analyses d'une parcelle
- De comparer l'évolution de l'état de santé dans le temps
- D'évaluer l'efficacité des interventions précédentes

## 9. Documentation et Support

### Aide contextuelle
L'interface intègre des éléments d'aide permettant aux utilisateurs de comprendre :
- La signification des différents indicateurs
- L'interprétation des résultats d'analyse
- Les meilleures pratiques pour la gestion de l'anthracnose

### Documentation technique
Des ressources techniques sont disponibles pour expliquer :
- Les méthodes de calcul des indices de végétation
- Les critères utilisés pour l'évaluation des risques
- Les bases scientifiques derrière les recommandations

## Conclusion

Cette application offre une solution complète pour la surveillance et la gestion des plantations d'anacardier, avec un accent particulier sur la détection précoce de l'anthracnose. En combinant l'imagerie satellite, l'analyse temporelle, les données météorologiques et un système avancé de scoring multi-factoriel, elle permet aux producteurs d'optimiser leurs interventions et d'améliorer la santé et la productivité de leurs parcelles.
