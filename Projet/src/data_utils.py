"""Charge les photos réelles selon le dossier personne/lettre."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
REAL_DIR = DATA_DIR / "real"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


@dataclass(frozen=True)
class RealPhoto:
    path: Path
    person: str
    letter: str
    y: int


def load_label_mapping():
    with (DATA_DIR / "idx_to_letter.json").open(encoding="utf-8") as file:
        return {int(index): letter for index, letter in json.load(file).items()}


def iter_real_photos(root=REAL_DIR):
    root = Path(root)
    if not root.is_dir():
        raise FileNotFoundError(f"Dossier de photos introuvable : {root}")
    letter_to_idx = {letter: index for index, letter in load_label_mapping().items()}
    for path in sorted(root.glob("*/*/*")):
        letter = path.parent.name.upper()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS and letter in letter_to_idx:
            yield RealPhoto(path, path.parent.parent.name, letter, letter_to_idx[letter])


def read_photo(path):
    """Applique l'orientation EXIF et fournit une image BGR pour OpenCV."""
    with Image.open(path) as image:
        rgb = np.asarray(ImageOps.exif_transpose(image).convert("RGB"))
    return np.ascontiguousarray(rgb[:, :, ::-1])


def load_real_dataset(root=REAL_DIR):
    """Retourne les images 28×28, leurs métadonnées et les fichiers illisibles."""
    from src.preprocess import preprocess_image

    images, rows, unreadable = [], [], []
    for photo in iter_real_photos(root):
        try:
            image = read_photo(photo.path)
        except OSError:
            unreadable.append(photo.path)
            continue
        images.append(preprocess_image(image))
        rows.append({
            "person": photo.person,
            "letter": photo.letter,
            "y": photo.y,
            "path": photo.path,
        })
    if not images:
        raise ValueError(f"Aucune photo lisible dans {root}")
    return np.stack(images), rows, unreadable
