# Canvas — Sign Letter
## Reconnaissance de lettres en langue des signes et assistant d’apprentissage

**Groupe :** projet_sign_language  ·  **Membres :** Sara Maktabi, Badreddine Iksi, Malak Zahid, Mouad Raji  ·  **Date :** 10/11/2026 (mis à jour le 26/12/2026)

## 1. Contexte et utilisateurs

- **Organisation ou situation :** apprentissage en autonomie de l’alphabet manuel de l’American Sign Language (ASL). L’apprenant forme une lettre devant sa webcam ou envoie une photo, et l’application lui dit quelle lettre elle reconnaît.
- **Utilisateur principal :** apprenant débutant qui s’entraîne à former les lettres de l’alphabet ASL.
- **Utilisateurs secondaires :** enseignants et formateurs qui proposent l’outil comme complément à leurs cours.

## 2. Problème et décision

- **Décision que l’utilisateur prend avec le système :** corriger son geste et recommencer, ou passer à la lettre suivante.
- **Fréquence :** à chaque tentative, donc plusieurs fois par session.
- **Conséquence d’une erreur, et pour qui :**
  - **Geste faux accepté :** l’apprenant mémorise un mauvais signe. C’est l’erreur la plus grave.
  - **Geste juste refusé :** l’apprenant corrige un geste correct et se décourage.
  - **Erreurs répétées :** l’enseignant perd confiance dans l’outil.

## 3. Approche par sous-problème

| Sous-problème | Approche (règles / ML / DL / LLM / RAG) | Pourquoi pas une approche plus simple ? |
|---|---|---|
| Détecter la main | DL pré-entraîné (MediaPipe, 21 points) | Isoler la main du fond par segmentation (GrabCut) n’a fait gagner que 1,5 point au CNN sur nos photos. |
| Reconnaître les 24 lettres statiques | ML : descripteur géométrique de 267 valeurs + SVM | La baseline (lettre la plus fréquente) n’atteint que 3,61 %. Un CNN sur les pixels, plus complexe, n’obtient que 33,94 % sur nos photos. |
| Valider une lettre en webcam | Règle : 3 réponses identiques d’affilée | Accepter chaque image isolée écrirait des lettres pendant le passage d’un signe à l’autre. |
| Répondre sur une lettre, une comparaison ou un mot | Règles : affichage direct de la fiche | C’est déjà l’approche la plus simple : aucun LLM, donc aucune position de doigt inventée. |
| Répondre aux autres questions | RAG extractif : recherche dans les fiches, puis le LLM choisit les phrases utiles | La recherche seule affiche la fiche entière. Elle sert de repli si le LLM est indisponible. |

## 4. Données

| Jeu de données | Source et licence | Volume | Données personnelles ? |
|---|---|---|---|
| Sign Language MNIST | [Kaggle](https://www.kaggle.com/datasets/datamunge/sign-language-mnist), licence CC0 selon la fiche du jeu | 27 455 images d’entraînement et 7 172 de test, 24 classes | Pas de données directement identifiantes : images de mains en 28 × 28, niveaux de gris |
| Photos réelles | Prises par l’équipe, usage limité au projet | 277 photos de 4 personnes (110, 119, 24 et 24) | **Oui** : consentement et protection nécessaires |
| Corpus de l’assistant | Fiches du projet (`corpus/`) | 63 fiches : 24 lettres et 39 sujets (comparaisons, mots à épeler, aide, bases) | Non |

- **Rôle de chaque jeu :** Sign Language MNIST entraîne le CNN de comparaison. Les photos réelles entraînent et évaluent le SVM de l’application.
- **J et Z sont absentes**, car ces lettres demandent un mouvement.
- **Limite de Sign Language MNIST :** le jeu n’identifie pas les signataires et montre des mains déjà recadrées. Un bon score sur ce jeu ne prouve donc pas que le modèle fonctionne avec une nouvelle personne.

## 5. Métriques, baseline et critères d’acceptation

- **Métrique principale :** exactitude (accuracy) sur une personne absente de l’entraînement, en LOPO (*leave one person out*). Une photo sans main détectée compte comme une erreur.
- **Métriques secondaires :** F1-score macro, exactitude par personne, matrice de confusion.
- **Baseline et son résultat :** prédire toujours la lettre la plus fréquente donne 2,01 % sur Sign Language MNIST et 3,61 % sur nos photos. Le hasard donnerait 4,17 % (1/24).

| Modèle | Test Sign Language MNIST | Photos réelles (277) |
|---|---:|---:|
| Baseline : lettre la plus fréquente | 2,01 % | 3,61 % |
| CNN simple | 91,23 % | — |
| CNN amélioré | 99,44 % | 33,94 % |
| CNN adapté sur les autres personnes (LOPO) | — | 40,1 % |
| **SVM sur les points de la main (LOPO), modèle retenu** | — | **81,95 %** (F1 macro 82,0 %) |

**Critères d’acceptation :**

| Critère | Résultat | Statut |
|---|---|---|
| CNN : exactitude ≥ 90 % sur le test Sign Language MNIST | 99,44 % | Atteint |
| CNN : F1 macro ≥ 90 % sur le même test | 99,47 % | Atteint |
| SVM : exactitude LOPO ≥ 80 % | 81,95 % | Atteint |
| SVM : au moins 50 points au-dessus de la baseline | + 78 points | Atteint |
| Assistant : n’affiche que des phrases du corpus, avec leurs sources | Vérifié par les tests automatiques | Atteint |
| Assistant : retrouve la bonne fiche sur des questions écrites par d’autres personnes (hit@k) | Pas encore mesuré | À faire |

Les deux premiers critères datent du canvas initial. Le CNN les atteint, mais échoue sur nos photos : c’est pourquoi les critères LOPO ont été ajoutés. Le seuil de 80 % a été fixé après la mesure ; il sert à détecter une régression.

## 6. Architecture

```
Interface React (webcam, photo, question)
                 |
            API FastAPI
                 |
   +-------------+--------------+--------------------+
   |                            |                    |
Reconnaissance              Assistant             Comptes
MediaPipe -> descripteur    Recherche -> fiche    SQLite
-> SVM -> lettre            ou LLM -> phrases
```

- **Reconnaissance (`POST /predict/landmarks`) :** photo → 21 points de la main → 267 valeurs (coordonnées, distances, angles) → SVM → lettre. Sans main détectée, l’API renvoie une erreur 422 au lieu d’une lettre au hasard.
- **Assistant (`POST /ask`) :** question → recherche dans les 63 fiches → réponse avec ses sources. Si Ollama est absent, la fiche retrouvée est affichée telle quelle.
- **Comptes (`/auth`) :** facultatifs. Un invité peut utiliser la reconnaissance et l’assistant.
- **Interface :** exercices par lettre (Learn & Practice), composition d’un message (Spell), suivi (Progress) et assistant en bulle.
- **Comparaison (`POST /predict`) :** le CNN reste disponible dans l’API, mais l’interface ne l’utilise pas.

## 7. Choix technologiques

| Besoin | Outil | Justification |
|---|---|---|
| Détection de la main | MediaPipe Hand Landmarker | Donne 21 points sans entraînement de notre part |
| Lecture et traitement des images | OpenCV, NumPy | Décodage et préparation des photos |
| Modèle de l’application, métriques | scikit-learn | SVM entraîné en quelques secondes, sans GPU |
| CNN de comparaison | TensorFlow / Keras | Construction et entraînement des réseaux |
| API | FastAPI | Validation des entrées et documentation automatique |
| Interface | React + Vite | Webcam en continu ; Streamlit relance tout le script à chaque interaction |
| Recherche de l’assistant | TF-IDF (scikit-learn) + embeddings `qwen3-embedding:0.6b` | 63 fiches tiennent en mémoire : une base vectorielle serait inutile |
| LLM | `qwen2.5:1.5b` avec Ollama | Local, gratuit, sans envoi de données à un service externe |
| Comptes | SQLite, argon2 | Base locale et mots de passe hachés |
| Tests et suivi du code | pytest, Git et GitHub | Détection des régressions et travail en équipe |

Le détail des décisions est dans [`docs/adr/`](docs/adr/) et celui du modèle dans [`docs/fiche-modele.md`](docs/fiche-modele.md).

## 8. Risques, éthique et confidentialité

| Risque | Mesure prise ou prévue |
|---|---|
| **Biais :** 4 personnes seulement, donc peu de diversité de mains, de carnations et de lieux | Résultats publiés par personne ; élargir le groupe de volontaires |
| **Score optimiste :** les réglages ont été choisis sur les 277 photos qui servent à l’évaluation | Limite annoncée ; constituer un jeu de test séparé |
| **Lettre fausse sans avertissement :** le SVM ne donne pas de score de confiance | Pas de réponse sans main détectée, vote sur 3 images en webcam, possibilité de recommencer |
| **Main gauche :** peut être moins bien reconnue, effet non mesuré | À évaluer avec des volontaires gauchers |
| **Photos des participants :** données personnelles | À faire : recueillir le consentement écrit et retirer les photos du dépôt Git public |
| **Images des utilisateurs** | Traitées en mémoire par l’API, sans enregistrement |
| **Réponse inventée par le LLM** | Il choisit des phrases du corpus et n’en rédige aucune |
| **Comptes** | Mots de passe et jetons de session hachés, cookie inaccessible au JavaScript |
| **Usage abusif :** outil pris pour un traducteur ou un moyen de noter un élève | Usage limité à l’entraînement ; ne remplace pas un enseignant |

## 9. Limites et hors périmètre

**Limites actuelles**
- Une seule main par image, bien visible : une main de profil, coupée ou aux doigts cachés peut donner une lettre fausse.
- Les lettres à poing fermé (A, E, M, N, S, T) se ressemblent et ne diffèrent que par la position du pouce.
- La reconnaissance en webcam a été essayée à la main, mais pas mesurée.
- L’assistant ne répond qu’à partir de ses 63 fiches.

**Hors périmètre**
- Reconnaissance de J et Z, qui demandent un mouvement ; l’assistant explique seulement comment les former.
- Mots signés, phrases, grammaire et expressions du visage. Le mode Spell épelle un mot lettre par lettre.
- Autres langues des signes (LSF, LSM, etc.).
- Traduction de conversations en temps réel.
- Application mobile et mise en production à grande échelle.
