"""Local accounts and browser sessions for Sign Letter."""

from contextlib import closing, contextmanager
from hashlib import sha256
from pathlib import Path
import os
import re
import secrets
import sqlite3
import time
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, Field, field_validator


COOKIE = "sign_letter_session"
SESSION_SECONDS = 30 * 24 * 60 * 60
DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "accounts.sqlite3"
PASSWORDS = PasswordHasher()
UNUSED_HASH = PASSWORDS.hash(secrets.token_hex(32))


class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, email: str) -> str:
        email = email.strip().casefold()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            raise ValueError("Enter a valid email address.")
        return email


class Registration(Credentials):
    name: str = Field(min_length=1, max_length=60)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, name: str) -> str:
        name = name.strip()
        if not name:
            raise ValueError("Enter your name.")
        return name


class User(BaseModel):
    id: str
    name: str


class Session(BaseModel):
    user: User | None


@contextmanager
def database():
    path = Path(os.environ.get("SIGN_LETTER_ACCOUNT_DB", DEFAULT_DB))
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires_at INTEGER NOT NULL
            );
        """)
        yield db


def token_hash(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def cookie_options(request: Request) -> dict:
    return {"httponly": True, "samesite": "strict", "secure": request.url.scheme == "https"}


def require_same_origin(request: Request):
    origin = request.headers.get("origin")
    if origin and origin != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "Open Sign Letter in its own tab to manage your account.")


def replace_session(db, request: Request, response: Response, user_id: str):
    now = int(time.time())
    db.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
    previous = request.cookies.get(COOKIE)
    if previous:
        db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(previous),))
    token = secrets.token_urlsafe(32)
    db.execute(
        "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
        (token_hash(token), user_id, now + SESSION_SECONDS),
    )
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, **cookie_options(request))


class AccountRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                return await handler(request)
            except RequestValidationError as error:
                raise HTTPException(422, "Check your details and try again.") from error

        return handle


router = APIRouter(prefix="/auth", tags=["accounts"], route_class=AccountRoute)
same_origin = [Depends(require_same_origin)]
FOREIGN_ORIGIN = {"description": "Requête envoyée depuis une autre origine (autre site)."}
INVALID_FORM = {"description": "Email invalide, nom vide ou mot de passe hors de 8 à 128 caractères."}


@router.post(
    "/signup", status_code=201, dependencies=same_origin, summary="Créer un compte et ouvrir une session",
    responses={403: FOREIGN_ORIGIN, 409: {"description": "Un compte utilise déjà cet email."}, 422: INVALID_FORM},
)
def signup(form: Registration, request: Request, response: Response) -> Session:
    user = User(id=uuid4().hex, name=form.name)
    password = PASSWORDS.hash(form.password)
    with database() as db:
        try:
            db.execute(
                "INSERT INTO users (id, name, email, password_hash) VALUES (?, ?, ?, ?)",
                (user.id, user.name, form.email, password),
            )
        except sqlite3.IntegrityError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_CONSTRAINT_UNIQUE:
                raise
            raise HTTPException(409, "An account already uses this email address.") from error
        replace_session(db, request, response, user.id)
    return Session(user=user)


@router.post(
    "/login", dependencies=same_origin, summary="Se connecter",
    responses={401: {"description": "Email ou mot de passe incorrect."}, 403: FOREIGN_ORIGIN, 422: INVALID_FORM},
)
def login(form: Credentials, request: Request, response: Response) -> Session:
    with database() as db:
        row = db.execute(
            "SELECT id, name, password_hash FROM users WHERE email = ?", (form.email,)
        ).fetchone()
        try:
            PASSWORDS.verify(row["password_hash"] if row else UNUSED_HASH, form.password)
        except VerifyMismatchError as error:
            raise HTTPException(401, "Email or password is incorrect.") from error
        if row is None:
            raise HTTPException(401, "Email or password is incorrect.")
        user = User(id=row["id"], name=row["name"])
        replace_session(db, request, response, user.id)
    return Session(user=user)


@router.get("/session", summary="Utilisateur de la session en cours (null si aucun)")
def current_session(request: Request, response: Response) -> Session:
    response.headers["Cache-Control"] = "no-store"
    token = request.cookies.get(COOKIE)
    if not token:
        return Session(user=None)
    with database() as db:
        row = db.execute(
            """SELECT users.id, users.name FROM sessions
               JOIN users ON users.id = sessions.user_id
               WHERE sessions.token_hash = ? AND sessions.expires_at > ?""",
            (token_hash(token), int(time.time())),
        ).fetchone()
    return Session(user=User(id=row["id"], name=row["name"]) if row else None)


@router.post("/logout", status_code=204, dependencies=same_origin, summary="Fermer la session", responses={403: FOREIGN_ORIGIN})
def logout(request: Request, response: Response) -> None:
    token = request.cookies.get(COOKIE)
    if token:
        with database() as db:
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(token),))
    response.headers["Cache-Control"] = "no-store"
    response.delete_cookie(COOKIE, **cookie_options(request))
