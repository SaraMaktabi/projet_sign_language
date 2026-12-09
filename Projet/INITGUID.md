Check your Python version:

```powershell
python --version
```



## Create and activate a virtual environment

Create it at the root of the repo:

```powershell
python -m venv .venv
```

Activate it:

- **Windows (PowerShell):** `.venv\Scripts\Activate.ps1`
- **Windows (CMD):** `.venv\Scripts\activate.bat`
- **Mac/Linux:** `source .venv/bin/activate`

You should see `(.venv)` at the start of your prompt.
If PowerShell blocks the activation, run once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Install the dependencies

```powershell
cd Projet
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install mediapipe python-multipart streamlit
python -c "import mediapipe as mp; print(mp.__version__)"
```

Installing TensorFlow can take a few minutes.

##  Verify the installation

```powershell
python -c "import tensorflow as tf, pandas, numpy, sklearn, cv2; print('TF', tf.__version__); print('OK')"
```

You should see `OK`. TensorFlow warnings (oneDNN, CPU) are normal.

## Entraîner et lancer le SVM

Depuis la racine du dépôt, utilise l'environnement Python du projet.

```powershell
cd Projet
..\.venv\Scripts\python.exe -m scripts.train_landmarks
..\.venv\Scripts\python.exe -m uvicorn api.main:app
```

Le script lit les photos classées sous `data/real/<personne>/<lettre>/` et
sauvegarde le normaliseur et le SVM dans `models/landmarks_svm.joblib`.
Redémarre l'API après avoir réentraîné le modèle pour qu'elle recharge le fichier.

Dans `http://127.0.0.1:8000/docs`, utilise `POST /predict/landmarks` et envoie
une photo dans le champ `file`. La route renvoie la lettre ou le message
« Aucune main détectée ». Pour utiliser le CNN, appelle `POST /predict`.

## Lancer l’interface Streamlit

Avec l'API en cours d'exécution, ouvre un second terminal dans `Projet`.

```powershell
..\.venv\Scripts\python.exe -m streamlit run app\app.py
```

Ouvre `http://localhost:8501` et choisis **Importer une photo** ou **Caméra du PC**.
Pour la caméra, autorise l’accès dans ton navigateur, puis prends ta photo.
En mode **Exercice**, fais la lettre demandée et clique sur **Vérifier mon geste**.
Une réponse correcte donne un point par lettre proposée. Clique sur **Lettre suivante**
pour démarrer un nouvel exercice.

Si les ports 8000 et 8501 sont occupés, lance l’API avec
`--host 127.0.0.1 --port 8011`, puis démarre l’interface dans le second terminal.

```powershell
$env:SIGN_LETTER_API_URL = "http://127.0.0.1:8011"
..\.venv\Scripts\python.exe -m streamlit run app\app.py --server.port 8502
```

Dans ce cas, ouvre `http://127.0.0.1:8502`.
