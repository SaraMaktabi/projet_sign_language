# Fiche du modèle : MaintAI, prédiction de panne

Version : 1.0.0 · Date : 22/12/2026 · Équipe : Groupe 1 (MAKTABI Sara)

## Ce que fait le modèle
Le modèle reçoit un relevé de capteurs d'une machine (température, vibration, charge, heures de fonctionnement) et rend
une probabilité de panne entre 0 et 1, ainsi qu'une alerte si cette probabilité atteint le seuil. C'est une régression
logistique (scikit-learn) précédée d'une standardisation des variables (`StandardScaler`), dans un même `Pipeline`.
Le modèle ne décide rien : c'est le chef d'équipe qui décide d'inspecter, d'arrêter ou non la machine.

## Données
Les données sont **synthétiques** : elles sont générées par `python -m maintai.dataset` (graine 42), et non mesurées
dans un atelier réel. Il y a 5 000 relevés, avec quatre variables :
- `temperature_c` : température du moteur (°C) ;
- `vibration_mm_s` : vitesse de vibration (mm/s) ;
- `load_pct` : charge (% de la capacité nominale) ;
- `runtime_hours` : heures de fonctionnement cumulées (h).

La cible `failure` vaut 1 pour une panne, soit 13,6 % des relevés. Le découpage est de 80 % pour l'entraînement
(4 000 relevés) et de 20 % pour le test (1 000 relevés, dont 136 pannes). Il est stratifié sur la cible
(`random_state=42`).

## Performances
Sur le jeu de test (1 000 relevés), au seuil 0,15 :

| | Rappel | Précision | F1 | Exactitude |
|---|---|---|---|---|
| MaintAI (seuil 0,15) | 0,875 | 0,500 | 0,636 | 0,864 |
| « Jamais de panne » (baseline) | 0,000 | 0,000 | 0,000 | 0,864 |

L'exactitude est la même que celle de la baseline : elle ne prouve rien quand la panne est rare. La baseline ne voit
aucune panne, alors que le modèle en voit 119 sur 136. Il existe aussi deux mesures sans seuil : AUC ROC = 0,944 et
average precision = 0,760 (la baseline obtient 0,136).

## Seuil d'alerte
Seuil utilisé : 0,15

Le seuil est choisi par le coût (ADR 009, `docs/adr/009-seuil-par-le-cout.md`) : une panne ratée coûte 10 000 DH et
une fausse alerte 1 500 DH. Parmi les seuils de 0,05 à 0,95, 0,15 est le moins cher : 17 pannes ratées et 119 fausses
alertes, soit **348 500 DH pour 1 000 relevés**. L'ancien seuil 0,30 coûtait 433 000 DH, et le seuil du meilleur F1
(0,35) en coûtait 459 500. Le seuil théorique est 0,130. Ce seuil se change avec `MAINTAI_THRESHOLD`.

## Ce qui compte pour le modèle
L'ordre des variables est le même avec les deux méthodes :
- coefficients (effet d'un écart-type sur le logit) : `vibration_mm_s` 2,164 > `temperature_c` 1,370 > `load_pct` 1,248
  > `runtime_hours` 0,718 ;
- importance par permutation (baisse de l'average precision) : `vibration_mm_s` 0,519 > `temperature_c` 0,171 >
  `load_pct` 0,162 > `runtime_hours` 0,055.

Pour une alerte, `POST /v1/explain` rend la base (le logit d'un relevé moyen, −3,728) et la contribution exacte de
chaque variable (valeurs SHAP de la régression logistique), triées de la plus forte à la plus faible. Base +
contributions = le logit, qui redonne la probabilité de `/v1/predict`. Ces explications décrivent le modèle, et non la
cause physique de la panne.

## Limites
- **Données synthétiques** : la règle qui génère les pannes est connue et simple (presque linéaire). Les performances
  sur des machines réelles sont inconnues, et il faudra réentraîner puis réévaluer le modèle sur des données d'atelier.
- **Variables absentes** : le type de machine, l'historique de maintenance, la date de la dernière intervention, le
  bruit ou la pression ne sont pas pris en compte. Deux machines différentes avec les mêmes relevés reçoivent la même
  probabilité.
- **Hors des plages d'entraînement** : l'API accepte par exemple jusqu'à 50 mm/s ou 150 °C, mais l'entraînement n'a
  vu que des valeurs typiques (vibration rarement au-delà de 12 mm/s). Pour ces valeurs, le modèle extrapole sans
  garantie.
- **Un relevé isolé** : le modèle ne regarde pas l'évolution dans le temps (une vibration qui augmente vite).
- **Calibrage et coûts** : le seuil de 0,15 dépend des coûts supposés (10 000 / 1 500 DH) et du calibrage des
  probabilités. Si l'un des deux change, le seuil n'est plus optimal.
- Une précision de 0,50 signifie qu'**une alerte sur deux est fausse**.

## Usage prévu
Ce modèle sert d'aide à la priorisation des inspections de maintenance préventive : il signale les machines à
contrôler en priorité, et explique pourquoi. Il ne doit pas servir à arrêter automatiquement une machine sans contrôle
humain, à remplacer les procédures de sécurité (consignation, seuils constructeur), à évaluer le travail des
techniciens, ni être utilisé sur des machines ou des capteurs différents de ceux des données d'entraînement sans
nouvelle évaluation.
