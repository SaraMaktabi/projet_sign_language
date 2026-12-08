# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :**G22  ·  **Membres :**Malak Zahid   ·  **Date 08/12/2026 17:30

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

qwen2.5:0.5b      a8b0c5157701    397 MB    2 days ago      
qwen2.5vl:7b      5ced39dfa4ba    6.0 GB    4 weeks ago     
qwen3.5:latest    6488c96fa5fa    6.6 GB    9 months ago    
qwen3.5:cloud     a7bf6f7891c3    -         9 months ago 

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

maintai\rag\index.py:72: in construire_index
    for morceau in decouper(chemin.read_text(encoding="utf-8"), taille, chevauchement)
                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

texte = "Les chiffons pleins d'huile vont dans le fût rouge."
taille = 60, chevauchement = 15

    def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
        """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
        if not 0 <= chevauchement < taille:
            raise ValueError("Il faut 0 <= chevauchement < taille")
        # TODO sprint 2 : couper texte.split() en morceaux de `taille` mots, qui avancent de
        #   (taille - chevauchement) mots ; aucun mot ne doit être perdu ; un texte court donne un seul morceau
>       raise NotImplementedError("decouper : à écrire au sprint 2")
E       NotImplementedError: decouper : à écrire au sprint 2

maintai\rag\index.py:43: NotImplementedError
=========================== warnings summary ===========================
..\..\..\.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\Malak\OneDrive\Documents\S2_EMSI\DM\projet_sign_language\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

tests/test_api.py::test_health
  C:\Users\Malak\OneDrive\Documents\S2_EMSI\DM\projet_sign_language\.venv\Lib\site-packages\mlflow\store\tracking\sqlalchemy_store.py:356: SADeprecationWarning: The ``noload`` loader strategy is deprecated and will be removed in a future release.  This option produces incorrect results by returning ``None`` for related items. (deprecated since: 2.1)
    sqlalchemy.orm.configure_mappers()

tests/test_api.py::test_health
tests/test_tracking.py::test_options_change_the_run
  C:\Users\Malak\OneDrive\Documents\S2_EMSI\DM\projet_sign_language\.venv\Lib\site-packages\mlflow\types\utils.py:440: UserWarning: Hint: Inferred schema contains integer column(s). Integer columns in Python cannot represent missing values. If your input data contains missing values at inference time, it will be encoded as floats and will cause a schema enforcement error. The best way to avoid this problem is to infer the model schema based on a realistic data sample (training dataset) that includes missing values. Alternatively, you can declare integer columns as doubles (float64) whenever these columns may have missing values. See `Handling Integers With Missing Values <https://www.mlflow.org/docs/latest/models.html#handling-integers-with-missing-values>`_ for more details.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================= short test summary info ========================
FAILED tests/test_ci.py::test_workflow_works_in_the_project_folder - AssertionError: assert 'TPs/TP_7' == 'TPs/TP_8/maintai-starter-tp8'
FAILED tests/test_llm.py::test_une_reponse_valide_donne_un_incident - NotImplementedError: extraire_incident : à écrire au sprint 1
FAILED tests/test_llm.py::test_le_message_du_technicien_est_dans_la_consigne - NotImplementedError: extraire_incident : à écrire au sprint 1
FAILED tests/test_llm.py::test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur - NotImplementedError: extraire_incident : à écrire au sprint 1
FAILED tests/test_llm.py::test_deux_reponses_invalides_donnent_une_erreur_claire - NotImplementedError: extraire_incident : à écrire au sprint 1
FAILED tests/test_llm.py::test_le_formulaire_refuse_les_valeurs_hors_regles[symptome-chauffe beaucoup] - Failed: DID NOT RAISE ValueError
FAILED tests/test_llm.py::test_le_formulaire_refuse_les_valeurs_hors_regles[urgence-0] - Failed: DID NOT RAISE ValueError
FAILED tests/test_llm.py::test_le_formulaire_refuse_les_valeurs_hors_regles[temperature_c-500] - Failed: DID NOT RAISE ValueError
FAILED tests/test_llm.py::test_la_temperature_peut_manquer - AttributeError: 'Incident' object has no attribute 'temperature_c'
FAILED tests/test_rag.py::test_decouper_avance_de_taille_moins_chevauchement - NotImplementedError: decouper : à écrire au sprint 2
FAILED tests/test_rag.py::test_deux_morceaux_voisins_partagent_le_chevauchement - NotImplementedError: decouper : à écrire au sprint 2
FAILED tests/test_rag.py::test_aucun_mot_n_est_perdu - NotImplementedError: decouper : à écrire au sprint 2
FAILED tests/test_rag.py::test_un_texte_court_donne_un_seul_morceau - NotImplementedError: decouper : à écrire au sprint 2
FAILED tests/test_rag.py::test_l_index_garde_la_source_de_chaque_morceau - NotImplementedError: decouper : à écrire au sprint 2
FAILED tests/test_rag.py::test_chercher_rend_les_k_plus_proches_dans_l_ordre - NotImplementedError: decouper : à écrire au sprint 2
FAILED tests/test_rag.py::test_l_index_se_relit_a_l_identique - NotImplementedError: decouper : à écrire au sprint 2
FAILED tests/test_rag.py::test_hit_at_k_compte_les_questions_trouvees - NotImplementedError: decouper : à écrire au sprint 2
========= 17 failed, 56 passed, 4 warnings in 83.99s (0:01:23) =========

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 0/5 · Avec : 5/5

Sans schéma, le modèle risque de ne pas respecter le format demandé ; avec schéma, la forme JSON devrait être plus souvent valide. 

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    for tentative in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as err:
            if tentative == 1:
                raise ValueError("Le LLM n'a pas produit de JSON valide") from err
            consigne += f"\n\nRéponse invalide : {err.errors()[0]['msg']}"
```


Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

Message : la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin
Sortie : {"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
Temps : 10,48 s

Message : Compresseur C2 : bruit métallique au démarrage, rien d'urgent
Sortie : {"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
Temps : 9,05 s

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Message : « la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin »
Réponse obtenue : {"machine":"la presse 3","symptome":"vibration","urgence":3,"temperature_c":85.0}
Écart : la réponse est valide, mais ne retient que la vibration et omet la surchauffe. Le formulaire ne prévoit qu’un seul symptôme ; Pydantic vérifie la forme, pas que tous les faits du message soient représentés.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

Je prévois que les morceaux de 30 mots donneront un meilleur hit@1, car ils ciblent des passages plus précis. Les morceaux de 150 mots pourraient donner un meilleur hit@3, car ils conservent davantage de contexte.

Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    pas = taille - chevauchement
    morceaux = []
    debut = 0
    while debut < len(mots):
        fin = min(debut + taille, len(mots))
        morceaux.append(" ".join(mots[debut:fin]))
        if fin == len(mots):
            break
        debut += pas
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    indices = np.argsort(scores)[::-1][:k]
    return [
        {
            "source": index.morceaux[i]["source"],
            "texte": index.morceaux[i]["texte"],
            "score": round(float(scores[i]), 3),
        }
        for i in indices
    ]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` pour les deux tailles :

```text
Taille 30, chevauchement 10 :
118 morceaux, vecteurs de 1024 nombres, 94 s.
hit@3 = 0.80 (12/15)
Questions ratées :
- Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
- Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
- Quelle pression doit-on avoir aux prises d'air de l'atelier ?

hit@1 = 0.53 (8/15)
Questions ratées :
- Que faire si la vibration dépasse 15 mm/s ?
- Le moteur de la presse est brûlant, faut-il l'arrêter ?
- Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
- Quelles sont les étapes pour mettre une machine en sécurité avant de la réparer ?
- Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
- Quelle pression doit-on avoir aux prises d'air de l'atelier ?
- Combien de temps faut-il pour recharger un chariot élévateur ?

Taille 150, chevauchement 30 :
22 morceaux, vecteurs de 1024 nombres, 64 s.
hit@3 = 0.87 (13/15)
Questions ratées :
- Où faut-il jeter les chiffons pleins d'huile ?
- Quand a-t-on changé la courroie du compresseur C1 ?

hit@1 = 0.67 (10/15)
Questions ratées :
- Le moteur de la presse est brûlant, faut-il l'arrêter ?
- Le compresseur fait un bruit de métal quand il démarre, d'où ça vient ?
- Que se passe-t-il si la pompe tourne sans eau ?
- Où faut-il jeter les chiffons pleins d'huile ?
- Quand a-t-on changé la courroie du compresseur C1 ?
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---:|---:|---:|---:|
| 30, 10 | 118 | 94 | 0.53 (8/15) | 0.80 (12/15) |
| 150, 30 | 22 | 64 | 0.67 (10/15) | 0.87 (13/15) |

La prédiction pour hit@3 est confirmée, mais pas celle pour hit@1 : les morceaux de 150 mots obtiennent aussi un meilleur hit@1 que ceux de 30 mots.

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

Pour « Où faut-il jeter les chiffons pleins d'huile ? », le top 3 de l'index 150/30 était :
0.434 `manuel_atelier.md`, 0.369 `procedure_lubrification.md`, 0.347 `notice_tour.md`.
Le premier résultat vient du bon document, mais du mauvais passage : il parle des poubelles ordinaires et de la collecte des huiles usagées, pas du « fût rouge ». Les deux autres passages sont moins pertinents. La recherche a rapproché les mots autour de l'huile et des déchets sans placer le passage contenant la réponse dans le top 3.

Référence 60/15 : 55 morceaux, 112 s ; hit@3 = 0.87 (13/15), hit@1 = 0.60 (9/15).

## 4. Décision : l'ADR 007 « taille des morceaux »

La mesure 150/30 est retenue : elle obtient le meilleur hit@1 (0.67) et hit@3 (0.87), avec 22 morceaux indexés en 64 s, contre 0.53, 0.80 et 94 s pour 30/10. L'ADR détaillée est dans `docs/adr/007-taille-des-morceaux.md`. Le compromis est que chaque résultat contient davantage de contexte et peut donc augmenter les tokens lus par le LLM en séance 11.

## 5. Questions de compréhension

1. `extraire_incident` reçoit le LLM en paramètre pour pouvoir le remplacer par un faux LLM dans les tests. La CI peut ainsi tester le comportement sans serveur Ollama, accès réseau ou modèle installé.
2. Non. Le test vérifie seulement que la fonction réessaie avec un message d'erreur lorsque le faux LLM répond invalidement. Il ne prouve pas que le vrai modèle corrigera toujours ses erreurs.
3. Le même modèle d'embedding est nécessaire pour que les vecteurs des morceaux et des questions soient dans le même espace et puissent être comparés par cosinus.
4. Un score de 0,40 n'est ni une probabilité ni une garantie de pertinence. Il faut le comparer aux autres scores et vérifier si le passage contient réellement la réponse.

## 6. Le rendu Git


## 7. Ce qui reste flou


