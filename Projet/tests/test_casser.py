"""Activité « casser son API » (TP2) : chaque requête fautive a son code, jamais 500."""

import pytest

from tests.conftest import HAND_PHOTO


TRONQUEE = HAND_PHOTO.read_bytes()[:300]

FICHIERS_REFUSES = [
    ("texte au lieu d'une image", b"bonjour", "photo.jpg", 400),
    ("fichier vide", b"", "photo.jpg", 400),
    ("image tronquée", TRONQUEE, "photo.jpg", 400),
    ("PDF renommé", b"%PDF-1.7\n%\xe2\xe3", "photo.png", 400),
]


@pytest.mark.parametrize("route", ["/predict", "/predict/landmarks"])
@pytest.mark.parametrize(
    ("cas", "contenu", "nom", "attendu"), FICHIERS_REFUSES, ids=[cas[0] for cas in FICHIERS_REFUSES]
)
def test_fichier_refuse(client, route, cas, contenu, nom, attendu):
    response = client.post(route, files={"file": (nom, contenu, "image/jpeg")})

    assert response.status_code == attendu, response.text


@pytest.mark.parametrize("route", ["/predict", "/predict/landmarks"])
def test_champ_file_manquant(client, route):
    assert client.post(route).status_code == 422


@pytest.mark.parametrize("route", ["/predict", "/predict/landmarks"])
def test_mauvais_nom_de_champ(client, route):
    response = client.post(route, files={"image": ("photo.jpg", HAND_PHOTO.read_bytes(), "image/jpeg")})

    assert response.status_code == 422


QUESTIONS_REFUSEES = [
    ("corps vide", {}),
    ("question vide", {"question": ""}),
    ("que des espaces", {"question": "     "}),
    ("trop longue", {"question": "a" * 501}),
    ("nombre au lieu d'un texte", {"question": 42}),
    ("liste au lieu d'un texte", {"question": ["How", "do", "I", "sign", "A?"]}),
]


@pytest.mark.parametrize(("cas", "corps"), QUESTIONS_REFUSEES, ids=[cas[0] for cas in QUESTIONS_REFUSEES])
def test_question_refusee(client, cas, corps):
    assert client.post("/ask", json=corps).status_code == 422


def test_question_de_500_caracteres_acceptee(client):
    assert client.post("/ask", json={"question": "a" * 500}).status_code == 200


def test_json_mal_forme(client):
    response = client.post("/ask", content=b"{question:", headers={"Content-Type": "application/json"})

    assert response.status_code == 422


def test_route_inexistante(client):
    assert client.get("/v1/predicte").status_code == 404
