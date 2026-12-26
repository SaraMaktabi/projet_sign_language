# Fiche du modèle : SVM sur les points de la main (`models/landmarks_svm.joblib`)

Date : 22/12/2026 · Équipe : Malak Zahid, Sara Maktabi, Badreddine Iksi, Mouad Raji · Version : 1.0.0

## Usage prévu
- **Pour** : un apprenant qui s'entraîne à l'alphabet manuel ASL et veut savoir si sa main forme la lettre
  demandée, sur une photo ou devant sa webcam, dans l'application Sign Letter.
- **Entrée** : une photo JPEG ou PNG contenant **une** main ; sortie : une des 24 lettres statiques
  (A à Y sans J ni Z), ou « aucune main détectée ».
- **Hors usage** : traduire la langue des signes (mots, phrases, grammaire), J et Z (lettres en mouvement),
  plusieurs mains, évaluer ou noter une personne, toute décision qui la concerne.

## Fonctionnement
1. MediaPipe Hand Landmarker trouve 21 points de la main (seuil de détection 0,3, voir ADR 002).
2. Descripteur de 267 valeurs : coordonnées (poignet à l'origine, divisées par la taille de la paume),
   distances entre toutes les paires de points, cosinus de 3 angles par doigt. Invariant en translation et
   en échelle ; l'orientation est gardée volontairement (G et Q, H et U, K et P).
3. `StandardScaler` puis `SVC(kernel="rbf", C=10, gamma="scale", class_weight="balanced")`.
   Réglages fixés avant l'évaluation, sans recherche d'hyperparamètres.

## Données
- **Entraînement du modèle livré** : 277 photos prises par l'équipe, 4 personnes (malak 110, sara 119,
  salma 24, zineb 24), rangées dans `data/real/<personne>/<lettre>/`. 274 donnent un descripteur ;
  3 n'ont pas de main détectée. Les photos ne sont pas livrées (données personnelles).
- **Sign Language MNIST** n'est pas utilisé par ce modèle : il sert au CNN de comparaison.

## Mesures face à la baseline
Protocole **LOPO** (*leave one person out*) : 4 essais, chacun teste une personne absente de
l'entraînement. Une photo sans main détectée compte comme une erreur.

| Modèle | Exactitude | Bonnes réponses |
|---|---:|---:|
| Baseline : lettre la plus fréquente | 3,61 % | 10 / 277 |
| Hasard (1/24) | 4,17 % | — |
| CNN sur les pixels (entraîné sur MNIST) | 33,94 % | 94 / 277 |
| CNN adapté sur les autres personnes | 40,1 % | — |
| **SVM sur les points (ce modèle)** | **81,95 %** (F1 macro 82,0 %) | **227 / 277** |

Par personne testée :

| Personne | Photos | Bonnes réponses | Exactitude |
|---|---:|---:|---:|
| malak | 110 | 86 | 78,2 % |
| salma | 24 | 19 | 79,2 % |
| sara | 119 | 103 | 86,6 % |
| zineb | 24 | 19 | 79,2 % |

Reproduire : `python -m pytest -m slow` (test `test_lopo_le_svm_bat_largement_la_baseline`) ou
`python -m scripts.mesurer_seuils`.

## Seuils
- **Détection de la main : 0,3.** C'est le meilleur des seuils mesurés (0,1 / 0,3 / 0,5 / 0,7 donnent
  81,2 / 81,95 / 80,1 / 77,3 %).
- **Pas de seuil de confiance** : le SVM ne donne pas de probabilité. Il ne répond pas sans main, et en
  webcam une lettre n'est ajoutée qu'après 3 réponses identiques d'affilée.
- Le CNN de comparaison marque `reliable` au-dessus de 0,7 de confiance ; même alors, il a raison
  à 43,5 % seulement sur nos photos.
- Détail et tableaux : `docs/adr/002-seuils.md`.

## Limites
- **4 personnes** seulement, photographiées par l'équipe : âge, couleur de peau, téléphones et lieux peu
  variés. Les performances sur d'autres profils ne sont pas mesurées.
- **Pas de jeu de test séparé** : le seuil de détection et la conception du descripteur ont été choisis
  sur les mêmes 277 photos. 81,95 % est donc optimiste.
- **Petits effectifs** : avec 24 photos, une erreur de plus fait perdre 4,17 points à salma ou à zineb.
- **Dépend de MediaPipe** : une main de profil, coupée par le bord, ou des doigts cachés donnent des points
  faux, donc une lettre fausse sans avertissement.
- **Projection 2D** : la profondeur est ignorée. Les lettres poing fermé (A, E, M, N, S, T) ne diffèrent
  que par la position du pouce.
- **Main dominante** : le descripteur n'est pas invariant au miroir ; une main gauche peut être mal
  reconnue (non mesuré).
- **Vidéo non évaluée** : le mode webcam n'a été testé qu'à la main.

## Coût
Entraînement : quelques secondes sur un processeur ordinaire (le plus long est la détection MediaPipe,
environ 0,2 s par photo). Prédiction : une détection MediaPipe et un SVM, sans GPU ni appel externe.
Aucun appel au LLM pour reconnaître une lettre.
