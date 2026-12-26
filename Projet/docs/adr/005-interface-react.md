# ADR 005 : une interface React servie par FastAPI, plutôt que Streamlit

Date : 22/12/2026 · Auteurs : Malak Zahid, Sara Maktabi, Badreddine Iksi, Mouad Raji

## Contexte
L'apprenant doit filmer sa main en direct, voir la lettre ajoutée à son message, et passer d'un exercice à
l'autre sans attendre. Le TP3 comparait une page HTML/JavaScript et Streamlit.

## Options étudiées
1. **Streamlit (TP3)** : rapide à écrire en Python, idéal pour une démo de données ; mais il réexécute tout
   le script à chaque interaction, et la webcam en continu demande un composant externe.
2. **Page HTML + JavaScript seule (TP2)** : légère, mais l'état (exercice, message, progression, compte)
   devient vite difficile à tenir sans structure.
3. **React compilé par Vite, servi par FastAPI** : composants réutilisables (`PhotoInput` sert à Practice et
   à Spell), webcam via `getUserMedia`, une étape de compilation en plus (Node.js).

## Décision
Option 3. Le mode webcam (une image toutes les 550 ms, vote sur 3 images, voir ADR 002) n'est pas réaliste
avec un script relancé à chaque clic. Une fois compilé (`npm run build`), le front est un dossier statique
que FastAPI sert sur la même origine que l'API (ADR 004).

## Conséquences
- Il faut Node.js 22.12+ pour compiler ; l'exécution n'en a plus besoin.
- Pendant le développement, `npm run dev` relaie `/predict`, `/ask` et `/auth` vers l'API (proxy Vite).
- Pas de tests automatiques du front : les messages affichés pour 400/422/503 sont vérifiés à la main.
  Les codes eux-mêmes sont testés côté API.
