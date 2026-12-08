# ADR 007 : taille des morceaux

Date : 08/12/2026 · Auteurs : Malak Zahid (G22)

## Contexte
La taille des morceaux influence la qualité de la recherche et la quantité de texte transmise au LLM. Nous avons comparé plusieurs tailles sur les 15 questions du jeu d’évaluation MaintAI.

## Options étudiées
1. **30 mots, chevauchement de 10** : 118 morceaux, indexation en 94 s, hit@1 = 0,53 (8/15) et hit@3 = 0,80 (12/15). Les morceaux sont courts, mais cette configuration a obtenu les scores les plus faibles.
2. **150 mots, chevauchement de 30** : 22 morceaux, indexation en 64 s, hit@1 = 0,67 (10/15) et hit@3 = 0,87 (13/15). C’est la meilleure configuration mesurée pour hit@1 et elle partage le meilleur hit@3.
3. **Référence : 60 mots, chevauchement de 15** : 55 morceaux, indexation en 112 s, hit@1 = 0,60 (9/15) et hit@3 = 0,87 (13/15).

## Décision
Nous retenons des morceaux de 150 mots avec un chevauchement de 30 mots. Dans nos essais, cette configuration a obtenu le meilleur hit@1 et un hit@3 égal au meilleur résultat mesuré, tout en ayant le temps d’indexation le plus court.

## Conséquences
Cette configuration facilite la recherche des réponses dans le top 3 et produit moins de morceaux à indexer. En revanche, les morceaux plus longs peuvent contenir du texte moins pertinent et transmettre davantage de contexte au LLM. Ces mesures proviennent d’un seul jeu d’essais ; il faudra réévaluer le choix si le corpus ou les questions changent.