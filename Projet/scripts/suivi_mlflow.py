"""Évalue le SVM personne par personne (LOPO) et enregistre les essais dans MLflow.

Lancement depuis Projet/ : python -m scripts.suivi_mlflow   (ou « dvc repro »)
Puis, pour voir les essais : mlflow ui --backend-store-uri sqlite:///mlflow.db
Il faut data/real/ (« dvc pull ») et pip install -e ".[suivi]".
"""

import hashlib
import json
import os
import re

import joblib
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.metrics import f1_score

from src.data_utils import DATA_DIR, iter_real_photos, read_photo
from src.landmark_model import MODEL_PATH, SVM_SETTINGS, extract_hand_descriptor, make_landmark_classifier


ROOT = DATA_DIR.parent
METRICS_PATH = ROOT / "metrics.json"
EXPERIMENT = "sign-letter"
REGISTERED_MODEL = "sign-letter-svm"
NO_HAND = -1
# Le modèle livré garde C = 10, fixé avant l'évaluation. Les autres valeurs montrent
# seulement si le résultat dépend beaucoup de ce réglage.
OTHER_C = [1.0, 100.0]
# Mesuré dans notebooks/04 sur les mêmes photos ; recopié, pas réentraîné ici.
CNN_CORRECT, CNN_TOTAL = 94, 277


def load_photos():
    photos = list(iter_real_photos())
    descriptors = [extract_hand_descriptor(read_photo(photo.path)) for photo in photos]
    targets = np.array([photo.y for photo in photos])
    persons = np.array([photo.person for photo in photos])
    return descriptors, targets, persons


def evaluate_lopo(make_model, descriptors, targets, persons):
    """Chaque personne est testée par un modèle qui ne l'a jamais vue ; sans main = erreur."""
    has_hand = np.array([d is not None for d in descriptors])
    predictions = np.full(len(targets), NO_HAND)
    for person in np.unique(persons):
        train = np.flatnonzero((persons != person) & has_hand)
        test = np.flatnonzero((persons == person) & has_hand)
        model = make_model().fit(np.stack([descriptors[i] for i in train]), targets[train])
        predictions[test] = model.predict(np.stack([descriptors[i] for i in test]))

    correct = predictions == targets
    metrics = {
        "photos": len(targets),
        "mains_detectees": int(has_hand.sum()),
        "lopo_correct": int(correct.sum()),
        "lopo_accuracy": round(float(correct.mean()), 4),
        "lopo_f1_macro": round(float(f1_score(
            targets, predictions, labels=np.unique(targets), average="macro", zero_division=0)), 4),
    }
    # Des numéros, pas des prénoms : du plus petit au plus grand nombre de photos
    people = sorted(np.unique(persons), key=lambda p: ((persons == p).sum(), p))
    for number, person in enumerate(people, start=1):
        metrics[f"accuracy_personne_{number}"] = round(float(correct[persons == person].mean()), 4)
    return metrics


def photos_version():
    """Empreinte des photos écrite par DVC : elle relie chaque essai à ses données."""
    file = DATA_DIR / "real.dvc"
    found = re.search(r"md5: (\S+)", file.read_text(encoding="utf-8")) if file.is_file() else None
    return found[1] if found else "inconnue"


def register_delivered_model(mlflow, model_hash):
    """Ajoute une version au registre seulement si le fichier livré a changé."""
    client = mlflow.MlflowClient()
    for version in client.search_model_versions(f"name = '{REGISTERED_MODEL}'"):
        if version.tags.get("sha256") == model_hash:
            return version.version
    info = mlflow.sklearn.log_model(
        joblib.load(MODEL_PATH)["pipeline"], name="model", registered_model_name=REGISTERED_MODEL,
        serialization_format="cloudpickle", pip_requirements=["scikit-learn==1.8.0", "numpy==2.4.4"])
    version = info.registered_model_version
    client.set_model_version_tag(REGISTERED_MODEL, version, "sha256", model_hash)
    client.set_registered_model_alias(REGISTERED_MODEL, "livre", version)
    return version


def main():
    import mlflow  # seulement ici : l'application et les tests n'en ont pas besoin

    descriptors, targets, persons = load_photos()

    def evaluate(make_model):
        return evaluate_lopo(make_model, descriptors, targets, persons)

    delivered = evaluate(make_landmark_classifier)
    runs = [
        ("baseline", {"model": "lettre la plus fréquente"},
         evaluate(lambda: DummyClassifier(strategy="most_frequent")), "reference"),
        ("cnn-pixels", {"model": "CNN entraîné sur MNIST"},
         {"photos": CNN_TOTAL, "lopo_correct": CNN_CORRECT,
          "lopo_accuracy": round(CNN_CORRECT / CNN_TOTAL, 4)}, "recopie-notebook-04"),
        *((f"svm-C{c:g}", {"model": "SVM", **SVM_SETTINGS, "C": c},
           evaluate(lambda c=c: make_landmark_classifier().set_params(svc__C=c)), "sensibilite")
          for c in OTHER_C),
        ("svm-livre", {"model": "SVM", **SVM_SETTINGS}, delivered, "livre"),
    ]

    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", f"sqlite:///{(ROOT / 'mlflow.db').as_posix()}"))
    if mlflow.get_experiment_by_name(EXPERIMENT) is None:
        mlflow.create_experiment(EXPERIMENT, artifact_location=(ROOT / "mlartifacts").as_uri())
    mlflow.set_experiment(EXPERIMENT)

    model_hash = hashlib.sha256(MODEL_PATH.read_bytes()).hexdigest()
    for name, params, metrics, role in runs:
        with mlflow.start_run(run_name=name):
            mlflow.log_params(params)
            mlflow.log_metrics(metrics)
            mlflow.set_tags({"role": role, "photos_dvc": photos_version()})
            if role == "livre":
                version = register_delivered_model(mlflow, model_hash)
                mlflow.set_tags({"model_sha256": model_hash, "model_version": version})
        print(f"{name:<12} {metrics['lopo_correct']:>3}/{metrics['photos']} = {metrics['lopo_accuracy']:.2%}")

    METRICS_PATH.write_text(json.dumps(delivered, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Modèle livré : {REGISTERED_MODEL} version {version}, résultats dans {METRICS_PATH.name}")


if __name__ == "__main__":
    main()
