"""Fixtures partagées : client de test, photos d'essai et assistant hors ligne."""

from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from src import learning_assistant as assistant


FIXTURES = Path(__file__).parent / "fixtures"
HAND_PHOTO = FIXTURES / "main_lettre_y.jpg"  # Une main seule qui signe Y, sur fond uni.
LETTERS = set("ABCDEFGHIKLMNOPQRSTUVWXY")  # 24 lettres statiques : ni J ni Z.


@pytest.fixture(autouse=True)
def assistant_hors_ligne(monkeypatch):
    """Aucun test n'appelle Ollama : sans modèle, l'assistant répond avec ses fiches."""
    monkeypatch.setattr(assistant, "CHAT_MODEL", "")
    monkeypatch.setattr(assistant, "EMBED_MODEL", "")


@pytest.fixture(scope="session")
def app():
    from api.main import app

    return app


@pytest.fixture
def client(app, tmp_path, monkeypatch):
    """Client en mémoire (pas d'uvicorn) avec une base de comptes jetable."""
    monkeypatch.setenv("SIGN_LETTER_ACCOUNT_DB", str(tmp_path / "accounts.sqlite3"))
    return TestClient(app)


@pytest.fixture(scope="session")
def hand_bytes():
    return HAND_PHOTO.read_bytes()


@pytest.fixture(scope="session")
def blank_bytes():
    """Une image blanche : lisible, mais sans main."""
    ok, encoded = cv2.imencode(".jpg", np.full((240, 240, 3), 255, np.uint8))
    assert ok
    return encoded.tobytes()
