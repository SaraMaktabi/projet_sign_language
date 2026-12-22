"""Les routes de l'API, appelées en mémoire avec TestClient (TP1 et TP3)."""

import pytest

from src import landmark_model
from tests.conftest import LETTERS


def envoyer(client, route, content, name="photo.jpg", type_="image/jpeg"):
    return client.post(route, files={"file": (name, content, type_)})


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_openapi_documente_les_routes(client):
    paths = client.get("/openapi.json").json()["paths"]

    for route in ["/health", "/predict", "/predict/landmarks", "/ask", "/auth/login", "/auth/signup"]:
        assert route in paths


def test_svm_reconnait_la_lettre(client, hand_bytes):
    response = envoyer(client, "/predict/landmarks", hand_bytes)

    assert response.status_code == 200
    assert response.json() == {"letter": "Y", "model": "landmarks_svm"}


def test_svm_sans_main_rend_422(client, blank_bytes):
    response = envoyer(client, "/predict/landmarks", blank_bytes)

    assert response.status_code == 422
    assert response.json() == {"detail": "Aucune main détectée"}


def test_svm_absent_rend_503(client, hand_bytes, monkeypatch, tmp_path):
    """Le serveur tourne mais le modèle manque : 503, pas 500."""
    monkeypatch.setattr(landmark_model, "MODEL_PATH", tmp_path / "absent.joblib")
    landmark_model._load_model.cache_clear()
    try:
        response = envoyer(client, "/predict/landmarks", hand_bytes)
    finally:
        landmark_model._load_model.cache_clear()

    assert response.status_code == 503
    assert response.json() == {"detail": "Modèle SVM indisponible"}


def test_cnn_rend_lettre_confiance_et_fiabilite(client, hand_bytes):
    body = envoyer(client, "/predict", hand_bytes).json()

    assert body["letter"] == "Y"
    assert 0 <= body["confidence"] <= 1
    assert body["reliable"] is (body["confidence"] >= 0.7)


def test_cnn_sans_main_repond_mais_signale_une_reponse_peu_fiable(client, blank_bytes):
    """Le CNN répond toujours (repli sur l'image entière) : le seuil de 0,7 sert de garde-fou."""
    body = envoyer(client, "/predict", blank_bytes).json()

    assert body["letter"] in LETTERS
    assert body["reliable"] is False


def test_assistant_repond_avec_ses_sources(client):
    response = client.post("/ask", json={"question": "How do I sign I?"})

    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "guide"
    assert [source["id"] for source in body["sources"]] == ["letter-i"]
    assert body["practice_letters"] == ["I"]


def test_assistant_hors_sujet(client):
    body = client.post("/ask", json={"question": "What's the weather tomorrow?"}).json()

    assert body["mode"] == "uncovered"
    assert body["sources"] == []


@pytest.mark.parametrize("route", ["/predict", "/predict/landmarks", "/ask"])
def test_les_routes_de_prediction_n_acceptent_que_post(client, route):
    """405 sans frontend ; 404 quand app/dist est monté sur « / » et reçoit les GET."""
    assert client.get(route).status_code in (404, 405)
