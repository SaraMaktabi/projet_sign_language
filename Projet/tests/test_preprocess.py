"""Acquisition et prétraitement : EXIF, recadrage MediaPipe, entrée 28×28 du CNN."""

from io import BytesIO

import cv2
import numpy as np
import pytest
from PIL import Image

from src.data_utils import read_photo
from src.landmark_model import predict_landmark_letter
from src.preprocess import crop_hand_with_landmarks, format_cnn_input, preprocess_image
from tests.conftest import HAND_PHOTO


def jpeg_avec_orientation(width, height, orientation):
    image = Image.new("RGB", (width, height), (255, 0, 0))
    exif = Image.Exif()
    exif[0x0112] = orientation  # balise Orientation
    buffer = BytesIO()
    image.save(buffer, "JPEG", exif=exif)
    buffer.seek(0)
    return buffer


def test_read_photo_applique_l_orientation_exif_du_telephone():
    """Orientation 6 = photo prise téléphone tourné : elle doit être redressée."""
    image = read_photo(jpeg_avec_orientation(60, 20, orientation=6))

    assert image.shape == (60, 20, 3)


def test_read_photo_rend_du_bgr_pour_opencv():
    image = read_photo(jpeg_avec_orientation(8, 8, orientation=1))

    blue, green, red = image[4, 4]
    assert red > 200 and blue < 50 and green < 50


@pytest.mark.parametrize("shape", [(28, 28, 3), (100, 300, 3), (480, 640, 3)])
def test_entree_du_cnn_toujours_28x28_dans_0_1(shape):
    crop = np.random.default_rng(0).integers(0, 256, shape, dtype=np.uint8)

    x = format_cnn_input(crop)

    assert x.shape == (28, 28, 1)
    assert x.dtype == np.float32
    assert 0 <= x.min() and x.max() <= 1


def test_normalisation_par_255():
    assert np.all(format_cnn_input(np.full((50, 50, 3), 255, np.uint8)) == 1)
    assert np.all(format_cnn_input(np.zeros((50, 50, 3), np.uint8)) == 0)


def test_recadrage_carre_centre():
    """Une image large garde son centre : les bandes latérales sont coupées."""
    crop = np.zeros((100, 300, 3), np.uint8)
    crop[:, 100:200] = 255  # carré blanc au centre

    assert np.all(format_cnn_input(crop) == 1)


def test_mediapipe_trouve_les_21_points_dans_le_recadrage():
    image = read_photo(HAND_PHOTO)

    crop, points = crop_hand_with_landmarks(image)

    assert points.shape == (21, 2)
    height, width = crop.shape[:2]
    assert np.all(points >= 0) and np.all(points[:, 0] <= width) and np.all(points[:, 1] <= height)
    assert abs(height - width) <= 0.3 * max(height, width)  # carré, sauf au bord de l'image


def test_sans_main_pas_de_recadrage_mais_le_cnn_garde_une_entree():
    blank = np.full((240, 240, 3), 255, np.uint8)

    assert crop_hand_with_landmarks(blank) == (None, None)
    assert preprocess_image(blank).shape == (28, 28, 1)  # repli : image entière


def test_le_svm_reconnait_le_y_de_la_photo_d_essai():
    assert predict_landmark_letter(read_photo(HAND_PHOTO)) == "Y"


def test_tourner_la_photo_change_la_lettre_reconnue():
    """L'orientation fait partie du signe : le descripteur n'est pas invariant en rotation."""
    image = cv2.rotate(read_photo(HAND_PHOTO), cv2.ROTATE_90_CLOCKWISE)

    assert predict_landmark_letter(image) != "Y"
