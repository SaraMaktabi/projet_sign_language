# ADR 009 : choisir le seuil d'alerte par le coût des erreurs

Date : 22/12/2026 · Auteurs : Groupe 1 (MAKTABI Sara)

## Contexte
Le chef d'atelier trouve qu'il y a trop de pannes imprévues. Le seuil de 0,30 (ADR 004, TP7) avait été choisi à l'œil
dans MLflow. Or les deux erreurs n'ont pas le même prix : une panne ratée (arrêt de production, réparation en urgence)
coûte environ **10 000 DH** ; une fausse alerte (une inspection inutile par un technicien) coûte environ **1 500 DH**.
Le seuil doit donc minimiser le coût total `FN × 10 000 + FP × 1 500`, pas maximiser une mesure qui traite les deux
erreurs pareil. Le coût est mesuré sur le jeu de test (1 000 relevés, 136 pannes), avec `python -m maintai.evaluation`.

## Options étudiées
| Option | Seuil | VP | FP | FN | Rappel | Précision | F1 | Coût / 1 000 relevés |
|---|---|---|---|---|---|---|---|---|
| 1. Garder le seuil actuel | 0,30 | 102 | 62 | 34 | 0,750 | 0,622 | 0,680 | 433 000 DH |
| 2. Le meilleur F1 | 0,35 | 98 | 53 | 38 | 0,721 | 0,649 | 0,683 | 459 500 DH |
| 3. Le moins cher | 0,15 | 119 | 119 | 17 | 0,875 | 0,500 | 0,636 | 348 500 DH |

1. **0,30** : peu d'alertes inutiles, mais une panne sur quatre passe entre les mailles ; 84 500 DH de plus que l'option 3.
2. **Meilleur F1 (0,35)** : la meilleure moyenne rappel/précision, mais le F1 compte une panne ratée et une fausse
   alerte comme si elles coûtaient pareil ; c'est l'option la plus chère des trois (+111 000 DH).
3. **Le moins cher (0,15)** : deux fois plus d'alertes, mais deux fois moins de pannes ratées. Il est proche du seuil
   théorique `1 500 / (1 500 + 10 000) = 0,130`, ce qui montre que les probabilités du modèle sont assez bien calibrées.

## Décision
On retient **0,15** (`MAINTAI_THRESHOLD` par défaut dans `maintai/config.py`) : c'est le seuil le moins cher pour
l'atelier, avec les coûts ci-dessus. Le test `test_qualite_minimale_au_seuil_choisi` verrouille ce choix dans la CI :
rappel ≥ 0,85 et précision ≥ 0,45.

## Conséquences
- Pour 1 000 relevés, l'atelier reçoit **238 alertes** au lieu de 164 ; une sur deux est une vraie panne.
- Seules **17 pannes sur 136** sont encore ratées, au lieu de 34 : le rappel passe de 0,75 à 0,875.
- Le coût des erreurs baisse de **433 000 DH à 348 500 DH** (−84 500 DH, soit −20 %).
- Il faut que l'équipe puisse absorber environ 74 inspections de plus pour 1 000 relevés ; `/v1/explain` aide à les
  prioriser.
- À surveiller : si les coûts changent (`--cout-panne`, `--cout-alerte`) ou si les données dérivent, il faut relancer
  `python -m maintai.evaluation` et revoir cet ADR. Le seuil dépend aussi du calibrage du modèle : un nouveau modèle
  doit être réévalué avant d'être livré.
