"""Entraîne et sauvegarde le SVM final avec les photos réelles."""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import joblib
import numpy as np

from src.data_utils import iter_real_photos, load_label_mapping, read_photo
from src.landmark_model import MODEL_PATH, extract_hand_descriptor, make_landmark_classifier


def main():
    labels = load_label_mapping()
    features, targets = [], []
    unreadable, no_descriptor = 0, 0
    for photo in iter_real_photos():
        try:
            image = read_photo(photo.path)
        except OSError:
            unreadable += 1
            continue
        descriptor = extract_hand_descriptor(image)
        if descriptor is None:
            no_descriptor += 1
            continue
        features.append(descriptor)
        targets.append(photo.y)

    missing = sorted(set(labels) - set(targets))
    if missing:
        raise ValueError("Aucun descripteur pour les lettres " + ", ".join(labels[y] for y in missing))

    X = np.stack(features)
    pipeline = make_landmark_classifier()
    pipeline.fit(X, targets)
    artifact = {"pipeline": pipeline, "labels": labels}

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=MODEL_PATH.parent, suffix=".joblib", delete=False) as file:
        temporary_path = Path(file.name)
    try:
        joblib.dump(artifact, temporary_path, compress=3)
        reloaded = joblib.load(temporary_path)
        if not np.array_equal(pipeline.predict(X), reloaded["pipeline"].predict(X)):
            raise ValueError("Le modèle rechargé produit des prédictions différentes.")
        os.replace(temporary_path, MODEL_PATH)
    finally:
        temporary_path.unlink(missing_ok=True)

    print(f"{len(targets)} photos utilisées, {unreadable} illisibles, "
          f"{no_descriptor} sans descripteur | {len(labels)} lettres")
    print(f"Modèle rechargé avec succès et sauvegardé dans {MODEL_PATH}")


if __name__ == "__main__":
    main()
