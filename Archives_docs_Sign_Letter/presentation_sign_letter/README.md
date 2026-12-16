# Sign Letter · Soutenance Computer Vision

Les sources reconstruisent les 16 diapositives dans PowerPoint. Les textes, les formes, les diagrammes, les tableaux et les deux graphiques restent éditables. Les photos et les captures d’interface sont intégrées comme images. Les deux graphiques embarquent les données des fichiers JSON du dépôt.

## Reconstruire le PowerPoint

Utiliser Python 3.10 ou ultérieur et la police Segoe UI. Le dossier `assets` suffit pour la génération. Il contient les figures, les captures, la palette et les données expérimentales utilisées.

```powershell
python -m pip install python-pptx Pillow pypdf
python build_deck.py --output Sign_Letter_Presentation_Computer_Vision_Accueil.pptx
.\export_powerpoint.ps1 -Presentation .\Sign_Letter_Presentation_Computer_Vision_Accueil.pptx -Destination .\rendu
Copy-Item .\Sign_Letter_Presentation_Computer_Vision_Accueil.pptx .\rendu
python validate_deck.py .\rendu
```

L’export utilise PowerPoint sous Windows. Il écrit le PDF et les PNG 1920 × 1080 des 16 diapositives. La validation vérifie la taille des images, les notes orales, les graphiques et les résultats imprimés dans le PDF.

## Refaire les visuels

- `prepare_cover.py` reprend les dégradés de l’accueil et son illustration `signing-portrait.png`. Le titre, les noms et les orbites restent éditables dans PowerPoint.
- `prepare_assets.py` utilise l’environnement Python du projet. Passer le dossier `Projet` en argument pour relire les photos, le fichier MNIST préparé, les résultats et la palette CSS. Le script appelle le prétraitement et GrabCut du dépôt. Les vignettes d’augmentation illustrent séparément les opérations du notebook 03b sur un même échantillon.
- `capture_ui.mjs` utilise Node.js 22 ou ultérieur et l’interface locale lancée. Ouvrir Chrome avec un profil de capture et `--remote-debugging-port=9223`, puis exécuter `node capture_ui.mjs chemin/vers/Projet`. La variable `SIGN_LETTER_URL` permet d’indiquer un autre port local.
- `assets/geometry.json` indique les photos sources et contient les points utilisés pour les dessins éditables.

Les résultats MNIST proviennent de `results.json`. Les résultats des photos proviennent de `real_results.json`, `vision_mask_results.json`, `lopo_results.json` et `landmarks_lopo_results.json`. Le rapport et le guide ont servi à relire le cadrage pédagogique. Les fonctionnalités présentées ont été vérifiées dans le code de l’application.
