# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Membre** Malak Zahid · 1 décembre 2026 à 18:15

---

## 1. Mise en place (dans `TP/TP7`)

Le workflow se trouve à la racine du dépôt dans `.github/workflows/ci.yml`. Le code du projet est dans `TP/TP7`.

Le starter a été reconstitué dans un dossier temporaire avant les modifications du sprint 1. Le lancement de `python -m pytest` a donné **8 échecs et 42 réussites**. Trois échecs concernent la CI et cinq concernent la surveillance.

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
# Intégration continue de MaintAI (TP7).
# GitHub ne lit ce fichier qu'à la racine du dépôt : .github/workflows/ci.yml
# À chaque push sur main et à chaque pull request : lint, entraînement, tests, image Docker.
# À chaque tag v* (v0.5.0, v0.5.1...) : l'image est en plus publiée sur ghcr.io.

name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: TP/TP7          # le projet est dans ce dossier du dépôt

jobs:
  test:
    runs-on: ubuntu-latest             # une machine Linux neuve, prêtée par GitHub
    steps:
      - uses: actions/checkout@v5      # 1. récupérer le code du commit
      - uses: actions/setup-python@v6  # 2. installer Python, comme sur nos PC
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/requirements.txt
      - run: python -m pip install -r requirements.txt
      - run: python -m pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: python -m pytest
      - uses: actions/upload-artifact@v6       # 7. le modèle produit, téléchargeable depuis la page du run
        with:
          name: maintai-modele
          path: |
            TP/TP7/models/
            TP/TP7/data/sensors.csv

  image:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | [Run CI de la pull request #1](https://github.com/MalakZd/tp7git/actions/runs/46695260588) |
| durée | 1 min 44 s |
| étape en échec | `Run python -m pytest` dans le job `test` : 5 échecs et 45 tests réussis |
| étapes et job « skipped » | `Run actions/upload-artifact@v6`, `Post Run actions/setup-python@v6` et le job `image` |
| tests en échec (journal de l'étape rouge) | Les cinq tests de `tests/test_monitoring.py` listés ci-dessous |

```text
FAILED tests/test_monitoring.py::test_each_request_is_logged_with_its_status_and_duration
FAILED tests/test_monitoring.py::test_stats_count_requests_and_server_errors
FAILED tests/test_monitoring.py::test_each_prediction_is_written_to_the_log
FAILED tests/test_monitoring.py::test_hotter_machines_drift_on_temperature_only
FAILED tests/test_monitoring.py::test_drift_command_exit_code
```

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, aucun run de ce workflow n'apparaît dans Actions. GitHub cherche les workflows dans `.github/workflows/` à la racine du dépôt.

**Pourquoi attendre avant de fusionner ?** Le run rouge montre que les vérifications automatiques ont détecté des problèmes. Dans ce run, les tests de surveillance échouent et la construction de l'image Docker est ignorée. Une fusion ferait entrer ces problèmes dans `main`.

## 3. Sprint 2 : surveiller

Trois lignes du journal de l'API :

```text
2026-12-01 18:17:30,599 INFO POST /v1/predict 200 18.0 ms
2026-12-01 18:17:30,620 INFO POST /v1/predict 200 16.5 ms
2026-12-01 18:17:30,643 INFO POST /v1/predict 200 17.1 ms
```

Réponse de `GET /stats` sur le port 8001 après les essais :

```json
{"requests":204,"errors":0,"mean_latency_ms":20.7,"by_status":{"200":204}}
```

| Relevés envoyés | Commande | Résultat de la mesure de dérive | Code de sortie |
|---|---|---|---|
| Normaux | `python -m maintai.simulate --url http://127.0.0.1:8001 --key …` | Recalcul sur les 50 premiers relevés du journal avec la même fonction de dérive. Température 0,02, vibration 0,06, charge 0,02, durée 0,12. Aucune dérive. | 0, confirmé en relançant la commande sur une copie des 50 premières lignes du journal. |
| Puis plus chauds | `python -m maintai.simulate --url http://127.0.0.1:8001 --key … --hotter 15 --seed 2` | Première mesure relevée sur 150 entrées, température **1,02**, seule variable en dérive. Contrôle ultérieur sur 200 entrées, température **1,15**, seule variable en dérive. | 1 |

Le [run après le sprint 2](https://github.com/MalakZd/tp7git/actions/runs/46697728041) a duré environ 3 min 04 s. Les 50 tests ont réussi et le job `image` a construit l'image.

## 4. Sprint 3 : publier et déployer

Le [run de publication](https://github.com/MalakZd/tp7git/actions/runs/46703602648) a publié `ghcr.io/malakzd/maintai:v0.5.0`. Le manifeste du tag est accessible avec un jeton anonyme du registre (HTTP 200).

Sur le PC de Malak, `docker compose ps` indique deux services actifs :

```text
maintai-modele-api-1  ghcr.io/malakzd/maintai:v0.5.0  Up  8000->8000/tcp
maintai-modele-ui-1   ghcr.io/malakzd/maintai:v0.5.0  Up  8501->8501/tcp
```

| Essai | Adresse du contrôle local | Réponse |
|---|---|---|
| GET /health | `http://127.0.0.1:8000/health` | `{"status":"ok","model_loaded":true}` |
| Version de l'API | `http://127.0.0.1:8000/openapi.json` | `0.5.0` |
| Streamlit | `http://127.0.0.1:8501` | HTTP 200 |
| Simulation chaude | `http://127.0.0.1:8000` | 50 relevés acceptés, 16 alertes |

Contrôle depuis un autre PC encore à faire sur le même réseau Wi-Fi.

Sortie de la détection de dérive dans le conteneur déployé :

```text
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  1.48   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Code de sortie 1. Ici, le journal ne contenait que les 50 relevés chauds. Au sprint 2, les relevés normaux sont restés dans le journal et ont rapproché la moyenne cumulée de la température de référence.

| Étape | Valeur de MAINTAI_IMAGE | Version de l'API | Durée |
|---|---|---|---|
| Version 1 | `ghcr.io/malakzd/maintai:v0.5.0` | 0.5.0 | Durée du premier démarrage non relevée |
| Version 2 | `ghcr.io/malakzd/maintai:v0.5.1` | 0.5.1 | 145,6 s (téléchargement compris) |
| Retour arrière | `ghcr.io/malakzd/maintai:v0.5.0` | 0.5.0 | 13 s |

Le PC de déploiement a besoin de Docker et de Compose, d'un accès au registre, de `compose.yaml`, de son `.env` local et des dossiers `models/` et `data/` extraits de l'artefact. Python et les dépendances sont dans l'image. Le dépôt source et l'environnement de développement sont inutiles pour démarrer les services.

Le [run de publication de v0.5.1](https://github.com/MalakZd/tp7git/actions/runs/46713784420) a réussi. La version et le chargement du modèle ont été vérifiés après les deux démarrages. La version en service après le retour arrière est `0.5.0`.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Chaîne MaintAI | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | Développement local, CI GitHub, déploiement sur une machine Docker | Cluster Kubernetes | Espace de travail Azure et cibles de calcul associées |
| Installation et coûts | Python sur le poste de développement, Docker sur la cible, stockage des données DVC et quotas CI | Cluster, composants Kubeflow, stockage et administration | Abonnement Azure, calcul et stockage facturés selon l'usage |
| Suivi des expériences | MLflow suit paramètres, métriques, artefacts et versions. DVC suit les données. | Kubeflow Pipelines organise expériences, exécutions et artefacts. Katib sert à l'optimisation. | Suivi MLflow intégré à l'espace de travail et registre des modèles |
| Entraînement planifié | Le workflow actuel réagit aux PR, aux pushes sur main et aux tags. Une planification peut être ajoutée. | Exécutions récurrentes de pipelines | Planification des jobs et pipelines dans Azure ML |
| Mise en service | FastAPI dans Docker Compose, image dans GHCR | Points de terminaison KServe | Points de terminaison en ligne managés ou traitements par lots |
| Surveillance | `/health`, `/stats`, logs et script de dérive | Surveillance du cluster et du service à configurer, contrôle de dérive à intégrer | Azure Monitor pour le service et surveillance de modèle sur les données collectées |
| Quand l'utiliser | Petit projet, mise en service simple | Plusieurs équipes ou pipelines sur un cluster Kubernetes déjà exploité | Équipe utilisant Azure et ayant besoin de points de terminaison gérés et de règles communes |

Pour MaintAI aujourd'hui, je garderais la chaîne du TP. Elle suffit pour une seule API et un déploiement sur un PC. Je réévaluerais le choix quand plusieurs modèles doivent être réentraînés et déployés régulièrement, ou quand l'équipe a besoin d'un service managé avec alertes et supervision centralisées.

Sources : [Exécutions Kubeflow Pipelines](https://www.kubeflow.org/docs/components/pipelines/concepts/run/), [Composants Kubeflow](https://www.kubeflow.org/docs/components/central-dash/overview/), [MLOps Azure ML](https://learn.microsoft.com/en-us/azure/machine-learning/service/concept-model-management-and-deployment), [Surveillance de modèle Azure ML](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-monitor-model-performance?view=azureml-api-2).

## 6. Décision : l'ADR 006

La CI publie l'image Docker taguée dans GHCR, et le PC de déploiement récupère le modèle et les données depuis l'artefact du même run. Pour revenir en arrière, on remet le tag et, si les artefacts ont changé, le modèle et les données de la version précédente, puis on relance Docker Compose et on vérifie l'API. Voir [ADR 006](https://github.com/MalakZd/tp7git/blob/main/TP/TP7/docs/adr/006-deploiement.md).

## 7. Questions de compréhension

1. La CI vérifie automatiquement l'installation, le style, la génération des données, l'entraînement, les tests et la construction Docker. La qualité des prédictions réelles et l'accès depuis un autre PC doivent être contrôlés séparément.
2. Un tag `v*` identifie une version à distribuer et réutiliser pour un retour arrière. Les commits et les pull requests intermédiaires servent à valider le code.
3. GitHub fournit le jeton temporaire `secrets.GITHUB_TOKEN`. Le job demande `packages: write` pour publier.
4. La surveillance du modèle peut signaler une dérive dans les données reçues. Pour confirmer que les prédictions sont fausses, il faut mesurer leur qualité à partir des résultats réels. `/health` indique que le service répond et qu'il a chargé le modèle.

## 8. Le rendu Git

- [Pull request du TP7](https://github.com/MalakZd/tp7git/pull/1), fusionnée avec CI verte.
- [Pull request de mise à jour](https://github.com/MalakZd/tp7git/pull/2).
- Le tag [`tp7`](https://github.com/MalakZd/tp7git/tree/tp7) désigne le commit final du rendu.
- `.env`, `models/`, `logs/` et `data/*.csv` sont ignorés par Git.

## 9. Ce qui reste flou

La détection d'une dérive des entrées seule ne donne pas la précision du modèle sur les machines. Il faudrait rapprocher les prédictions des pannes effectivement observées pour la mesurer.

## 10. Ticket de sortie

1. La CI vérifie l'installation, le style, l'entraînement, les tests et la construction Docker. La qualité réelle du modèle et l'accès depuis un autre PC se vérifient séparément.
2. Les tags `v*` désignent les versions à publier et à conserver pour le déploiement ou le retour arrière.
3. `/health` confirme que l'API répond et que le modèle est chargé. Pour juger la qualité des prédictions, il faut les comparer aux pannes observées.
4. Il reste à déterminer comment collecter les pannes observées pour mesurer la qualité du modèle en production.
