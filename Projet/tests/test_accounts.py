"""Comptes et sessions : codes HTTP, mots de passe hachés, contrôle d'origine (TP2)."""

import os
import sqlite3
from hashlib import sha256

import pytest

from api.accounts import COOKIE


MALAK = {"name": "Malak", "email": "malak@example.com", "password": "motdepasse-solide"}


def base():
    return sqlite3.connect(os.environ["SIGN_LETTER_ACCOUNT_DB"])


def inscrire(client, **changes):
    return client.post("/auth/signup", json={**MALAK, **changes})


def test_inscription_ouvre_une_session(client):
    response = inscrire(client)

    assert response.status_code == 201
    assert response.json()["user"]["name"] == "Malak"
    assert client.get("/auth/session").json()["user"]["name"] == "Malak"


def test_le_cookie_est_httponly_et_samesite_strict(client):
    cookie = inscrire(client).headers["set-cookie"].lower()

    assert cookie.startswith(COOKIE)
    assert "httponly" in cookie
    assert "samesite=strict" in cookie


def test_nom_et_email_normalises(client):
    assert inscrire(client, name="  Malak  ", email="  Malak@Example.COM ").json()["user"]["name"] == "Malak"

    response = client.post("/auth/login", json={"email": "malak@example.com", "password": MALAK["password"]})
    assert response.status_code == 200


def test_email_deja_utilise_rend_409(client):
    inscrire(client)

    assert inscrire(client, email="MALAK@example.com").status_code == 409


def test_connexion_reussie(client):
    inscrire(client)
    client.cookies.clear()

    response = client.post("/auth/login", json={"email": MALAK["email"], "password": MALAK["password"]})

    assert response.status_code == 200
    assert response.json()["user"]["name"] == "Malak"


def test_mauvais_mot_de_passe_et_email_inconnu_ont_la_meme_reponse(client):
    """Même code et même message : l'API ne révèle pas quels emails ont un compte."""
    inscrire(client)

    faux = client.post("/auth/login", json={"email": MALAK["email"], "password": "pas-le-bon"})
    inconnu = client.post("/auth/login", json={"email": "personne@example.com", "password": "pas-le-bon"})

    assert faux.status_code == inconnu.status_code == 401
    assert faux.json() == inconnu.json()


@pytest.mark.parametrize(
    "changes",
    [{"password": "court"}, {"email": "pas-un-email"}, {"name": "   "}, {"name": "x" * 61}],
    ids=["mot de passe < 8", "email invalide", "nom vide", "nom trop long"],
)
def test_inscription_invalide_rend_422(client, changes):
    response = inscrire(client, **changes)

    assert response.status_code == 422
    assert response.json() == {"detail": "Check your details and try again."}


def test_une_autre_origine_est_refusee(client):
    """Un site tiers ne peut pas créer de compte ni connecter quelqu'un à sa place."""
    response = client.post("/auth/signup", json=MALAK, headers={"Origin": "https://site-pirate.example"})

    assert response.status_code == 403
    assert inscrire(client).status_code == 201  # aucun compte n'avait été créé


def test_le_mot_de_passe_n_est_jamais_stocke_en_clair(client):
    inscrire(client)

    with base() as db:
        stored = db.execute("SELECT password_hash FROM users").fetchone()[0]
    assert stored.startswith("$argon2")
    assert MALAK["password"] not in stored


def test_le_jeton_de_session_est_stocke_hache(client):
    inscrire(client)
    token = client.cookies[COOKIE]

    with base() as db:
        stored = [row[0] for row in db.execute("SELECT token_hash FROM sessions")]
    assert token not in stored
    assert sha256(token.encode()).hexdigest() in stored


def test_deconnexion(client):
    inscrire(client)

    assert client.post("/auth/logout").status_code == 204
    assert client.get("/auth/session").json() == {"user": None}


def test_session_expiree(client):
    inscrire(client)
    with base() as db:
        db.execute("UPDATE sessions SET expires_at = 0")

    assert client.get("/auth/session").json() == {"user": None}


def test_sans_cookie_pas_d_utilisateur(client):
    assert client.get("/auth/session").json() == {"user": None}
