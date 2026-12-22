"""Mesure l'effet des seuils documentés dans docs/adr/002-seuils.md.

Lancement depuis Projet/ : python -m scripts.mesurer_seuils   (environ 2 minutes)
Il faut data/real/ et data/sign_mnist_test.csv, qui ne sont pas dans le zip livré.
"""

import cv2
import mediapipe as mp
import numpy as np
import pandas as pd
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from src.data_utils import DATA_DIR, iter_real_photos, read_photo
from src.hand_geometry import describe_hand
from src.landmark_model import make_landmark_classifier
from src.predict import THRESHOLD, _model
from src.preprocess import _MODEL, format_cnn_input


DETECTION_THRESHOLDS = [0.1, 0.3, 0.5, 0.7]
CNN_THRESHOLDS = [0.5, 0.6, THRESHOLD, 0.8, 0.9]
MARGINS = [0.0, 0.1, 0.25, 0.4, 0.6]


def landmarker(confidence):
    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=_MODEL),
        num_hands=1,
        min_hand_detection_confidence=confidence,
    )
    return vision.HandLandmarker.create_from_options(options)


def detect(detector, image):
    rgb = np.ascontiguousarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
    result = detector.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    if not result.hand_landmarks:
        return None
    height, width = image.shape[:2]
    return np.array([[point.x * width, point.y * height] for point in result.hand_landmarks[0]])


def crop(image, points, margin):
    """Même recadrage que src.preprocess.crop_hand_with_landmarks, à marge variable."""
    height, width = image.shape[:2]
    (x0, y0), (x1, y1) = points.min(0), points.max(0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    side = max(x1 - x0, y1 - y0) * (1 + 2 * margin)
    left, right = int(max(cx - side / 2, 0)), int(min(cx + side / 2, width))
    top, bottom = int(max(cy - side / 2, 0)), int(min(cy + side / 2, height))
    return image[top:bottom, left:right]


def lopo_correct(points, targets, persons):
    """Bonnes réponses du SVM, une personne testée à la fois ; sans main = erreur."""
    descriptors = [describe_hand(p) if p is not None else None for p in points]
    correct = 0
    for person in np.unique(persons):
        train = [i for i, d in enumerate(descriptors) if persons[i] != person and d is not None]
        model = make_landmark_classifier().fit(np.stack([descriptors[i] for i in train]), targets[train])
        for i in np.flatnonzero(persons == person):
            correct += descriptors[i] is not None and model.predict(descriptors[i][None])[0] == targets[i]
    return int(correct)


def confidence_table(title, proba, targets):
    confidence, correct = proba.max(1), proba.argmax(1) == targets
    print(f"\n{title} : exactitude globale {correct.mean():.2%}")
    print("seuil | marquées fiables | exactitude si fiable | exactitude si peu fiable")
    for threshold in CNN_THRESHOLDS:
        reliable = confidence >= threshold
        low = f"{correct[~reliable].mean():.1%}" if (~reliable).any() else "—"
        print(f" {threshold:.1f}  | {reliable.mean():6.1%} ({reliable.sum()})"
              f" | {correct[reliable].mean():6.1%} | {low}")


def main():
    test = pd.read_csv(DATA_DIR / "sign_mnist_test.csv")
    labels = test.pop("label").to_numpy()
    labels = np.where(labels > 9, labels - 1, labels)  # J (9) absent : 0..24 devient 0..23
    pixels = (test.to_numpy(np.float32) / 255).reshape(-1, 28, 28, 1)
    confidence_table("CNN sur le test MNIST", _model.predict(pixels, verbose=0, batch_size=512), labels)

    photos = list(iter_real_photos())
    images = [read_photo(photo.path) for photo in photos]
    targets = np.array([photo.y for photo in photos])
    persons = np.array([photo.person for photo in photos])
    total = len(photos)

    print("\nMediaPipe : seuil de détection | mains trouvées | SVM LOPO")
    points_used = None
    for threshold in DETECTION_THRESHOLDS:
        points = [detect(landmarker(threshold), image) for image in images]
        if threshold == 0.3:
            points_used = points
        found = sum(p is not None for p in points)
        correct = lopo_correct(points, targets, persons)
        print(f" {threshold:.1f} | {found}/{total} | {correct}/{total} = {correct / total:.2%}")

    print("\nCNN sur les photos réelles : marge de recadrage | exactitude")
    for margin in MARGINS:
        batch = np.stack([
            format_cnn_input(crop(image, points, margin) if points is not None else image)
            for image, points in zip(images, points_used)
        ])
        proba = _model.predict(batch, verbose=0)
        print(f" {margin:.2f} | {(proba.argmax(1) == targets).mean():.2%}")
        if margin == 0.25:
            real_proba = proba
    confidence_table("CNN sur les photos réelles (marge 0,25)", real_proba, targets)


if __name__ == "__main__":
    main()
