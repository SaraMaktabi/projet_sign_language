# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** 5IADA G2 (à confirmer) · **Membres :** Iksi Badreddine (autres membres à compléter) · **Date :** 01/12/2026 18:15

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml` (le dossier du TP dans notre dépôt est `TP7/`).

Dernière ligne de `python -m pytest` après la mise en place :

50 tests validés lors de la CI réussie ; ligne exacte et durée à relever.

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
name: ci
on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:
defaults:
  run:
    working-directory: TP7
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP7/requirements.txt
      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: pytest -q
      - uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            TP7/models/
            TP7/data/sensors.csv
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
| lien du run (onglet Actions) | [Run en échec sur main](https://github.com/IksiBadreddine/AppAI_CI-CD/actions/runs/46698097587) ; PR non confirmée |
| durée | À relever |
| étape en échec | `pytest -q` |
| étapes et job « skipped » | Upload de l'artifact et job image |
| tests en échec (journal de l'étape rouge) | 4 échecs, 46 réussites ; arguments de `log_prediction()` dans le mauvais ordre |

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Aucun nouveau workflow correspondant n'est détecté : GitHub Actions recherche les workflows dans `.github/workflows/` à la racine du dépôt.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Pour éviter d'introduire des erreurs et des régressions dans la branche principale avant correction et validation des tests.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

À récupérer avec `docker compose logs --tail=3 api`.

Réponse de `GET /stats` après vos essais :

À récupérer avec `curl http://localhost:8000/stats`.

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `uv run simulate.py --key changez-moi` | temperature_c 0.02 ; vibration_mm_s 0.06 ; load_pct 0.02 ; runtime_hours 0.12. Pas de dérive. | 0 (selon le code) |
| puis plus chauds | `uv run simulate.py --key changez-moi --hotter 15` | temperature_c 0.73 : DÉRIVE ; vibration_mm_s 0.06 ; load_pct 0.02 ; runtime_hours 0.12 | 1 (selon le code) |

Sorties réellement obtenues (seed par défaut 1, et non 2) :

```
50 relevés envoyés à http://localhost:8000 : 10 alertes
50 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.02   ok
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Pas de dérive.
```

```
50 relevés envoyés à http://localhost:8000 : 16 alertes
100 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.73   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Le run de la pull request après le sprint 2 : lien, durée, résultat.

[Run réussi sur main](https://github.com/IksiBadreddine/AppAI_CI-CD/actions/runs/46698950167). Durée et run de PR à confirmer.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée :

```
ghcr.io/iksibadreddine/maintai:v0.5.0
```

[Run de publication réussi](https://github.com/IksiBadreddine/AppAI_CI-CD/actions/runs/46704283695).

Sur le PC de déploiement (prénom du membre : Badreddine), sortie de `docker compose ps` :

À récupérer. Le déploiement sur Mac M4 a nécessité `platform: linux/amd64` dans Compose, car l'image publiée ne contenait pas de manifeste ARM64.

| Essai, depuis un **autre** PC | Adresse utilisée | Réponse |
|---|---|---|
| GET /health | `http://<IP>:8000/health` | Non vérifié depuis un autre PC |
| interface Streamlit | `http://<IP>:8501` | Non vérifié depuis un autre PC |
| simulate --url ... --hotter 15 | `http://<IP>:8000` | Non réalisé à distance ; simulation locale réussie |

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

À récupérer. Le test local `uv run drift.py` a détecté une dérive de température de 0.73 sur 100 relevés.

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Si le journal du déploiement ne contient que des relevés chauds, leur moyenne est davantage décalée que celle d'un journal mélangeant relevés normaux et chauds. Cette différence reste à vérifier expérimentalement.

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `ghcr.io/iksibadreddine/maintai:v0.5.0` | À vérifier | À mesurer |
| version 2 | Non réalisée | À compléter | À mesurer |
| retour arrière | Non réalisé | À compléter | À mesurer |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Docker et Compose, le fichier Compose, la configuration, l'image accessible sur GHCR et les artifacts du modèle et des données nécessaires. Le code source, un environnement Python local et les outils d'entraînement ne sont pas nécessaires au service conteneurisé. Les scripts Python locaux ont été utilisés uniquement pour nos essais.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | Local, runners CI et serveur Docker | Cluster Kubernetes | Cloud Azure et ressources de calcul associées |
| Ce qu'il faut installer ou payer | Docker, Python côté développement, MLflow, DVC ; quotas CI et stockage | Kubernetes, composants Kubeflow, calcul et stockage | Abonnement Azure, calcul, stockage et services utilisés |
| Suivi des expériences | MLflow ; DVC pour les données | Kubeflow Pipelines, métadonnées et outils intégrés ou associés | MLflow et suivi des jobs Azure ML |
| Pipeline d'entraînement planifié | Workflow Actions avec déclencheur cron à configurer | Pipelines récurrents | Jobs et pipelines planifiés |
| Mise en service du modèle | Image GHCR et Docker Compose | KServe ou autre solution de serving | Endpoints managés ou Kubernetes |
| Surveillance | Logs, /stats et script de drift | Métriques et outils de monitoring à intégrer | Monitoring des modèles et endpoints selon configuration |
| Quand ça vaut la complexité | Petit projet et équipe réduite | Nombreux pipelines et modèles sur Kubernetes | Besoin de services managés, gouvernance et montée en charge |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Notre chaîne actuelle est suffisante et simple à maintenir. Kubeflow devient intéressant avec de nombreux pipelines sur Kubernetes ; Azure ML si l'entreprise privilégie une infrastructure cloud managée et dispose du budget correspondant.

## 6. Décision : l'ADR 006

Dans `docs/adr/006-deploiement.md` : comment l'image et le modèle arrivent sur le PC de déploiement, et comment revenir en arrière. Résumez en deux phrases :

L'image versionnée est publiée sur GHCR par GitHub Actions et téléchargée via Docker Compose, tandis que le modèle et les données nécessaires sont récupérés depuis l'artifact CI et montés dans le conteneur. Le retour arrière consiste à sélectionner l'ancien tag d'image et les artifacts compatibles, puis à recréer les conteneurs (procédure proposée, ADR exact non vérifié).

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   Elle vérifie la qualité du code, l'entraînement, les tests et la construction de l'image. Elle ne garantit pas la qualité future des prédictions ni le bon fonctionnement dans tous les environnements réels.
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Pour publier des versions identifiables et maîtrisées, faciliter le déploiement et le rollback, et éviter des publications inutiles.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   Du secret `GITHUB_TOKEN` généré automatiquement par GitHub Actions, avec la permission `packages: write`.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   La surveillance du modèle, en comparant les prédictions aux valeurs réelles. Le data drift peut signaler un changement des entrées, mais ne prouve pas que les prédictions sont fausses.

## 8. Le rendu Git

- Lien de la pull request : à compléter.
- La CI est verte sur la pull request : non vérifié ; CI verte sur main et sur le tag v0.5.0.
- Le tag `tp7` existe sur GitHub : non vérifié ; le tag `v0.5.0` existe.
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? Non vérifié.

## 9. Ce qui reste flou

La publication multi-architecture ARM64/AMD64, la validation depuis un autre PC et le retour arrière avec une version compatible du modèle restent à approfondir. Le monitoring a détecté la dérive simulée, mais la dégradation réelle des performances du modèle n'a pas été mesurée.
