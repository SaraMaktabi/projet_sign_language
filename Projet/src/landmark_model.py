"""SVM utilisé pour les lettres représentées par les points de la main."""

from functools import lru_cache

import joblib
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from src.data_utils import DATA_DIR
from src.hand_geometry import describe_hand
from src.preprocess import crop_hand_with_landmarks


MODEL_PATH = DATA_DIR.parent / "models" / "landmarks_svm.joblib"
SVM_SETTINGS = {"C": 10.0, "kernel": "rbf", "gamma": "scale", "class_weight": "balanced"}


def make_landmark_classifier():
    return make_pipeline(StandardScaler(), SVC(**SVM_SETTINGS))


def extract_hand_descriptor(image):
    crop, points = crop_hand_with_landmarks(image)
    if crop is None or crop.size == 0:
        return None
    return describe_hand(points)


@lru_cache(maxsize=1)
def _load_model():
    return joblib.load(MODEL_PATH)


def predict_landmark_letter(image):
    descriptor = extract_hand_descriptor(image)
    if descriptor is None:
        return None
    model = _load_model()
    index = int(model["pipeline"].predict(descriptor[None, :])[0])
    return model["labels"][index]
