# ADR 006 : publier l'image et deployer le modele separement

Date : 01/12/2026 - Auteure : Sara Maktabi

## Contexte

MaintAI doit pouvoir etre installe et mis a jour sur un autre PC sans y installer Python ni y copier le code source. Le modele, plus frequemment reentraine et potentiellement volumineux, doit rester independant de l'image applicative.

## Options etudiees

1. Construire l'image directement sur le PC de deploiement : simple au depart, mais exige le code source et rend les installations moins reproductibles.
2. Inclure le modele dans chaque image : deploiement autonome, mais reconstruction et transfert de l'image a chaque reentrainement.
3. Publier l'image dans GHCR et fournir le modele comme artefact CI : versions explicites, image reutilisable et retour arriere rapide, au prix de deux artefacts a gerer.

## Decision

La CI publie l'image versionnee `ghcr.io/<compte>/maintai:<tag>` dans GHCR pour chaque tag `v*`. Le dossier `models/` produit par l'entrainement est telecharge depuis l'artefact `maintai-modele`, puis monte en lecture seule dans le conteneur avec Docker Compose.

## Consequences

Le PC de deploiement ne requiert que Docker, `deploy/compose.yaml`, un fichier `.env`, le modele et les donnees de reference. Pour revenir en arriere, on remet l'ancien tag dans `MAINTAI_IMAGE` puis on execute `docker compose up -d`; le modele peut egalement etre remplace par un artefact anterieur si son retour arriere est necessaire.
