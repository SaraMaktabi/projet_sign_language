"""Descripteur géométrique à partir des 21 points 2D de MediaPipe."""

import numpy as np


# Index des articulations depuis la base jusqu'au bout de chaque doigt.
_FINGERS = np.arange(1, 21).reshape(5, 4)
_DISTANCE_PAIRS = np.triu_indices(21, k=1)
_PALM_BASES = [5, 9, 13, 17]


def describe_hand(points):
    """Retourne les positions, distances et cosinus d'angles normalisés."""
    points = np.asarray(points, dtype=np.float64)
    if points.shape != (21, 2) or not np.isfinite(points).all():
        return None

    centered = points - points[0]  # Origine au poignet.
    scale = np.median(np.linalg.norm(centered[_PALM_BASES], axis=1))
    if scale <= 0:
        return None
    normalized = centered / scale

    first, second = _DISTANCE_PAIRS
    distances = np.linalg.norm(normalized[first] - normalized[second], axis=1)

    # Trois angles par doigt, dont l'angle à la base par rapport au poignet.
    chains = np.column_stack((np.zeros(len(_FINGERS), dtype=int), _FINGERS))
    joints = normalized[chains]
    to_previous = joints[:, :-2] - joints[:, 1:-1]
    to_next = joints[:, 2:] - joints[:, 1:-1]
    lengths = np.linalg.norm(to_previous, axis=2) * np.linalg.norm(to_next, axis=2)
    if np.any(lengths <= 0):
        return None
    cosines = np.sum(to_previous * to_next, axis=2) / lengths
    return np.concatenate((normalized.ravel(), distances, np.clip(cosines, -1, 1).ravel()))
