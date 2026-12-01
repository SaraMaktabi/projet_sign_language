# Compte rendu - TP7 : intégration continue, surveillance et déploiement

**Étudiante :** Sara Maktabi  
**Date :** 01/12/2026 18:18

> Les champs indiqués « à compléter sur GitHub » ou « à compléter sur le PC de déploiement » nécessitent une action externe qui ne peut pas être simulée honnêtement dans le dépôt local.

## 1. Mise en place

Le workflow actif se trouve à la racine du dépôt : `.github/workflows/ci.yml`. Le fichier placé sous `TPs/TP_7/.github/workflows/` est conservé comme copie du TP, mais GitHub ne l'exécute pas.

Dernière ligne de `python -m pytest TPs/TP_7 -q` :

```text
50 passed, 4 warnings in 22.76s
```

Le lint a également réussi :

```text
All checks passed!
```

## 2. Sprint 1 : intégration continue

Le workflow complet est disponible dans [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml). Il contient :

- le job `test`, qui installe les dépendances et le package, exécute Ruff, génère les données, entraîne le modèle, lance Pytest et dépose l'artefact `maintai-modele` ;
- le job `image`, dépendant de `test`, qui construit l'image et ne la publie sur GHCR que pour un tag `v*`.

| Question | Réponse |
|---|---|
| Lien du premier run | [Run 46692870807](https://github.com/SaraMaktabi/projet_sign_language/actions/runs/46692870807) |
| Durée | 51 secondes (16:54:22–16:55:13 UTC) |
| Étape en échec | `ruff check maintai tests ui` : huit erreurs `I001` d'organisation des imports |
| Étapes/job « skipped » | Génération des données, entraînement, Pytest, artefact et job `image` |
| Tests en échec | Pytest n'a pas démarré lors du premier run ; après correction : 50 tests réussis |

Si `ci.yml` reste dans `TPs/TP_7/.github/workflows/`, aucun workflow n'apparaît dans l'onglet Actions : GitHub ne recherche les workflows que dans `.github/workflows/` à la racine du dépôt.

Il ne faut pas fusionner une pull request rouge, car elle peut introduire du code non conforme, des tests cassés ou une image impossible à construire sur la branche principale. La CI constitue la barrière automatique avant intégration.

## 3. Sprint 2 : surveillance

Extrait réel du journal de l'API locale :

```text
2026-12-01 16:00:58,267 INFO POST /v1/predict 200 11.5 ms
2026-12-01 16:00:58,274 INFO POST /v1/predict 200 3.9 ms
2026-12-01 16:01:08,308 INFO GET /stats 200 0.8 ms
```

Réponse réelle de `GET /stats` après 100 prédictions :

```json
{"requests":100,"errors":0,"mean_latency_ms":4.9,"by_status":{"200":100}}
```

| Relevés envoyés | Commande | Résultat de `python -m maintai.drift` | Code |
|---|---|---|---:|
| 50 normaux | `python -m maintai.simulate --key tp7-demo-key --seed 1` | température 0,02 ; vibration 0,06 ; charge 0,02 ; durée 0,12 ; pas de dérive | 0 |
| puis 50 plus chauds | `python -m maintai.simulate --key tp7-demo-key --hotter 15 --seed 2` | température 0,76 : **DÉRIVE** ; autres variables : ok | 1 |

Après correction des imports, le [run 46697949719](https://github.com/SaraMaktabi/projet_sign_language/actions/runs/46697949719) a réussi en 2 min 45 s. Les jobs `test` et `image` sont verts ; la publication est normalement ignorée sur ce push de `main`, qui n'est pas un tag de version.

## 4. Sprint 3 : publier et déployer

Le tag `v0.5.0` a déclenché le [run 46703827296](https://github.com/SaraMaktabi/projet_sign_language/actions/runs/46703827296), réussi en 1 min 15 s. Les jobs `test`, `image` et l'étape « Publier l'image » sont verts.

Nom complet de l'image publiée et téléchargée :

```text
ghcr.io/saramaktabi/maintai:v0.5.0
```

Le déploiement a été réalisé sur le PC de Sara avec Docker 29.6.1. Son adresse Wi-Fi observée pendant le test était `192.168.172.46`.

Sortie de `docker compose ps` :

```text
NAME                   IMAGE                                STATUS   PORTS
maintai-modele-api-1   ghcr.io/saramaktabi/maintai:v0.5.0  Up       0.0.0.0:8000->8000/tcp
maintai-modele-ui-1    ghcr.io/saramaktabi/maintai:v0.5.0  Up       0.0.0.0:8501->8501/tcp
```

| Essai depuis un autre PC | Adresse | Résultat |
|---|---|---|
| `GET /health` | `http://192.168.172.46:8000/health` | `{"status":"ok","model_loaded":true}` |
| Interface Streamlit | `http://192.168.172.46:8501` | Service publié ; vérification HTTP locale : `200` |
| Simulation chaude | `simulate --url http://192.168.172.46:8000 --hotter 15 --seed 2` | Relevés reçus par l'API ; dérive de température détectée |

Réponse de `/stats` après les essais :

```json
{"requests":106,"errors":0,"mean_latency_ms":48.3,"by_status":{"200":105,"401":1}}
```

Sortie de `docker compose exec api python -m maintai.drift` :

```text
100 relevés reçus, comparés à 5000 relevés d'entraînement
  temperature_c    écart  0.73   DÉRIVE
  vibration_mm_s   écart  0.06   ok
  load_pct         écart  0.02   ok
  runtime_hours    écart  0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Le code de sortie est `1`, ce qui indique volontairement qu'une dérive a été détectée. L'écart de température déployé (`0,73`) est proche de celui du sprint 2 (`0,76`), et non supérieur : les deux journaux mélangent des relevés normaux et chauds dans des proportions comparables. Avec uniquement des relevés à `+15 °C`, l'écart se rapprocherait de 1,5 écart-type.

| Étape | `MAINTAI_IMAGE` | Version dans `/docs` | Durée |
|---|---|---|---|
| Version 1 | `ghcr.io/saramaktabi/maintai:v0.5.0` | 0.5.0 | téléchargement : 21,9 s |
| Version 2 | Non réalisée | Non vérifiée | Non mesurée |
| Retour arrière | Non réalisé | Non vérifiée | Non mesurée |

Le PC de déploiement doit posséder Docker, `deploy/compose.yaml`, un `.env`, le dossier `models/` et les données de référence. Il n'a pas besoin de Python, de l'environnement virtuel, du code source complet, des outils d'entraînement ni des secrets dans l'image.

## 5. Comparaison des chaînes MLOps

| Critère | MLflow + DVC + Docker + Actions | Kubeflow | Azure ML |
|---|---|---|---|
| Où cela tourne | PC, runner GitHub et serveur Docker | Cluster Kubernetes | Cloud Azure et agents de calcul |
| Installation/coût | Outils open source, hébergement à administrer | Kubernetes et opérateurs à administrer | Service managé facturé selon les ressources |
| Suivi des expériences | MLflow | Métadonnées Kubeflow/MLflow possible | Suivi Azure ML intégré |
| Pipeline planifié | Workflow GitHub ou ordonnanceur à ajouter | Kubeflow Pipelines natif | Pipelines et planification intégrés |
| Mise en service | Image Docker + Compose | KServe ou service Kubernetes | Endpoints managés ou Kubernetes |
| Surveillance | Logs, `/health`, `/stats`, script de dérive | Observabilité Kubernetes à assembler | Outils Azure Monitor et surveillance de modèles |
| Quand l'utiliser | Petit projet, équipe réduite, besoin de transparence | Plusieurs équipes/modèles sur Kubernetes | Organisation déjà sur Azure, besoin de services managés et gouvernance |

Pour MaintAI aujourd'hui, je recommande la chaîne actuelle : elle couvre la reproductibilité, les tests, la publication et la surveillance avec une complexité raisonnable. Je changerais d'avis lorsque plusieurs modèles et équipes devraient partager des pipelines planifiés, des ressources GPU, une mise à l'échelle automatique, une gouvernance centralisée et des garanties de service ; Kubeflow conviendrait à une infrastructure Kubernetes existante, Azure ML à un contexte déjà centré sur Azure.

## 6. ADR 006

L'image applicative versionnée arrive sur le PC par `docker compose pull` depuis GHCR, tandis que le modèle et les données arrivent séparément via l'artefact `maintai-modele` et sont montés en lecture seule. Pour revenir en arrière, on remet l'ancien tag dans `MAINTAI_IMAGE`, éventuellement l'ancien artefact modèle, puis on relance `docker compose up -d`.

La décision détaillée se trouve dans [`docs/adr/006-deploiement.md`](docs/adr/006-deploiement.md).

## 7. Questions de compréhension

1. **Que vérifie la CI ?** Elle vérifie sur une machine propre le lint, l'installation, la génération des données, l'entraînement, les tests et la construction de l'image. Elle ne prouve pas que les données réelles sont correctes, que le modèle reste pertinent en production, que le réseau du serveur fonctionne ou que l'expérience utilisateur est satisfaisante.
2. **Pourquoi publier seulement pour `v*` ?** Un tag représente une version choisie et stable. Publier à chaque push multiplierait les images intermédiaires, rendrait les déploiements ambigus et compliquerait les retours arrière.
3. **D'où vient le mot de passe GHCR ?** GitHub fournit automatiquement `secrets.GITHUB_TOKEN` au job. Ses droits sont limités par la section `permissions`, ici `packages: write` et `contents: read`.
4. **`/health` est vert mais les prédictions sont fausses : qui peut le voir ?** Le troisième niveau, la surveillance du modèle, grâce au journal des entrées/prédictions, à la détection de dérive et, idéalement, aux performances mesurées plus tard avec les vraies étiquettes.

## 8. Rendu Git

- Lien de la pull request : aucune pull request ; le travail a été poussé directement sur `main`.
- CI verte : oui, sur `main` et sur le tag `v0.5.0`.
- Tag `tp7` sur GitHub : non créé à ce stade (`v0.5.0` existe).
- `git status` avant commit : `.env`, `models/`, `logs/` et `data/*.csv` n'apparaissaient pas, car ils sont correctement ignorés.

## 9. Ce qui reste à réaliser sur GitHub ou le second PC

Le code, la CI, la publication `v0.5.0`, le déploiement, les tests HTTP et la détection de dérive sont terminés. Pour satisfaire entièrement le protocole du sujet, il reste à démontrer une version 2 et son retour arrière, puis à créer le tag final `tp7` ; aucune pull request rétroactive ne peut remplacer proprement le push déjà effectué directement sur `main`.
