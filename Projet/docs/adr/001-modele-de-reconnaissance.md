# ADR 001 : reconnaître la lettre à partir des points de la main (SVM), pas des pixels (CNN)

Date : 22/12/2026 · Auteurs : Malak Zahid, Sara Maktabi, Badreddine Iksi, Mouad Raji

## Contexte
L'application doit reconnaître une des 24 lettres statiques de l'ASL sur la photo ou la webcam d'un apprenant
qui n'a jamais servi à l'entraînement. Les seules données étiquetées qui ressemblent à cet usage sont nos
277 photos de 4 personnes (24 à 119 photos chacune) ; Sign Language MNIST (27 455 images d'entraînement)
montre des mains déjà recadrées, en 28 × 28 niveaux de gris, sur fond uni.

## Options étudiées

Toutes les exactitudes « photos réelles » portent sur les 277 photos ; une photo vaut 0,36 point.

| Option | MNIST (7 172 images) | Photos réelles | Notebook |
|---|---:|---:|---|
| Baseline : classe majoritaire | 2,01 % | 3,61 % (LOPO) | 02, `tests/test_train.py` |
| A. CNN entraîné sur MNIST | 99,44 % | 33,94 % (94/277) | 03, 04 |
| B. A + adaptation sur les autres personnes (LOPO) | 99,7 % (après adaptation sur malak, nb 05) | 40,1 % | 05, 06 |
| C. A + fond masqué par GrabCut | — | 35,4 % | 07 |
| **D. Points MediaPipe + descripteur géométrique + SVM RBF (LOPO)** | — | **81,95 % (227/277)** | 08, `tests/test_train.py` |

1. **A, CNN sur les pixels** : excellent sur MNIST, mais s'effondre sur nos photos (fond, éclairage, cadrage
   différents ; beaucoup de prédictions « P »). Le critère du cahier des charges (≥ 90 % sur MNIST) est
   atteint, mais il ne dit rien d'un nouvel utilisateur.
2. **B, adaptation** : +6 points en moyenne, mais une personne recule (malak 53 → 49 bonnes réponses).
   Demande des photos de chaque nouvel utilisateur, ce que l'application ne peut pas exiger.
3. **C, segmentation du fond** : +1,5 point seulement (27 erreurs corrigées, 23 créées), pour 3 itérations
   de GrabCut par photo.
4. **D, géométrie de la main** : 21 points → 267 valeurs (42 coordonnées, 210 distances, 15 cosinus d'angles),
   invariantes en translation et en échelle. Le fond et l'éclairage n'interviennent plus qu'à travers la
   détection. Entraînement en quelques secondes. En revanche : dépend de MediaPipe, et le SVM ne donne pas
   de probabilité.

Non testés : KNN et réseau de neurones sur les points (un réseau surapprendrait sur 274 descripteurs).

## Décision
Option D. La contrainte du projet est de reconnaître **une personne qu'on n'a jamais vue** ; c'est la seule
option évaluée dans ces conditions (une personne exclue de l'entraînement à chaque essai) qui dépasse 80 %.
Elle bat la baseline de 78 points et l'option A de 48 points sur les mêmes photos.
Le front appelle donc `POST /predict/landmarks`. `POST /predict` (CNN) reste disponible pour comparaison.

## Conséquences
- **Facilite** : un nouvel utilisateur n'a rien à fournir ; réentraîner prend quelques secondes
  (`python -m scripts.train_landmarks`).
- **Rend plus difficile** : pas de réponse sans main détectée (3 photos sur 277 → code 422) ; pas de score de
  confiance, donc pas de seuil « peu fiable » comme pour le CNN (voir ADR 002) ; le mode webcam compense par
  un vote sur 3 images.
- **Limites des chiffres** : 4 personnes seulement ; les réglages ont été choisis sur ces mêmes 277 photos,
  sans jeu de test séparé, donc 81,95 % est optimiste ; avec 24 photos de test pour salma et zineb, une erreur
  vaut 4,17 points.
- **À surveiller** : le taux de « aucune main détectée », les confusions par lettre, et l'exactitude sur toute
  nouvelle personne photographiée. `tests/test_train.py` échoue si le LOPO passe sous 80 %.
