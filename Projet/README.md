# Sign Letter

Application d'apprentissage de l'alphabet manuel ASL. L'apprenant forme une lettre devant sa webcam
ou envoie une photo ; l'application reconnaît les **24 lettres statiques** (A à Y, sans J ni Z) et
un assistant répond à ses questions à partir de fiches de cours.

Modèle de l'application : points de la main (MediaPipe) + SVM, **81,95 %** sur des personnes jamais
vues. Pourquoi ce modèle et pas un CNN : [`docs/adr/001-modele-de-reconnaissance.md`](docs/adr/001-modele-de-reconnaissance.md).

Équipe : Malak Zahid, Sara Maktabi, Badreddine Iksi, Mouad Raji.

## Prérequis
- Python **3.13** (vérifié avec 3.13.12) ;
- Node.js **22.12 ou plus récent** (vérifié avec 24.15), seulement pour compiler l'interface ;
- facultatif : [Ollama](https://ollama.com) pour les réponses rédigées de l'assistant. Sans Ollama,
  l'assistant affiche directement les fiches.

Toutes les commandes se lancent depuis ce dossier (`Projet/`), sous Windows PowerShell.

> **Chemin court obligatoire sous Windows.** TensorFlow installe des fichiers dont le chemin dépasse
> 180 caractères dans `.venv`. Si le dossier `Projet` est trop profond, l'installation échoue
> (« No such file or directory … Long Path support »). Extrayez le zip près de la racine,
> par exemple `C:\SignLetter\Projet`, ou activez les chemins longs de Windows.

## 1. Installer

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install mediapipe==1.2.3 python-multipart==0.0.34

cd app
npm.cmd ci
npm.cmd run build
cd ..
```

Autre possibilité : installer seulement ce qu'il faut à l'application et aux tests, sans Jupyter, avec
`python -m pip install -e ".[dev]"` (paquet décrit dans `pyproject.toml`) à la place des deux lignes `pip install`.

TensorFlow prend plusieurs minutes à s'installer. Si PowerShell bloque l'activation :
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## 2. Les données

| Fichier | Livré | Rôle |
|---|---|---|
| `models/landmarks_svm.joblib` | oui | SVM de l'application |
| `data/hand_landmarker.task` | oui | modèle MediaPipe de détection des 21 points |
| `data/cnn_final.keras` | oui | CNN de comparaison (`POST /predict`) |
| `data/idx_to_letter.json` | oui | numéro de classe → lettre |
| `data/real/<personne>/<lettre>/*.jpg` | **non** | 277 photos de l'équipe (données personnelles) |
| `data/sign_mnist_train.csv`, `data/sign_mnist_test.csv` | **non** | Sign Language MNIST, pour les notebooks |

Les modèles livrés suffisent pour lancer l'application et les tests : il n'y a rien à générer.
Pour réentraîner, placez vos propres photos dans `data/real/<personne>/<lettre>/`
(une personne par dossier, lettres en majuscules). Pour les notebooks, téléchargez Sign Language MNIST
sur Kaggle et mettez les deux CSV dans `data/`.

## 3. Entraîner (facultatif)

```powershell
python -m scripts.train_landmarks
```

Il faut `data/real/` avec au moins une photo par lettre. Le script écrit `models/landmarks_svm.joblib`,
le recharge et vérifie qu'il donne les mêmes prédictions. Redémarrez l'API ensuite.
Les CNN se réentraînent avec `notebooks/02` à `03b`.

### Suivre les entraînements et les photos (MLflow et DVC)

```powershell
python -m pip install -e ".[dev,suivi]"
dvc remote add --local -d prive <dossier privé de l'équipe>   # une seule fois par poste
dvc pull                                                      # récupérer les 277 photos
dvc repro                                                     # entraîner puis évaluer, si quelque chose a changé
mlflow ui --backend-store-uri sqlite:///mlflow.db             # http://127.0.0.1:5000
```

- **DVC** : Git ne garde que l'empreinte des photos (`data/real.dvc`). Les photos sont dans un dossier privé,
  jamais sur GitHub. `dvc.yaml` relie photos → modèle → évaluation et `dvc.lock` note les versions utilisées.
- **MLflow** : `scripts/suivi_mlflow.py` enregistre la baseline, le CNN (score recopié du notebook 04), le SVM livré
  et deux autres valeurs de `C`, avec l'empreinte des photos. Le modèle livré est `sign-letter-svm`, alias `livre`.
- `metrics.json` contient les résultats du modèle livré. `mlflow.db` et `mlartifacts/` restent sur le poste.
- Après un ajout de photos : `dvc add data/real`, `dvc repro`, `dvc push`, puis commit.

## 4. Lancer

```powershell
python -m uvicorn api.main:app --port 8000
```

- Application : http://127.0.0.1:8000 (**Learn & Practice**, **Spell**, **Progress**, assistant en bulle).
- Documentation de l'API : http://127.0.0.1:8000/docs (chaque route, ses entrées, ses réponses et ses
  codes d'erreur).

Assistant avec Ollama (facultatif) :

```powershell
ollama pull qwen2.5:1.5b
ollama pull qwen3-embedding:0.6b
```

Pour changer de modèle : `Copy-Item .env.example .env`, modifier `.env`, puis redémarrer l'API.

Ollama doit tourner sur `http://127.0.0.1:11434` (ou à l'adresse `SIGN_LETTER_OLLAMA_URL`) avant le
démarrage de l'API.

## 5. Lancer avec Docker

Il faut Docker Desktop, sans Python ni Node.js. `models/landmarks_svm.joblib` doit être présent
(voir la section 3 pour le régénérer).

```powershell
docker compose up --build -d     # construire et démarrer
docker compose logs -f           # suivre les journaux
docker compose down              # arrêter (les comptes sont conservés)
```

- Application : http://localhost:8000. Pour un autre port : `$env:SIGN_LETTER_PORT = "8001"` avant `up`.
- Utiliser `localhost`, pas l'adresse IP : le navigateur n'autorise la webcam que sur `localhost` ou en HTTPS.
- Les comptes sont dans le volume `accounts`. `docker compose down -v` les efface.
- Les photos de `data/real/` et la base locale des comptes n'entrent pas dans l'image (`.dockerignore`).
- Ollama n'est pas utilisé avec Docker : l'assistant affiche directement les fiches.

## 6. Tester

```powershell
python -m pytest
```

Résultat attendu sans `data/real/` : **118 passed, 1 skipped**. Le test sauté est l'évaluation LOPO
sur les photos réelles (environ 1 minute quand `data/real/` est présent).
Tests rapides seulement : `python -m pytest -m "not slow"`.

## Intégration continue

`.github/workflows/sign-letter.yml` se lance à chaque push ou pull request qui touche `Projet/` : ruff, tests,
compilation de l'interface, puis construction et démarrage de l'image Docker. Un tag `sign-letter-v*`
publie en plus l'image sur `ghcr.io`.

## Documentation

| Document | Contenu |
|---|---|
| [`docs/fiche-modele.md`](docs/fiche-modele.md) | usage prévu, données, mesures face à la baseline, seuils, limites |
| [`docs/adr/`](docs/adr/) | une décision par fichier, avec ses options et ses chiffres |
| http://127.0.0.1:8000/docs | documentation de l'API générée par FastAPI |
| `docs/Rapport_Sign_Letter.pdf` | rapport final |
| [`INITGUID.md`](INITGUID.md) | guide détaillé : mode développement du front, corpus de l'assistant |

Décisions : [001 modèle](docs/adr/001-modele-de-reconnaissance.md) ·
[002 seuils](docs/adr/002-seuils.md) · [003 API](docs/adr/003-api-et-codes-d-erreur.md) ·
[004 comptes](docs/adr/004-comptes-et-securite.md) · [005 interface](docs/adr/005-interface-react.md) ·
[006 assistant](docs/adr/006-assistant-rag.md)

## Structure

```
api/        FastAPI : reconnaissance, assistant, comptes
src/        prétraitement, descripteur, modèles, assistant
scripts/    entraînement du SVM, mesure des seuils
app/        interface React (Vite)
corpus/     fiches de l'assistant
data/       modèles et données (photos réelles non livrées)
models/     SVM entraîné
notebooks/  exploration, CNN, tests réels, LOPO
tests/      tests pytest
docs/       ADR, fiche du modèle, rapport
```
