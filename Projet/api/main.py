import sys, os
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from threading import Thread

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

import cv2
import numpy as np
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from api.accounts import router as accounts_router
from src.data_utils import read_photo
from src.landmark_model import predict_landmark_letter
from src.learning_assistant import AssistantAnswer, AssistantQuestion, answer_question, lesson_index
from src.predict import predict

@asynccontextmanager
async def lifespan(app):
    Thread(target=lesson_index().warm_embeddings, daemon=True).start()
    yield


app = FastAPI(title="Sign Letter API", lifespan=lifespan)
app.include_router(accounts_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AssistantAnswer)
def ask_assistant(request: AssistantQuestion):
    return answer_question(request.question)


@app.post("/predict")
async def predict_letter(file: UploadFile = File(...)):
    data = await file.read()
    img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Image illisible")
    letter, conf, reliable = predict(img)
    return {"letter": letter, "confidence": round(conf, 4), "reliable": reliable}


@app.post("/predict/landmarks")
async def predict_with_landmarks(file: UploadFile = File(...)):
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
