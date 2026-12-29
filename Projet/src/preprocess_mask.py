"""Masquage expérimental du fond avec GrabCut guidé par les points de la main."""

import cv2
import numpy as np

from src.preprocess import crop_hand_with_landmarks


_HAND_CHAINS = (
    (0, 1, 2, 3, 4),
    (0, 5, 6, 7, 8),
    (5, 9, 10, 11, 12),
    (9, 13, 14, 15, 16),
    (13, 17, 18, 19, 20),
    (17, 0),
)
_WORK_SIZE = 192
_BACKGROUND = 128


def masked_hand_crops(img_bgr):
    """Retourne le recadrage original, le fond masqué et le masque binaire."""
    crop, landmarks = crop_hand_with_landmarks(img_bgr)
    if crop is None or crop.size == 0:
        return img_bgr, img_bgr, None

    height, width = crop.shape[:2]
    scale = min(1.0, _WORK_SIZE / max(height, width))
    size = max(1, round(width * scale)), max(1, round(height * scale))
    work = cv2.resize(crop, size, interpolation=cv2.INTER_AREA)
    points = np.rint(landmarks * (size[0] / width, size[1] / height)).astype(np.int32)
    candidate = np.zeros(work.shape[:2], dtype=np.uint8)
    cv2.fillConvexPoly(candidate, cv2.convexHull(points), 1)
    padding = max(3, round(0.17 * max(size)))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * padding + 1,) * 2)
    candidate = cv2.dilate(candidate, kernel)

    seeds = np.full(work.shape[:2], cv2.GC_BGD, dtype=np.uint8)
    seeds[candidate != 0] = cv2.GC_PR_BGD
    cv2.fillConvexPoly(seeds, cv2.convexHull(points), cv2.GC_PR_FGD)
    for chain in _HAND_CHAINS:
        cv2.polylines(seeds, [points[list(chain)]], False, cv2.GC_FGD, thickness=3)
    # GrabCut a besoin d'au moins un pixel de chaque côté pour initialiser ses modèles.
    if not np.any(seeds == cv2.GC_BGD) or not np.any(seeds == cv2.GC_FGD):
        return crop, crop, None

    background_model = np.zeros((1, 65), dtype=np.float64)
    foreground_model = np.zeros_like(background_model)
    cv2.grabCut(work, seeds, None, background_model, foreground_model, 3, cv2.GC_INIT_WITH_MASK)
    foreground = np.isin(seeds, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8)
    foreground = cv2.morphologyEx(foreground, cv2.MORPH_CLOSE, np.ones((3, 3), dtype=np.uint8))
    mask = cv2.resize(foreground, (width, height), interpolation=cv2.INTER_NEAREST).astype(bool)
    masked = crop.copy()
    masked[~mask] = _BACKGROUND
    return crop, masked, mask
