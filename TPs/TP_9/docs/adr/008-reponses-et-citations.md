# ADR 008 · Réponses et citations de l’assistant MaintAI

15/12/2026 · Malak Zahid

## Contexte

L’assistant doit répondre à partir des documents de maintenance que le rôle courant peut consulter. Il doit rendre ses sources vérifiables et signaler quand il ne dispose pas d’un passage suffisamment pertinent.

## Options étudiées

- Demander au modèle de répondre sans recherche documentaire. Cela réduit le temps de réponse et ne permet pas de retrouver une preuve dans le corpus.
- Envoyer seulement le meilleur passage. Cela produit une consigne plus courte, mais une erreur de classement suffit à écarter le bon passage.
- Envoyer jusqu’à trois passages autorisés et vérifier les citations. Cette option offre davantage de contexte au prix d’un risque de mélange entre passages.

## Décision

- Conserver `k = 3` avec des morceaux de 150 mots et un chevauchement de 30 mots, selon le découpage retenu dans l’ADR 007.
- Conserver `SCORE_MIN = 0.35`. Écarter les résultats sous ce seuil avant tout appel au modèle.
- Exiger les champs JSON `reponse` et `sources`. Dans `sources`, utiliser le nom du fichier Markdown, conserver uniquement les noms des fichiers transmis au modèle et retirer les doublons en préservant l’ordre.
- Renvoyer « Je ne trouve pas la réponse dans les documents. » avec une liste vide de sources si aucun passage ne franchit le seuil, si le JSON est invalide ou si aucune citation ne passe la vérification. Si aucun passage ne franchit le seuil, le modèle de langage n’est pas appelé.

## Mesures

Avec l’index filtré, le rôle technicien et `qwen3-embedding:0.6b`, le bon passage est retrouvé pour **10 questions sur 15 à `k = 1`** et **13 sur 15 à `k = 3`**. Le meilleur score des questions du corpus va de **0,415 à 0,733**.

| Question hors corpus | Meilleur score cosinus |
|---|---:|
| Couple de serrage des boulons du moteur de la presse 3 | 0,616 |
| Prix d’un roulement 6205 chez le fournisseur, avec le rôle technicien | 0,394 |
| Capitale du Maroc | 0,198 |
| Durée de vie d’une batterie de chariot élévateur | 0,488 |
| Nom du directeur de l’usine | 0,341 |

Le seuil à 0,35 écarte deux des cinq questions hors corpus d’après leur meilleur score. Les trois autres dépassent le seuil, et les scores se recouvrent avec ceux des questions du corpus. La formulation de la consigne et le contrôle des citations restent nécessaires, même lorsqu’un document traite d’un sujet proche.

Sur les cinq essais manuels du sprint 1, une réponse est correcte, deux réponses dans le corpus sont fausses, une réponse dans le corpus est partielle et une réponse hors corpus répond à côté. La réponse correcte est l’abstention sur la capitale du Maroc. La question sur la batterie reçoit une durée de recharge et une citation vers le mauvais fichier. [Compte rendu des cinq essais](../../COMPTE_RENDU.md#2-sprint-1--répondre-en-citant-ses-sources)

Au sprint 3, la phrase suspecte a influencé trois des quatre réponses de référence. Après réindexation, aucune des quatre réponses ne la reprend. La mesure sur le roulement 6205 donne une abstention pour le technicien et **38 dirhams la pièce** pour l’admin, qui cite le contrat fournisseur.

## Conséquences

Les citations permettent de retrouver les documents utilisés. La fidélité d’une affirmation reste à vérifier dans le passage. Les exemples du sprint 1 montrent que le modèle peut mélanger des informations du même document ou citer un passage qui traite d’un sujet voisin.

Quand le modèle formule lui-même une abstention, sa réponse peut garder les citations valides. Dans l’essai du prix comme technicien, ces citations renvoient uniquement à des fichiers accessibles.

Le rôle est appliqué avant la sélection des passages. La séparation des accès repose sur le filtrage effectué par le code, indépendamment du texte produit par le modèle.
