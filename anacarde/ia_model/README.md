# Modèle d'IA pour la détection de l'anthracnose sur l'anacardier

Ce dossier contient l'implémentation du modèle de détection de l'anthracnose basé sur des images de feuilles d'anacardier, comme décrit dans la phase 3 du projet.

## Structure du dossier

```
ia_model/
├── data/
│   ├── raw/             # Données brutes des jeux de données (Mendeley, Kaggle, etc.)
│   └── processed/       # Données prétraitées et augmentées
├── models/
│   ├── cnn_model.py     # Implémentation du modèle CNN pour la détection
│   └── model_optimize.py # Optimisation du modèle pour déploiement
├── utils/
│   ├── data_prep.py     # Prétraitement et augmentation des données
│   └── evaluation.py    # Évaluation des performances du modèle
└── train.py             # Script d'entraînement du modèle
```

## Jeux de données utilisés

- Mendeley "Crop pest and disease" (cashew): https://data.mendeley.com/datasets/bwh3zbpkpv/1
- Kaggle "Cashew Disease Identification (CADI-AI)": https://www.kaggle.com/datasets/karaagroaiprojects/cadi-ai
- Cashew Leaf Dataset (~10 000 images): https://www.kaggle.com/datasets/gunarakulangr/cashew-leaves-dataset-anacardium-occidentale
- Jayaprakash et al. (2023) dataset: https://arxiv.org/pdf/2304.08766

## Fonctionnalités

1. **Prétraitement des données d'images**
   - Nettoyage et normalisation des images
   - Augmentation des données (rotations, zoom, etc.)
   - Split train/validation/test

2. **Modèle CNN pour les images de feuilles**
   - Architecture légère (MobileNetV2/V3 ou EfficientNet-B0)
   - Transfer learning à partir des poids ImageNet
   - Fine-tuning sur les images d'anacardier (sain vs anthracnose)

3. **Optimisation pour déploiement mobile/web**
   - Compression du modèle (quantization, pruning)
   - Export en format TensorFlow Lite ou ONNX
   - Module d'inférence optimisé
