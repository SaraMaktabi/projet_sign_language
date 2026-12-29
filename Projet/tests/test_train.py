"""Entraînement du SVM : réglages, fichier produit, et comparaison à la baseline (TP0)."""

from pathlib import Path

import joblib
import numpy as np
import pytest
from sklearn.dummy import DummyClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from scripts import train_landmarks
from src.data_utils import REAL_DIR, RealPhoto, iter_real_photos, load_label_mapping, read_photo
from src.landmark_model import MODEL_PATH, extract_hand_descriptor, make_landmark_classifier


def test_reglages_du_svm():
    scaler, svm = (step for _, step in make_landmark_classifier().steps)

    assert isinstance(scaler, StandardScaler)
    assert isinstance(svm, SVC)
    assert (svm.kernel, svm.C, svm.gamma, svm.class_weight) == ("rbf", 10.0, "scale", "balanced")


def test_les_24_lettres_sans_j_ni_z():
    letters = load_label_mapping()

    assert sorted(letters) == list(range(24))
    assert "J" not in letters.values() and "Z" not in letters.values()


@pytest.mark.skipif(not MODEL_PATH.is_file(), reason="modèle SVM non entraîné")
def test_le_modele_livre_respecte_le_contrat_d_entree():
    model = joblib.load(MODEL_PATH)

    assert model["labels"] == load_label_mapping()
    assert model["pipeline"].n_features_in_ == 267
    prediction = model["pipeline"].predict(np.zeros((1, 267)))[0]
    assert prediction in model["labels"]


# Entraînement complet avec de fausses photos : rapide, et sans data/real.

def fausses_photos(labels, par_lettre=4, seed=0):
    rng = np.random.default_rng(seed)
    centres = {y: rng.normal(0, 3, 267) for y in labels}
    photos, descripteurs = [], {}
    for y, letter in labels.items():
        for i in range(par_lettre):
            path = Path(f"faux/{letter}/{i}.jpg")
            photos.append(RealPhoto(path, f"personne{i}", letter, y))
            descripteurs[path] = centres[y] + rng.normal(0, 0.1, 267)
    return photos, descripteurs


@pytest.fixture
def entrainement(monkeypatch, tmp_path):
    labels = load_label_mapping()
    photos, descripteurs = fausses_photos(labels)
    illisible = RealPhoto(Path("faux/illisible.jpg"), "x", "A", 0)
    sans_main = RealPhoto(Path("faux/sans_main.jpg"), "x", "A", 0)

    def lire(path):
        if path == illisible.path:
            raise OSError("fichier abîmé")
        return path

    monkeypatch.setattr(train_landmarks, "iter_real_photos", lambda: [*photos, illisible, sans_main])
    monkeypatch.setattr(train_landmarks, "read_photo", lire)
    monkeypatch.setattr(train_landmarks, "extract_hand_descriptor", lambda path: descripteurs.get(path))
    monkeypatch.setattr(train_landmarks, "MODEL_PATH", tmp_path / "models" / "svm.joblib")
    return photos, descripteurs


def test_l_entrainement_ecrit_un_modele_qui_se_recharge(entrainement, capsys):
    photos, descripteurs = entrainement

    train_landmarks.main()

    saved = joblib.load(train_landmarks.MODEL_PATH)
    X = np.stack([descripteurs[photo.path] for photo in photos])
    assert list(saved["pipeline"].predict(X)) == [photo.y for photo in photos]
    assert "96 photos utilisées, 1 illisibles, 1 sans descripteur | 24 lettres" in capsys.readouterr().out


def test_une_lettre_sans_photo_arrete_l_entrainement(entrainement, monkeypatch):
    photos, _ = entrainement
    monkeypatch.setattr(train_landmarks, "iter_real_photos", lambda: [p for p in photos if p.letter != "K"])

    with pytest.raises(ValueError, match="K"):
        train_landmarks.main()
    assert not train_landmarks.MODEL_PATH.exists()


# Évaluation réelle, personne par personne (LOPO), sur les 277 photos.

@pytest.mark.slow
@pytest.mark.skipif(not REAL_DIR.is_dir(), reason="data/real absent (non livré)")
def test_lopo_le_svm_bat_largement_la_baseline():
    rows = []
    for photo in iter_real_photos():
        descriptor = extract_hand_descriptor(read_photo(photo.path))
        rows.append((photo.person, photo.y, descriptor))
    total = len(rows)
    persons = sorted({person for person, _, _ in rows})

    svm_ok = baseline_ok = 0
    for person in persons:
        train = [(d, y) for p, y, d in rows if p != person and d is not None]
        test = [(d, y) for p, y, d in rows if p == person]
        X_train, y_train = np.stack([d for d, _ in train]), [y for _, y in train]
        model = make_landmark_classifier().fit(X_train, y_train)
        baseline = DummyClassifier(strategy="most_frequent").fit(X_train, y_train)
        for d, y in test:
            svm_ok += d is not None and model.predict(d[None])[0] == y  # sans main = erreur
            baseline_ok += baseline.predict(np.zeros((1, 267)))[0] == y

    svm_accuracy, baseline_accuracy = svm_ok / total, baseline_ok / total
    print(f"LOPO SVM {svm_ok}/{total} = {svm_accuracy:.2%}, baseline {baseline_accuracy:.2%}")
    assert svm_accuracy >= 0.80
    assert svm_accuracy > baseline_accuracy + 0.5
