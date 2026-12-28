import sys, os
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from threading import Thread
from typing import Literal

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv

# Avant les imports du projet : ils lisent les variables SIGN_LETTER_*.
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

import cv2
import numpy as np
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from api.accounts import router as accounts_router
from src.data_utils import read_photo
from src.landmark_model import predict_landmark_letter
from src.learning_assistant import AssistantAnswer, AssistantQuestion, answer_question, lesson_index
from src.predict import predict

@asynccontextmanager
async def lifespan(app):
    Thread(target=lesson_index().warm_embeddings, daemon=True).start()
    yield


app = FastAPI(
    title="Sign Letter API",
    description=(
        "Reconnaissance des 24 lettres statiques de l'alphabet ASL (sans J ni Z) et assistant "
        "d'apprentissage. Les choix sont expliqués dans `docs/adr/` et `docs/fiche-modele.md`."
    ),
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(accounts_router)


class Health(BaseModel):
    status: Literal["ok"]


class Error(BaseModel):
    detail: str = Field(examples=["Image illisible"])


class CnnPrediction(BaseModel):
    letter: str = Field(examples=["Y"], description="Lettre la plus probable selon le CNN.")
    confidence: float = Field(ge=0, le=1, examples=[0.9999], description="Probabilité softmax de cette lettre.")
    reliable: bool = Field(description="Vrai si la confiance atteint le seuil de 0,7 (ADR 002).")


class LandmarkPrediction(BaseModel):
    letter: str = Field(examples=["Y"], description="Lettre reconnue par le SVM sur les points de la main.")
    model: Literal["landmarks_svm"]


UNREADABLE = {400: {"model": Error, "description": "Fichier vide, tronqué, ou qui n'est pas une image."}}
PHOTO = "Photo JPEG ou PNG d'une main qui signe une lettre (orientation EXIF prise en compte)."


@app.get("/health", response_model=Health, summary="Vérifier que l'API répond")
def health():
    return {"status": "ok"}


@app.post(
    "/ask",
    response_model=AssistantAnswer,
    summary="Poser une question à l'assistant",
    description=(
        "Question de 1 à 500 caractères. La réponse ne contient que des phrases des fiches du corpus, "
        "avec leurs sources. `mode` vaut `guide` (fiche affichée), `generated` (phrases choisies par le LLM) "
        "ou `uncovered` (rien trouvé)."
    ),
    responses={422: {"description": "Question absente, vide, trop longue ou qui n'est pas un texte."}},
)
def ask_assistant(request: AssistantQuestion):
    return answer_question(request.question)


@app.post(
    "/predict",
    response_model=CnnPrediction,
    summary="Reconnaître la lettre avec le CNN (comparaison)",
    description=(
        "Modèle sur les pixels 28 × 28, gardé pour comparaison : 33,94 % sur nos photos réelles. "
        "Répond même sans main détectée (image entière) ; `reliable` signale une confiance sous 0,7."
    ),
    responses={**UNREADABLE, 422: {"description": "Champ `file` absent."}},
)
async def predict_letter(file: UploadFile = File(..., description=PHOTO)):
    data = await file.read()
    # OpenCV plante sur un tampon vide : un fichier vide est une image illisible (400).
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data else None
    if img is None:
        raise HTTPException(status_code=400, detail="Image illisible")
    letter, conf, reliable = predict(img)
    return {"letter": letter, "confidence": round(conf, 4), "reliable": reliable}


@app.post(
    "/predict/landmarks",
    response_model=LandmarkPrediction,
    summary="Reconnaître la lettre avec les points de la main (modèle de l'application)",
    description=(
        "MediaPipe trouve 21 points, transformés en 267 valeurs invariantes en translation et en échelle, "
        "puis classés par un SVM RBF : 81,95 % sur des personnes jamais vues (LOPO, 277 photos)."
    ),
    responses={
        **UNREADABLE,
        422: {"model": Error, "description": "Aucune main détectée, ou champ `file` absent."},
        503: {"model": Error, "description": "Le fichier du modèle SVM manque sur le serveur."},
    },
)
async def predict_with_landmarks(file: UploadFile = File(..., description=PHOTO)):
    data = await file.read()
    try:
        img = read_photo(BytesIO(data))
    except OSError as error:
        raise HTTPException(status_code=400, detail="Image illisible") from error

    try:
        letter = predict_landmark_letter(img)
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail="Modèle SVM indisponible") from error
    if letter is None:
        raise HTTPException(status_code=422, detail="Aucune main détectée")
    return {"letter": letter, "model": "landmarks_svm"}


frontend = Path(__file__).resolve().parents[1] / "app" / "dist"
if (frontend / "index.html").is_file():
    app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
