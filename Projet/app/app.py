"""Interface locale de reconnaissance des lettres ASL."""

import os
import random
from hashlib import sha256
from io import BytesIO

import requests
import streamlit as st
from PIL import Image, ImageOps


API_URL = os.environ.get("SIGN_LETTER_API_URL", "http://127.0.0.1:8000").rstrip("/")
ASL_LETTERS = "ABCDEFGHIKLMNOPQRSTUVWXY"


def next_letter():
    state = st.session_state
    current = state.get("exercise_letter", "")
    state.exercise_letter = random.choice([letter for letter in ASL_LETTERS if letter != current])
    state.exercise_round = state.get("exercise_round", 0) + 1
    state.exercise_solved = False
    state.pop("photo_result", None)


def evaluate_photo(photo, data, expected=None):
    try:
        with st.spinner("Analyse de la photo…"):
            response = requests.post(
                f"{API_URL}/predict/landmarks",
                files={"file": (photo.name, data, photo.type or "application/octet-stream")},
                timeout=20,
            )
        payload = response.json()
    except (requests.RequestException, ValueError):
        return "error", "L’API de reconnaissance ne répond pas. Vérifie qu’elle est lancée."

    if not response.ok:
        return "warning", payload.get("detail", "Impossible d’analyser cette photo.")

    letter = payload["letter"]
    if expected is None:
        return "success", f"Lettre proposée **{letter}**"
    if letter != expected:
        return "warning", f"Le modèle a proposé **{letter}**. Réessaie la lettre **{expected}**."

    st.session_state.exercise_solved = True
    st.session_state.exercise_score += 1
    return "success", f"Bravo, le modèle a reconnu **{letter}**. Tu gagnes 1 point."

st.set_page_config(page_title="Sign Letter")
st.title("Sign Letter")
st.caption("Reconnaissance des 24 lettres statiques de l’alphabet ASL.")

mode = st.radio("Mode", ["Reconnaissance", "Exercice"], horizontal=True)
state = st.session_state
is_exercise = mode == "Exercice"
expected = None
widget_scope = "recognition"

if is_exercise:
    if "exercise_score" not in state:
        state.exercise_score = 0
        next_letter()
    expected = state.exercise_letter
    widget_scope = f"exercise_{state.exercise_round}"
    prompt_column, score_column = st.columns([3, 2])
    with prompt_column:
        st.subheader(f"Fais la lettre {expected}")
        st.button("Lettre suivante", on_click=next_letter)
    with score_column:
        score_display = st.empty()
        score_display.metric("Score de session", state.exercise_score)

source = st.radio("Source de la photo", ["Importer une photo", "Caméra du PC"], horizontal=True)
from_camera = source == "Caméra du PC"
image_column, result_column = st.columns([3, 2])
with image_column:
    if from_camera:
        photo = st.camera_input(
            "Prendre une photo de la main",
            key=f"camera_{widget_scope}",
            help="Autorise la caméra dans ton navigateur, puis place une main dans le cadre.",
        )
    else:
        photo = st.file_uploader(
            "Photo de la main",
            type=["jpg", "jpeg", "png"],
            key=f"upload_{widget_scope}",
            help="Une seule main, doigts bien visibles et bonne lumière.",
        )

if photo is not None:
    data = photo.getvalue()
    if not from_camera:
        with image_column:
            try:
                with Image.open(BytesIO(data)) as original:
                    preview = ImageOps.exif_transpose(original).convert("RGB")
                    preview.thumbnail((900, 900))
            except (OSError, Image.DecompressionBombError):
                st.error("Image illisible. Choisis une autre photo JPEG ou PNG.")
                st.stop()
            st.image(preview, caption="Photo envoyée", width="stretch")

    with result_column:
        photo_key = (widget_scope, source, sha256(data).digest())
        button_label = "Vérifier mon geste" if is_exercise else "Reconnaître la lettre"
        solved = is_exercise and state.exercise_solved
        if st.button(button_label, type="primary", disabled=solved) and not solved:
            state.photo_result = (photo_key, evaluate_photo(photo, data, expected))
            if is_exercise and state.exercise_solved:
                score_display.metric("Score de session", state.exercise_score)

        saved_result = state.get("photo_result")
        if saved_result and saved_result[0] == photo_key:
            level, message = saved_result[1]
            if level == "success":
                st.success(message)
            elif level == "warning":
                st.warning(message)
            else:
                st.error(message)
