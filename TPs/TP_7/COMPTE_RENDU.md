# Compte rendu - TP7 : intégration continue, surveillance et déploiement

**Étudiante :** Sara Maktabi  
**Date :** 01/12/2026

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
| Lien du premier run | À compléter après le premier push sur GitHub |
| Durée | À compléter depuis l'onglet Actions |
| Étape en échec | Aucune dans la validation locale finale |
| Étapes/job « skipped » | La publication est ignorée sur une pull request, car elle est réservée aux tags `v*` |
| Tests en échec | Aucun après correction : 50 tests réussis |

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

Le run GitHub après ce sprint reste à compléter après le push : lien, durée et résultat visibles dans Actions.

## 4. Sprint 3 : publier et déployer

Nom attendu de l'image publiée :

```text
ghcr.io/<compte-github-en-minuscules>/maintai:v0.5.0
```

Les preuves suivantes doivent être ajoutées lors de la séance sur le PC de déploiement :

| Essai depuis un autre PC | Adresse | Résultat |
|---|---|---|
| `GET /health` | `http://<IP_DU_PC>:8000/health` | À compléter |
| Interface Streamlit | `http://<IP_DU_PC>:8501` | À compléter |
| Simulation chaude | `python -m maintai.simulate --url http://<IP_DU_PC>:8000 --key ... --hotter 15` | À compléter |

À joindre également : la sortie de `docker compose ps` et celle de `docker compose exec api python -m maintai.drift`. Docker n'était pas démarré sur le poste local lors de la rédaction, donc ces sorties ne sont pas inventées.

L'écart de température devient plus grand sur le PC de déploiement si le journal utilisé contient une plus forte proportion de relevés chauds. Au sprint 2, la moyenne porte sur 50 relevés normaux et 50 chauds, ce qui dilue le décalage de 15 °C ; un journal composé surtout de relevés chauds rapproche l'écart observé de 1,5 écart-type.

| Étape | `MAINTAI_IMAGE` | Version dans `/docs` | Durée |
|---|---|---|---|
| Version 1 | `ghcr.io/<compte>/maintai:v0.5.0` | 0.5.0 | À mesurer |
| Version 2 | `ghcr.io/<compte>/maintai:<tag-suivant>` | Version suivante | À mesurer |
| Retour arrière | `ghcr.io/<compte>/maintai:v0.5.0` | 0.5.0 | À mesurer |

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

- Lien de la pull request : à compléter après création.
- CI verte sur la pull request : à confirmer dans GitHub Actions.
- Tag `tp7` sur GitHub : à créer après validation du rendu.
- `git status` avant commit : les fichiers générés `.env`, `models/`, `logs/` et `data/*.csv` sont ignorés ; ils ne doivent pas être versionnés.

## 9. Ce qui reste à réaliser sur GitHub ou le second PC

Il reste uniquement à pousser la branche, ouvrir la pull request, relever le lien et la durée de la CI, créer le tag de version pour publier l'image, puis effectuer le déploiement réseau sur un second PC et coller les sorties réelles dans la section 4.
