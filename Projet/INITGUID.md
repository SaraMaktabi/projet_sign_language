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
python -m pip install mediapipe python-multipart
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

## Lancer l’interface React

Avec Node.js 22.12 ou plus récent et Python déjà installé, compile l’interface
depuis la racine du dépôt, puis démarre FastAPI.

```powershell
cd Projet\app
npm.cmd ci
npm.cmd run build
cd ..
..\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8011
```

Ouvre `http://127.0.0.1:8011`, puis **Learn & Practice** pour choisir une lettre.
Utilise **Upload** ou **Webcam**, puis **Check my sign**. Une bonne réponse donne
un point et **Next letter** lance l’exercice suivant.
**Spell** permet de composer un message, photo par photo ou avec la webcam en direct.

Pour modifier React pendant que FastAPI tourne sur le port 8011, ouvre un second
terminal dans `Projet/app`.

```powershell
$env:SIGN_LETTER_API_URL = "http://127.0.0.1:8011"
npm.cmd run dev
```

Le serveur de développement affiche son adresse locale dans le terminal.
