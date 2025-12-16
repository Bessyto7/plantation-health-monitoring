# Instructions pour décompresser le dataset dans Google Colab

Ajoutez ces lignes de code au début de votre notebook Colab, juste après la section "Configuration de l'environnement" :

```python
# Monter Google Drive
from google.colab import drive
drive.mount('/content/drive')

# Afficher les fichiers disponibles
!ls "/content/drive/MyDrive"

# Décompresser le fichier ZIP du dataset
# Remplacez 'votre_dataset.zip' par le nom exact de votre fichier ZIP
!mkdir -p "/content/drive/MyDrive/anacardier_dataset"
!unzip "/content/drive/MyDrive/votre_dataset.zip" -d "/content/drive/MyDrive/anacardier_dataset"

# Vérifier le contenu extrait
!ls -la "/content/drive/MyDrive/anacardier_dataset"
```

## Configuration des chemins de données

Une fois le dataset décompressé, assurez-vous que les chemins dans votre notebook correspondent à l'emplacement de vos données :

```python
# Définir les chemins des données
DATA_DIR = '/content/drive/MyDrive/anacardier_dataset/sample'  # Ajustez le chemin selon votre structure
TRAIN_DIR = os.path.join(DATA_DIR, 'training')
TEST_DIR = os.path.join(DATA_DIR, 'testing')
MODEL_DIR = os.path.join(DATA_DIR, 'models')

# Créer un dossier pour les modèles s'il n'existe pas
os.makedirs(MODEL_DIR, exist_ok=True)
```

## Conseils pratiques pour Colab

1. **Session Colab limitée dans le temps** : Les sessions Colab peuvent se déconnecter après quelques heures. Utilisez `Fichier > Enregistrer une copie dans Drive` régulièrement.

2. **Activer le GPU** : Pour accélérer l'entraînement, activez le GPU gratuit via `Modifier > Paramètres du notebook > Accélérateur matériel > GPU`.

3. **Télécharger les modèles entraînés** : À la fin de l'entraînement, ajoutez ce code pour télécharger automatiquement vos modèles entraînés :

```python
from google.colab import files

# Télécharger le modèle TFLite optimisé
files.download(os.path.join(MODEL_DIR, 'anthracnose_detector.tflite'))

# Télécharger le modèle Keras complet (facultatif - plus volumineux)
# !zip -r model_keras.zip {keras_model_path}
# files.download('model_keras.zip')
```
