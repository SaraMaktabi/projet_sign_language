# Compte rendu · TP10 : MaintAI 1.0, mesuré, expliqué, documenté

**Groupe :** 1  ·  **Membres :** MAKTABI SARA  ·  **Date :** 22/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP10.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP10`)

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
28 failed, 105 passed, 4 warnings in 26.20s
```

Le 28e échec (`tests/test_ci.py::test_workflow_works_in_the_project_folder`) venait du `ci.yml` de la racine, qui pointait encore vers `TPs/TP_9`. Après avoir déplacé le `ci.yml` du TP10 à la racine (avec `working-directory: TPs/TP_10`, le dossier de notre dépôt), on obtient les 27 échecs attendus.

## 2. Sprint 1 : mesurer, puis choisir le seuil par le coût

**Prédiction.** Avec une panne ratée à 10 000 DH et une fausse alerte à 1 500 DH, le seuil le moins cher sera-t-il plus haut ou plus bas que 0,3 ? Pourquoi ?

**Plus bas que 0,3.** Une panne ratée coûte presque 7 fois plus cher (10 000 DH) qu'une fausse alerte (1 500 DH) : il vaut mieux alerter plus souvent, quitte à déranger le technicien pour rien, que de laisser passer une panne. Si les probabilités sont justes, alerter vaut la peine dès que p × 10 000 > (1 − p) × 1 500, soit p > 1 500 / 11 500 ≈ 0,13. Je m'attends donc à un seuil entre 0,10 et 0,20.

Vos fonctions `matrice_confusion`, `metriques`, `cout`, `meilleur_seuil` et `seuil_theorique` :

```python
def matrice_confusion(y_vrai, proba, seuil: float) -> dict:
    """Les quatre cases : vrais positifs, faux positifs, faux négatifs, vrais négatifs."""
    # TP10 · sprint 1 : une alerte, c'est p >= seuil.
    #   alerte et panne (y == 1) : vp ; alerte sans panne : fp ; pas d'alerte mais panne : fn ; sinon : vn
    #   rendre {"vp": ..., "fp": ..., "fn": ..., "vn": ...}
    m = {"vp": 0, "fp": 0, "fn": 0, "vn": 0}
    for y, p in zip(y_vrai, proba):
        alerte = p >= seuil
        if alerte and y == 1:
            m["vp"] += 1
        elif alerte:
            m["fp"] += 1
        elif y == 1:
            m["fn"] += 1
        else:
            m["vn"] += 1
    return m


def metriques(m: dict) -> dict:
    """Rappel, précision et F1 à partir de la matrice ; 0 quand la division est impossible."""
    # TP10 · sprint 1 :
    #   rappel = vp / (vp + fn)        la part des pannes que le modèle voit
    #   précision = vp / (vp + fp)     la part des alertes qui sont de vraies pannes
    #   F1 = 2 × rappel × précision / (rappel + précision)
    #   0.0 quand le dénominateur vaut 0 ; chaque valeur arrondie à 3 chiffres
    vp, fp, fn = m["vp"], m["fp"], m["fn"]
    rappel = vp / (vp + fn) if vp + fn else 0.0
    precision = vp / (vp + fp) if vp + fp else 0.0
    f1 = 2 * rappel * precision / (rappel + precision) if rappel + precision else 0.0
    return {"rappel": round(rappel, 3), "precision": round(precision, 3), "f1": round(f1, 3)}


def cout(m: dict, cout_panne: float, cout_alerte: float) -> float:
    """Une panne ratée coûte cout_panne ; une fausse alerte coûte cout_alerte."""
    return m["fn"] * cout_panne + m["fp"] * cout_alerte


def meilleur_seuil(lignes: list[dict]) -> dict:
    """Le seuil de plus faible coût ; à coût égal, le plus haut (moins d'alertes)."""
    # TP10 · sprint 1 : min(lignes, key=...) avec une clé qui trie d'abord par coût, puis par seuil décroissant
    return min(lignes, key=lambda ligne: (ligne["cout"], -ligne["seuil"]))


def seuil_theorique(cout_panne: float, cout_alerte: float) -> float:
    """Le seuil qui minimise le coût si les probabilités du modèle sont justes (bien calibrées)."""
    # TP10 · sprint 1 : alerter vaut la peine quand p × cout_panne > (1 - p) × cout_alerte. Résolvez pour p.
    # p × cout_panne > (1 - p) × cout_alerte  <=>  p > cout_alerte / (cout_alerte + cout_panne)
    return cout_alerte / (cout_alerte + cout_panne)
```

Sortie de `python -m maintai.evaluation` :

```
 seuil   VP   FP   FN   VN  rappel précision     F1   coût (DH)
  0.05  132  229    4  635   0.971     0.366  0.531     383,500
  0.10  125  163   11  701   0.919     0.434  0.590     354,500
  0.15  119  119   17  745   0.875     0.500  0.636     348,500  <- le moins cher
  0.20  114   96   22  768   0.838     0.543  0.659     364,000
  0.25  108   78   28  786   0.794     0.581  0.671     397,000
  0.30  102   62   34  802   0.750     0.622  0.680     433,000
  0.35   98   53   38  811   0.721     0.649  0.683     459,500
  0.40   93   47   43  817   0.684     0.664  0.674     500,500
  0.45   87   37   49  827   0.640     0.702  0.669     545,500
  0.50   78   28   58  836   0.574     0.736  0.645     622,000
  0.55   72   22   64  842   0.529     0.766  0.626     673,000
  0.60   65   18   71  846   0.478     0.783  0.594     737,000
  0.65   62   15   74  849   0.456     0.805  0.582     762,500
  0.70   55   10   81  854   0.404     0.846  0.547     825,000
  0.75   49    5   87  859   0.360     0.907  0.516     877,500
  0.80   37    4   99  860   0.272     0.902  0.418     996,000
  0.85   33    2  103  862   0.243     0.943  0.386   1,033,000
  0.90   22    1  114  863   0.162     0.957  0.277   1,141,500
  0.95   13    0  123  864   0.096     1.000  0.174   1,230,000
Seuil théorique : 0.130 ; seuil mesuré le moins cher : 0.15
Pour l'adopter : python -m maintai.train --threshold 0.15
```

Prédiction vérifiée : le seuil le moins cher est 0,15, plus bas que 0,3 et proche du seuil théorique 0,13. Le seuil est mis par défaut dans `maintai/config.py` (`MAINTAI_THRESHOLD` = 0.15), puis le modèle est réentraîné (rappel 0,875, précision 0,5 au seuil 0,15).

| | Seuil 0,3 (avant) | Meilleur F1 | Le moins cher |
|---|---|---|---|
| seuil | 0,30 | 0,35 | 0,15 |
| rappel / précision | 0,750 / 0,622 | 0,721 / 0,649 | 0,875 / 0,500 |
| coût pour 1 000 relevés (DH) | 433 000 | 459 500 | 348 500 |

Pourquoi le seuil du meilleur F1 n'est-il pas le moins cher ?

Le F1 est la moyenne harmonique du rappel et de la précision : il compte une panne ratée (FN) et une fausse alerte (FP) comme si elles avaient le même poids. Or pour l'atelier, une panne ratée coûte 10 000 DH et une fausse alerte 1 500 DH. Au seuil du meilleur F1 (0,35), on rate 38 pannes (380 000 DH) pour économiser des fausses alertes qui ne coûtent presque rien. Au seuil 0,15, on rate seulement 17 pannes, en acceptant 66 fausses alertes de plus : 111 000 DH de moins que le meilleur F1, et 84 500 DH de moins que l'ancien seuil 0,30.

## 3. Sprint 2 : expliquer le modèle

Sortie de `python -m maintai.explain` :

```
Coefficients (effet d'un écart-type sur le logit) : {'temperature_c': 1.37, 'vibration_mm_s': 2.164, 'load_pct': 1.248, 'runtime_hours': 0.718}
Importance par permutation (baisse de l'average precision) : {'temperature_c': 0.171, 'vibration_mm_s': 0.519, 'load_pct': 0.162, 'runtime_hours': 0.055}
Relevé : {'temperature_c': 72.5, 'vibration_mm_s': 6.1, 'load_pct': 85.0, 'runtime_hours': 15000}
  base (relevé moyen) : -3.728
  vibration_mm_s   +3.125
  temperature_c    +1.733
  load_pct         +1.313
  runtime_hours    +0.619
  logit = +3.062  ->  probabilité 0.9553
  le modèle donne : 0.9553
```

L'ordre des variables (coefficients, puis permutation) est-il le même ? Est-il celui que vous attendiez en lisant `maintai/dataset.py` ?

**Prédiction (avant d'exécuter) :** dans `dataset.py`, le risque vaut 0,08 × (température − 60) + 0,6 × (vibration − 3) + 0,03 × (charge − 60) + 0,00008 × (heures − 10 000). Il faut multiplier chaque poids par l'écart-type de sa variable pour comparer les effets : vibration (gamma(2 ; 1,5), écart-type ≈ 2,1) donne 0,6 × 2,1 ≈ 1,27 ; température (écart-type 10) donne 0,08 × 10 = 0,8 ; charge (uniforme 20 à 100, écart-type ≈ 23) donne 0,03 × 23 ≈ 0,69 ; heures (uniforme 0 à 20 000, écart-type ≈ 5 770) donne 0,00008 × 5 770 ≈ 0,46. Ordre attendu : **vibration > température > charge > heures**.

**Résultat :** oui, l'ordre est le même avec les deux méthodes, et c'est celui que j'attendais : vibration (2,164 / 0,519) > température (1,370 / 0,171) > charge (1,248 / 0,162) > heures (0,718 / 0,055). Les coefficients sont environ 1,7 fois plus grands que mes calculs, car le modèle travaille sur l'échelle du logit et le bruit de la règle a un écart-type de 1, mais leurs rapports sont conservés. Dans la permutation, la vibration domine encore plus nettement : c'est elle qui fait le plus perdre d'average precision quand on la mélange.

Vos fonctions `importance_globale`, `contributions` et la route `/v1/explain` :

```python
def importance_globale(model) -> dict:
    """Le coefficient de chaque variable standardisée : l'effet d'un écart-type sur le logit."""
    # TP10 · sprint 2 : le classifieur est model.named_steps["clf"] ; ses coefficients sont dans clf.coef_[0],
    #   dans l'ordre de FEATURES. Rendre {variable: coefficient arrondi à 3 chiffres}.
    clf = model.named_steps["clf"]
    return {f: round(float(c), 3) for f, c in zip(FEATURES, clf.coef_[0])}


def contributions(model, releve: dict) -> dict:
    """Valeurs SHAP exactes d'un relevé, sur l'échelle du logit."""
    # TP10 · sprint 2 :
    #   1. z : le relevé standardisé, model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    #   2. la contribution de chaque variable : son coefficient × sa valeur standardisée
    #   3. base = clf.intercept_[0] ; logit = base + somme des contributions ; probabilité = 1 / (1 + e^(-logit))
    #   4. rendre {"base": ..., "contributions": {...}, "logit": ..., "probabilite": ...}
    #      contributions triées de la plus forte à la plus faible en valeur absolue ;
    #      base, contributions et logit arrondis à 3 chiffres, probabilité à 4
    clf = model.named_steps["clf"]
    z = model.named_steps["scale"].transform(pd.DataFrame([releve])[FEATURES])[0]
    contrib = {f: float(c * v) for f, c, v in zip(FEATURES, clf.coef_[0], z)}
    base = float(clf.intercept_[0])
    logit = base + sum(contrib.values())
    probabilite = 1 / (1 + math.exp(-logit))
    triees = dict(sorted(contrib.items(), key=lambda kv: abs(kv[1]), reverse=True))
    return {
        "base": round(base, 3),
        "contributions": {f: round(v, 3) for f, v in triees.items()},
        "logit": round(logit, 3),
        "probabilite": round(probabilite, 4),
    }


# maintai/api/main.py
@router.post("/explain", response_model=ExplicationOut)
def explain(reading: SensorReading) -> ExplicationOut:
    """TP10 : la probabilité, et ce que chaque variable y a contribué."""
    predictor = state.get("predictor")
    if predictor is None:
        raise HTTPException(
            status_code=503,
            detail="Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API",
        )
    e = contributions(predictor.model, reading.model_dump())
    return ExplicationOut(probabilite=e["probabilite"], base=e["base"], contributions=e["contributions"])
```

Un relevé de votre choix envoyé à `/v1/explain` (dans `/docs`), et ce que vous diriez au chef d'équipe en une phrase :

```
POST /v1/explain  (X-API-Key)
{"temperature_c": 68.0, "vibration_mm_s": 4.8, "load_pct": 70.0, "runtime_hours": 12000}

200
{
  "probabilite": 0.4894,
  "base": -3.728,
  "contributions": {
    "vibration_mm_s": 1.81,
    "temperature_c": 1.116,
    "load_pct": 0.514,
    "runtime_hours": 0.246
  }
}

POST /v1/predict  (même relevé)
{"failure_probability": 0.4894, "alert": true, "threshold": 0.15, "model_version": "2026-12-22T17:38:51Z"}
```

Vérification : −3,728 + 1,81 + 1,116 + 0,514 + 0,246 = −0,042, et sigmoïde(−0,042) = 0,4894, la même probabilité que `/v1/predict`.

Phrase au chef d'équipe : « La machine est signalée (49 % de risque, notre seuil est à 15 %) surtout à cause de sa vibration de 4,8 mm/s, puis de sa température de 68 °C ; commencez l'inspection par les roulements et l'équilibrage (procédure vibration), puis vérifiez le refroidissement. Le modèle dit ce qui l'a fait réagir, pas la cause physique : c'est au technicien de la confirmer. »

## 4. Sprint 3 : tester le comportement, documenter, livrer

Vos tests de `tests/test_comportement.py` :

```python
@pytest.mark.parametrize("variable", FEATURES)
def test_plus_d_usure_ne_fait_jamais_baisser_le_risque(model, variable):
    # Partir de NORMAL, augmenter seulement `variable` de HAUSSES[variable] : la probabilité doit monter.
    plus_use = {**NORMAL, variable: NORMAL[variable] + HAUSSES[variable]}
    assert proba(model, plus_use) > proba(model, NORMAL)


def test_l_ordre_des_champs_ne_change_rien(model):
    # Le même relevé, avec ses champs dans l'ordre inverse : la même probabilité (pytest.approx).
    inverse = dict(reversed(list(NORMAL.items())))
    assert list(inverse) != list(NORMAL)
    assert proba(model, inverse) == pytest.approx(proba(model, NORMAL))


def test_une_machine_tres_usee_declenche_une_alerte(model):
    # 85 °C, 9 mm/s, 95 % de charge, 19 000 h : la probabilité doit atteindre le seuil de get_settings().
    use = {"temperature_c": 85.0, "vibration_mm_s": 9.0, "load_pct": 95.0, "runtime_hours": 19000}
    assert proba(model, use) >= get_settings().threshold
```

Classez les fichiers de `tests/` par niveau (un fichier peut apparaître deux fois) :

| Niveau | Fichiers |
|---|---|
| données (colonnes attendues, fichier refusé, découpage stratifié) | `test_data.py` (3), `test_monitoring.py` (6, dérive des données) : 9 tests |
| modèle (meilleur que la baseline, qualité minimale, direction, invariance, explications) | `test_train.py` (3), `test_tracking.py` (5), `test_evaluation.py` (9), `test_explain.py` (6), `test_comportement.py` (7) : 30 tests |
| API (une requête HTTP, son code et sa réponse : 200, 401, 403, 422, 503) | `test_api.py` (7), `test_security.py` (5), `test_assistant_api.py` (10), `test_explain_api.py` (4) : 26 tests |
| client et interface (le client Python, l'application Streamlit) | `test_client.py` (3), `test_ui.py` (3), `test_cli.py` (2) : 8 tests |
| RAG et LLM (recherche, réponses citées, injections, avec un faux LLM) | `test_rag.py` (13), `test_answer.py` (8), `test_llm.py` (10), `test_securite_rag.py` (10) : 41 tests |
| livraison (paquet, Docker, CI, fiche du modèle) | `test_package.py` (2), `test_docker.py` (6), `test_ci.py` (6), `test_model_card.py` (5) : 19 tests |

La fiche `docs/model_card.md` est remplie (`tests/test_model_card.py` passe) : oui / non.

**Oui.** Les 5 tests de `test_model_card.py` passent. La fiche donne « Version : 1.0.0 » et « Seuil utilisé : 0,15 », les mêmes valeurs que `maintai/__init__.py` et `maintai/config.py`. Résultat final de `python -m pytest` : **133 passed, 4 warnings in 24.64s**.

Le tag `v1.0.0` et l'image publiée sur `ghcr.io` (lien) :

`__version__ = "1.0.0"` dans `maintai/__init__.py`, puis `pip install -e .` à nouveau. L'image du `compose.yaml` est passée à `maintai:1.0.0`. Le tag `v1.0.0` est à poser après la fusion de la pull request : `git tag v1.0.0` puis `git push --tags`. La CI publie alors `ghcr.io/saramaktabi/maintai:v1.0.0`.

## 5. Décision : l'ADR 009 « le seuil par le coût »

Copiez `docs/adr/000-modele.md` en `docs/adr/009-seuil-par-le-cout.md`. Les coûts retenus, le seuil choisi, ce qu'il coûte et ce qu'il change pour l'atelier (nombre d'alertes, pannes encore ratées).

Voir `docs/adr/009-seuil-par-le-cout.md`.

- **Coûts retenus :** 10 000 DH pour une panne ratée (FN), 1 500 DH pour une fausse alerte (FP).
- **Seuil choisi : 0,15** (le moins cher des 19 seuils testés ; le seuil théorique est 0,130).
- **Ce qu'il coûte :** 17 × 10 000 + 119 × 1 500 = **348 500 DH pour 1 000 relevés**, contre 433 000 DH à 0,30 (−84 500 DH, −20 %) et 459 500 DH au meilleur F1 (0,35).
- **Pour l'atelier :** 238 alertes pour 1 000 relevés au lieu de 164 (environ 74 inspections de plus), dont une sur deux est une vraie panne (précision 0,50). En échange, seules 17 pannes sur 136 passent encore entre les mailles au lieu de 34 (rappel 0,875 au lieu de 0,750). Le test `test_qualite_minimale_au_seuil_choisi` garde ce choix dans la CI (rappel ≥ 0,85, précision ≥ 0,45).

## 6. Questions de compréhension

1. Le modèle a une exactitude de 0,864, exactement comme la méthode qui ne prédit jamais de panne. Est-il inutile ?

   Non. L'exactitude ne veut rien dire quand la panne est rare (13,6 %) : « jamais de panne » obtient 0,864 sans voir une seule panne (rappel 0). Le modèle, au seuil 0,15, voit 119 pannes sur 136 (rappel 0,875). Son AUC est de 0,944 et son average precision de 0,76, contre 0,136 pour le hasard. Il échange de bonnes réponses « pas de panne » contre des pannes détectées, et c'est exactement ce que veut l'atelier : il coûte 348 500 DH pour 1 000 relevés, contre 1 360 000 DH (136 × 10 000) pour la baseline.
2. Un collègue propose le seuil 0,5 « parce que c'est le milieu ». Que lui répondez-vous, chiffres à l'appui ?

   0,5 ne serait le bon seuil que si les deux erreurs coûtaient pareil. Avec 10 000 DH par panne ratée et 1 500 DH par fausse alerte, le seuil théorique est 1 500 / 11 500 = 0,13. À 0,5, on rate 58 pannes sur 136 (rappel 0,574), pour un coût de 622 000 DH pour 1 000 relevés. À 0,15, on n'en rate que 17, pour 348 500 DH : le seuil 0,5 coûte 273 500 DH de plus (+78 %).
3. Pour ce modèle, base + contributions = logit. Pourquoi ce calcul exact ne marcherait-il pas tel quel pour une forêt aléatoire ?

   La régression logistique est additive sur l'échelle du logit : logit = intercept + Σ coefficient × valeur standardisée. Chaque variable a donc un effet propre, qui ne dépend pas des autres. Une forêt aléatoire n'a ni coefficients ni intercept : elle fait une moyenne d'arbres de décisions, avec des seuils et des interactions entre variables (l'effet de la vibration peut dépendre de la température). « Coefficient × valeur » n'y a pas de sens. Il faut alors calculer les valeurs SHAP par la théorie des jeux (moyenne des contributions marginales sur les coalitions de variables), avec TreeSHAP (exact pour les arbres, avec la bibliothèque `shap`), ou les approcher avec KernelSHAP ou LIME.
4. Un test de comportement échoue après un nouvel entraînement, alors que tous les tests unitaires passent. Que s'est-il probablement passé ?

   Le code est correct, mais **le modèle appris a changé de comportement**. Par exemple, les données d'entraînement ont changé (nouvelles données, dérive, autre graine, colonnes inversées ou mal étiquetées), si bien que le modèle a appris une relation fausse (un coefficient devenu négatif : plus de vibration ferait baisser le risque). Ou bien les hyperparamètres (régularisation C, type de modèle) ou le seuil ont changé, et la qualité minimale n'est plus atteinte au seuil choisi. Les tests unitaires vérifient la mécanique du code ; les tests de comportement vérifient ce que le modèle a appris. Il ne faut pas livrer ce modèle : il faut regarder les données et les métriques dans MLflow, et comparer avec le modèle précédent.


