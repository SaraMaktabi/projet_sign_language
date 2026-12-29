# ADR 004 : des comptes avec cookie de session plutôt qu'une clé API

Date : 22/12/2026 · Auteurs : Malak Zahid, Sara Maktabi, Badreddine Iksi, Mouad Raji

## Contexte
Au TP2, l'API était protégée par une clé partagée (`X-API-Key`). Sign Letter est utilisée directement dans
un navigateur par des apprenants : une clé placée dans le JavaScript serait lisible par tous. Le besoin réel
est de retrouver **sa** progression, pas d'interdire l'accès à la reconnaissance.

## Options étudiées
1. **Clé API (TP2)** : simple et testée en cours ; mais une clé livrée au navigateur n'est plus secrète, et
   elle n'identifie personne.
2. **Comptes + cookie de session** : identifie l'apprenant ; demande de stocker des mots de passe et de se
   protéger des requêtes envoyées par un autre site.
3. **Service d'identité externe (Google, etc.)** : rien à stocker, mais dépendance à un service tiers et
   à Internet pour une démo locale.

## Décision
Option 2, avec les protections suivantes (toutes testées dans `tests/test_accounts.py`) :
- mots de passe hachés avec **argon2** ; un email inconnu est vérifié contre un faux hash, pour que la
  réponse (et sa durée) ne révèle pas quels emails ont un compte ;
- jeton de session aléatoire (`secrets.token_urlsafe(32)`), **stocké haché** (SHA-256) en base ;
- cookie `HttpOnly` (illisible par le JavaScript), `SameSite=Strict`, `Secure` en HTTPS ;
- les routes qui modifient la session refusent un en-tête `Origin` étranger (**403**) ;
- **pas de CORS** : le front est servi par la même application, donc aucune autre origine n'est autorisée.

La reconnaissance et l'assistant restent ouverts aux invités : la progression d'un invité est gardée dans le
navigateur, puis rattachée au compte à l'inscription.

## Conséquences
- La base `data/accounts.sqlite3` est locale et exclue de Git et du zip.
- `/predict`, `/predict/landmarks` et `/ask` ne sont pas protégés : en ligne, il faudrait une limite de
  débit, surtout pour `/ask` qui appelle un LLM.
- Mot de passe de 8 caractères minimum (voir ADR 002) : point à revoir avant une mise en ligne.
