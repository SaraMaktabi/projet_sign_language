# ADR 006 : un assistant qui cite les fiches du cours ; le LLM choisit des phrases, il ne les écrit pas

Date : 22/12/2026 · Auteurs : Malak Zahid, Sara Maktabi, Badreddine Iksi, Mouad Raji

## Contexte
L'assistant répond aux questions des débutants (« R vs U ? », « pourquoi la caméra ne voit pas ma main ? »).
Une position de doigt inventée apprendrait un faux signe. Il doit aussi marcher sans GPU, sans Internet,
et sans Ollama le jour de la démo.

## Options étudiées
1. **LLM qui rédige librement** : réponses naturelles ; mais un petit modèle local (1,5 milliard de
   paramètres) déforme les positions de doigts, et rien ne prouve d'où vient la réponse.
2. **RAG classique (TP8-TP9) : passages retrouvés + réponse rédigée avec sources** : réponses sourcées, mais
   le texte rédigé peut toujours s'écarter de la fiche.
3. **RAG extractif** : le LLM rend seulement les numéros (1 à 4) des phrases utiles, en JSON imposé par un
   schéma ; le serveur vérifie les numéros et affiche les phrases exactes du corpus.
4. **Sans LLM** : recherche seule, la fiche entière est affichée.

## Décision
Option 3, avec l'option 4 comme repli automatique :
- corpus : 63 fiches (24 lettres, 8 comparaisons, 10 mots à épeler, dépannage, bases) dans `corpus/` ;
- recherche : lettres et mots reconnus directement, sinon TF-IDF, combiné aux embeddings
  (`qwen3-embedding:0.6b`) quand l'index est chargé ;
- réponse : `qwen2.5:1.5b`, `temperature: 0`, sortie imposée par le schéma `AnswerDraft` ;
- les fiches de lettres, comparaisons et mots ne passent **jamais** par le LLM : leurs instructions sont
  affichées telles quelles ;
- numéro inventé, JSON invalide, Ollama absent ou en erreur → la fiche retrouvée est affichée (`mode: guide`) ;
  liste vide → « je ne trouve pas » (`mode: uncovered`).

## Conséquences
- Aucune phrase affichée ne sort du corpus : vérifié par `tests/test_securite_assistant.py` (réponse hors
  schéma, injection dans la question, question piégée sans rapport) et `tests/test_learning_assistant.py`.
- La question voyage comme une donnée JSON, jamais dans la consigne système.
- Coût : aucun appel payant ; un appel local de 20 s maximum par question, et aucun appel pour les questions
  sur une lettre, une comparaison ou un mot.
- **Limites** : réponses moins fluides qu'un texte rédigé ; les seuils de recherche ont été réglés à la main
  sur les questions des tests, sans jeu d'évaluation séparé (hit@k du TP8 à mesurer, voir ADR 002).
- L'adresse d'Ollama se règle avec `SIGN_LETTER_OLLAMA_URL` (`http://127.0.0.1:11434` par défaut).
  La version Docker n'utilise pas Ollama : l'assistant y affiche directement les fiches (option 4).
