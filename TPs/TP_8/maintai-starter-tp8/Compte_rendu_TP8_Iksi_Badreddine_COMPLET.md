# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** G22  ·  **Membres :** Iksi Badreddine  ·  **Date :** 08/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` :

```text
iksi@Iksis-Mac ~ % ollama list
NAME                ID              SIZE      MODIFIED
qwen3:14b-q4_K_M    bdbd181c33f2    9.3 GB    9 days ago
qwen2.5vl:3b        fb90415cde1e    3.2 GB    3 weeks ago
qwen3:8b            500a1f067a9f    5.2 GB    7 months ago
qwen3.5:cloud       a7bf6f7891c3    -         8 months ago
iksi@Iksis-Mac ~ %
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```text
========= 17 failed, 56 passed, 4 warnings in 58.41s =========
```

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

```text
Message : la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin
Sortie : {"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
Temps : 8,64 s

Message : Compresseur C2 : bruit métallique au démarrage, rien d'urgent
Sortie : {"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
Temps : 7,91 s
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Message : « la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin »

Réponse obtenue :
```json
{"machine":"la presse 3","symptome":"vibration","urgence":3,"temperature_c":85.0}
```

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
118 morceaux, vecteurs de 1024 nombres, 57 s.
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
22 morceaux, vecteurs de 1024 nombres, 31 s.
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
| 30, 10 | 118 | 57 | 0.53 (8/15) | 0.80 (12/15) |
| 150, 30 | 22 | 31 | 0.67 (10/15) | 0.87 (13/15) |

La prédiction pour hit@3 est confirmée, mais pas celle pour hit@1 : les morceaux de 150 mots obtiennent aussi un meilleur hit@1 que ceux de 30 mots.

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

Pour « Où faut-il jeter les chiffons pleins d'huile ? », le top 3 de l'index 150/30 était :

```text
0.434 manuel_atelier.md
0.369 procedure_lubrification.md
0.347 notice_tour.md
```

Le premier résultat vient du bon document, mais du mauvais passage : il parle des poubelles ordinaires et de la collecte des huiles usagées, pas du « fût rouge ». Les deux autres passages sont moins pertinents. La recherche a rapproché les mots autour de l'huile et des déchets sans placer le passage contenant la réponse dans le top 3.

Référence 60/15 : 55 morceaux, 43 s ; hit@3 = 0.87 (13/15), hit@1 = 0.60 (9/15).

## 4. Décision : l'ADR 007 « taille des morceaux »

La mesure 150/30 est retenue : elle obtient le meilleur hit@1 (0.67) et hit@3 (0.87), avec 22 morceaux indexés en 31 s, contre 118 morceaux en 57 s pour 30/10, avec un hit@1 de 0.53 et un hit@3 de 0.80. L'ADR détaillée est dans `docs/adr/007-taille-des-morceaux.md`. Le compromis est que chaque résultat contient davantage de contexte et peut donc augmenter les tokens lus par le LLM en séance 11.

## 5. Questions de compréhension

1. `extraire_incident` reçoit le LLM en paramètre pour pouvoir le remplacer par un faux LLM dans les tests. La CI peut ainsi tester le comportement sans serveur Ollama, accès réseau ou modèle installé.

2. Non. Le test vérifie seulement que la fonction réessaie avec un message d'erreur lorsque le faux LLM répond invalidement. Il ne prouve pas que le vrai modèle corrigera toujours ses erreurs.

3. Le même modèle d'embedding est nécessaire pour que les vecteurs des morceaux et des questions soient dans le même espace et puissent être comparés par cosinus.

4. Un score de 0,40 n'est ni une probabilité ni une garantie de pertinence. Il faut le comparer aux autres scores et vérifier si le passage contient réellement la réponse.

