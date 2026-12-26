# ADR 003 : une API FastAPI qui reçoit la photo en fichier et répond par des codes HTTP distincts

Date : 22/12/2026 · Auteurs : Malak Zahid, Sara Maktabi, Badreddine Iksi, Mouad Raji

## Contexte
Le navigateur doit envoyer une photo (upload ou image de la webcam toutes les 550 ms en mode Spell) et
savoir, sans lire un message, si l'image est illisible, si aucune main n'est visible ou si le serveur est
en panne : l'interface n'affiche pas le même conseil dans les trois cas.

## Options étudiées
1. **Photo en `multipart/form-data` (champ `file`)** : format natif d'un `<input type="file">` et d'un
   `canvas.toBlob()`, pas de surcoût ; FastAPI valide la présence du champ (422 sinon).
2. **Photo en base64 dans un JSON** : un seul format pour toutes les routes, mais +33 % de taille et un
   décodage de plus.
3. **Toujours 200 avec un champ `error`** : simple côté serveur, mais le client doit lire chaque corps,
   et `/docs` ne montre plus les cas d'échec.

## Décision
Option 1, avec un code par situation, déclaré dans `/docs` :

| Code | Quand | Ce qu'affiche l'interface |
|---|---|---|
| 200 | lettre reconnue | la lettre |
| 400 | fichier vide, tronqué, ou pas une image | « Couldn't read that image. Try a JPEG or PNG. » |
| 422 | image lisible mais aucune main détectée, ou champ `file` absent | conseil de cadrage + question préparée pour l'assistant |
| 503 | modèle SVM absent du serveur | « The recognition model is unavailable. » |

Le front React compilé est servi par la même application FastAPI (`app/dist` monté sur `/`) : une seule
commande à lancer, une seule origine (voir ADR 004).

## Conséquences
- `tests/test_api.py` et `tests/test_casser.py` vérifient chaque code ; un fichier vide renvoyait 500
  (OpenCV plante sur un tampon vide) : corrigé et testé.
- **Pas de préfixe `/v1`** : changer le format d'une réponse casserait le front. Acceptable tant que le front
  et l'API sont livrés ensemble ; à ajouter si un autre client apparaît.
- **Pas de limite de taille** sur l'upload : une photo de plusieurs dizaines de Mo est lue en mémoire.
  À ajouter (413) avant une mise en ligne publique.
- Le front monté sur `/` reçoit les GET inconnus : `GET /predict` rend 404 et non 405.
