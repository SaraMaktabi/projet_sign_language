# ADR 002 : les seuils de l'application, leur origine et leur mesure

Date : 22/12/2026 · Auteurs : Malak Zahid, Sara Maktabi, Badreddine Iksi, Mouad Raji

## Contexte
Plusieurs nombres décident du comportement de Sign Letter : quand une main est « vue », quand une réponse
du CNN est « fiable », quand la webcam ajoute une lettre, ce que l'assistant accepte. Un seuil sans origine
ne peut être ni défendu ni réglé. Pour chacun, on note d'où il vient : **mesuré** (chiffres ci-dessous),
**norme** (référence externe) ou **conception** (choix raisonné, pas encore mesuré).

Les mesures se refont avec `python -m scripts.mesurer_seuils` (environ 2 minutes ; il faut `data/real/`
et `data/sign_mnist_test.csv`). Sur 277 photos, une photo vaut 0,36 point : un écart de 1 à 2 points
(3 à 5 photos) n'est pas significatif.

## Vue d'ensemble

| Seuil | Valeur | Où | Origine |
|---|---|---|---|
| Confiance de détection MediaPipe | 0,3 | `src/preprocess.py` | mesuré (A) |
| Marge du recadrage autour de la main | 25 % de chaque côté | `src/preprocess.py` | mesuré (C), à revoir |
| Confiance du CNN pour `reliable` | 0,7 | `src/predict.py` | mesuré (B) |
| Seuil de rejet du SVM | aucun | `src/landmark_model.py` | conception (D) |
| Webcam : images identiques pour ajouter une lettre | 3, une toutes les 550 ms | `app/src/SpellMessage.jsx`, `PhotoInput.jsx` | conception (D) |
| Webcam : images sans main pour déverrouiller | 2 | `app/src/SpellMessage.jsx` | conception (D) |
| Question à l'assistant | 1 à 500 caractères | `src/learning_assistant.py`, front | conception (E) |
| Phrases choisies par le LLM | 1 à 4 | `AnswerDraft` | conception (E) |
| Recherche (TF-IDF seul) | score ≥ 0,16 et écart ≥ 0,045 avec la 2ᵉ fiche | `LessonIndex.search` | réglé à la main (E) |
| Recherche (avec embeddings) | similarité ≥ 0,50 et (TF-IDF ≥ 0,07 ou similarité ≥ 0,66) | `LessonIndex.search` | réglé à la main (E) |
| Délais Ollama | connexion 1,5 s ; réponse 20 s ; embedding 5 s | `src/learning_assistant.py` | conception (E) |
| Mot de passe | 8 à 128 caractères | `api/accounts.py` | norme (F), à revoir |
| Email / nom | 254 / 60 caractères | `api/accounts.py` | norme / conception (F) |
| Durée d'une session | 30 jours | `api/accounts.py` | conception (F) |
| Critère d'acceptation du SVM | LOPO ≥ 80 % et ≥ baseline + 50 points | `tests/test_train.py` | mesuré (G) |

## A. Détection de la main par MediaPipe : 0,3

Options : 0,1 ; 0,3 ; 0,5 (valeur par défaut de MediaPipe) ; 0,7. SVM évalué en LOPO, une main non
détectée compte comme une erreur.

| Seuil de détection | Mains trouvées | SVM LOPO |
|---:|---:|---:|
| 0,1 | 276 / 277 | 225 / 277 = 81,23 % |
| **0,3** | **274 / 277** | **227 / 277 = 81,95 %** |
| 0,5 (défaut) | 271 / 277 | 222 / 277 = 80,14 % |
| 0,7 | 264 / 277 | 214 / 277 = 77,26 % |

**Décision : 0,3.** Le défaut 0,5 rate des mains réellement présentes (fonds chargés, mains de profil) ;
descendre à 0,1 trouve 2 mains de plus, mais assez mal placées pour que l'exactitude baisse. L'écart entre
0,1 et 0,5 est de 5 photos : 0,3 est le meilleur compromis mesuré, pas un optimum net.

## B. Confiance du CNN : `reliable` si ≥ 0,7

Le CNN répond toujours, même sans main (il prend alors l'image entière). Le seuil sert à dire « je ne suis
pas sûr ». Exactitude des réponses au-dessus et au-dessous du seuil :

| Seuil | MNIST : marquées fiables | MNIST : exactes si fiables | Photos réelles : marquées fiables | Réelles : exactes si fiables | Réelles : exactes si peu fiables |
|---:|---:|---:|---:|---:|---:|
| 0,5 | 100 % | 99,44 % | 87,7 % | 35,4 % | 23,5 % |
| 0,6 | 99,97 % | 99,47 % | 71,8 % | 41,2 % | 15,4 % |
| **0,7** | **99,94 %** | **99,50 %** | **61,4 %** | **43,5 %** | **18,7 %** |
| 0,8 | 99,90 % | 99,53 % | 54,2 % | 47,3 % | 18,1 % |
| 0,9 | 99,58 % | 99,73 % | 41,9 % | 52,6 % | 20,5 % |

**Décision : 0,7.** Sur MNIST le seuil ne retire presque rien (4 images sur 7 172). Sur nos photos, il sépare
des réponses justes à 43,5 % de réponses justes à 18,7 % en gardant 61 % des photos ; monter à 0,9 ne
gagne que 9 points pour 20 % de photos en moins. Surtout, **même « fiable », le CNN se trompe plus d'une
fois sur deux sur nos photos** : aucun seuil ne le rend utilisable, ce qui confirme l'ADR 001.

## C. Marge du recadrage : 25 % (à revoir)

| Marge | 0 % | 10 % | **25 %** | 40 % | 60 % |
|---|---:|---:|---:|---:|---:|
| CNN sur photos réelles | 35,74 % | 35,38 % | **33,94 %** | 23,83 % | 18,41 % |

Une grande marge garde trop de fond : la main ne remplit plus le 28 × 28 comme dans MNIST, d'où la chute
au-delà de 25 %. Sous 25 %, l'écart (4 à 5 photos) n'est pas significatif. **Décision : garder 25 %**,
car tous les chiffres des notebooks 04 à 07 ont été mesurés avec cette marge et le CNN n'est plus le
modèle de l'application. **Le SVM n'en dépend pas** : la marge ne fait que décaler les points, et le
descripteur est invariant en translation. Si le CNN revient, refaire la mesure à 10 %.

## D. SVM sans seuil, vote sur 3 images en webcam

`SVC` sans `probability=True` ne donne pas de probabilité : on ne peut pas dire « peu sûr ». Deux garde-fous
le remplacent :
- **pas de main → pas de réponse** (code 422), au lieu d'une lettre au hasard ;
- **en mode Spell webcam**, une lettre n'est ajoutée qu'après **3 réponses identiques d'affilée**
  (une image toutes les 550 ms, donc environ 1,7 s de pose tenue). Une erreur isolée pendant le passage d'une
  lettre à l'autre n'est pas écrite. Ensuite la lettre est **verrouillée** jusqu'à **2 images sans main** :
  pour écrire deux fois la même lettre (les deux L de HELLO), on baisse la main, comme l'indique la fiche du
  corpus.

Origine : conception, **pas encore mesuré**. À mesurer : taux de lettres ajoutées par erreur et temps pour
écrire un mot, sur des vidéos de personnes non vues.

## E. Assistant

- **500 caractères** : une question de débutant tient en une phrase ; la limite borne aussi le coût d'un
  appel au LLM. Elle est appliquée côté front et côté API (422 avant tout appel au LLM, testé).
- **1 à 4 phrases**, `temperature: 0`, 64 jetons de sortie : le LLM ne rend que des numéros (ADR 006).
- **Seuils de recherche** : réglés à la main pour que les questions de `tests/test_learning_assistant.py`
  trouvent la bonne fiche, et que « What's the weather tomorrow? » n'en trouve aucune. **Pas de jeu
  d'évaluation séparé** : ces seuils sont donc ajustés sur leurs propres tests. À faire : mesurer le hit@k
  (TP8) sur des questions écrites par d'autres personnes.
- **Délais** : 1,5 s pour joindre Ollama (sinon repli immédiat sur les fiches), 20 s pour la réponse ; le
  front abandonne à 45 s.

## F. Comptes

- **Mot de passe 8 à 128** : 8 est le minimum historique de NIST SP 800-63B ; la révision 4 de ce guide
  demande 15 caractères quand le mot de passe est le seul facteur d'authentification, ce qui est notre cas.
  **À relever à 15** avant une mise en ligne. 128 borne le coût du hachage argon2.
- **Email 254** : longueur maximale d'une adresse utilisable (RFC 5321). **Nom 60** : affichage.
- **Session 30 jours** : un apprenant revient d'une semaine à l'autre sans se reconnecter ; la session
  est supprimée à la déconnexion, et les sessions expirées sont purgées à chaque connexion.

## G. Critère d'acceptation dans les tests

`tests/test_train.py` exige un LOPO **≥ 80 %** et **au moins 50 points au-dessus de la baseline**
(3,61 %). Ce n'est pas un objectif mais un garde-fou : la valeur mesurée est 81,95 %, et 80 % laisse une
marge de 5 photos avant de signaler qu'un changement (seuil, descripteur, données) a dégradé le modèle.

## Conséquences
- Changer un seuil « mesuré » demande de relancer `scripts.mesurer_seuils` et de mettre à jour ce document.
- Les seuils A, B et C ont été choisis sur les 277 photos qui servent aussi à l'évaluation : les
  exactitudes publiées sont donc légèrement optimistes (voir la fiche du modèle).
- Restent à mesurer : le vote webcam (D) et la recherche de l'assistant (E).
