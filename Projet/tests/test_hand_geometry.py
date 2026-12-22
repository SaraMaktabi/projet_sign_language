"""Le descripteur de 267 valeurs et ses invariances (chapitre 5 du cours de vision)."""

import numpy as np
import pytest

from src.hand_geometry import describe_hand


COORDS = slice(0, 42)
DISTANCES = slice(42, 252)
COSINES = slice(252, 267)


def main_synthetique():
    """21 points plausibles : poignet, pouce, puis quatre doigts légèrement pliés."""
    return np.array([
        [0.0, 0.0],                                                   # 0 poignet
        [-0.40, -0.30], [-0.70, -0.60], [-0.90, -0.90], [-1.00, -1.20],  # pouce
        [-0.30, -1.00], [-0.35, -1.50], [-0.38, -1.80], [-0.40, -2.00],  # index
        [0.00, -1.05], [0.02, -1.60], [0.03, -1.90], [0.05, -2.15],      # majeur
        [0.30, -1.00], [0.33, -1.45], [0.36, -1.70], [0.40, -1.90],      # annulaire
        [0.55, -0.90], [0.62, -1.20], [0.66, -1.40], [0.70, -1.55],      # auriculaire
    ])


def tourner(points, degres):
    angle = np.radians(degres)
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    return points @ rotation.T


def test_le_descripteur_a_267_valeurs():
    descriptor = describe_hand(main_synthetique())

    assert descriptor.shape == (267,)
    assert 21 * 2 + 21 * 20 // 2 + 5 * 3 == 267  # coordonnées + paires + 3 angles par doigt


def test_le_poignet_est_l_origine_et_la_paume_mesure_1():
    coords = describe_hand(main_synthetique())[COORDS].reshape(21, 2)

    assert np.allclose(coords[0], 0)
    assert np.median(np.linalg.norm(coords[[5, 9, 13, 17]], axis=1)) == pytest.approx(1)


def test_les_distances_sont_positives_et_les_cosinus_bornes():
    descriptor = describe_hand(main_synthetique())

    assert np.all(descriptor[DISTANCES] > 0)
    assert np.all(np.abs(descriptor[COSINES]) <= 1)


def test_invariant_en_translation():
    points = main_synthetique()

    assert np.allclose(describe_hand(points + [123.0, -45.0]), describe_hand(points))


@pytest.mark.parametrize("facteur", [0.2, 3.7, 640])
def test_invariant_en_echelle(facteur):
    """Une main plus loin de la caméra paraît plus petite : le descripteur ne change pas."""
    points = main_synthetique()

    assert np.allclose(describe_hand(points * facteur + [50, 80]), describe_hand(points))


def test_la_rotation_change_les_coordonnees_mais_pas_les_distances_ni_les_angles():
    """Invariance partielle voulue : l'orientation distingue G/Q, H/U, K/P."""
    original = describe_hand(main_synthetique())
    tournee = describe_hand(tourner(main_synthetique(), 90))

    assert not np.allclose(tournee[COORDS], original[COORDS])
    assert np.allclose(tournee[DISTANCES], original[DISTANCES])
    assert np.allclose(tournee[COSINES], original[COSINES])


def test_le_miroir_change_les_coordonnees():
    """Main gauche contre main droite : la forme miroir n'est pas la même lettre."""
    points = main_synthetique()
    miroir = points * [-1, 1]

    assert not np.allclose(describe_hand(miroir)[COORDS], describe_hand(points)[COORDS])


def test_la_mediane_resiste_a_une_base_de_doigt_aberrante():
    """Comme le filtre médian du chapitre 3 : un point faux ne fausse pas l'échelle."""
    points = main_synthetique()
    aberrant = points.copy()
    aberrant[17] *= 8  # base de l'auriculaire très mal placée

    bases = [5, 9, 13, 17]
    avant = np.median(np.linalg.norm(points[bases], axis=1))
    apres = np.median(np.linalg.norm(aberrant[bases], axis=1))
    moyenne_apres = np.mean(np.linalg.norm(aberrant[bases], axis=1))
    assert abs(apres - avant) < 0.05 < abs(moyenne_apres - avant)


@pytest.mark.parametrize(
    "points",
    [
        np.zeros((20, 2)),                       # un point manquant
        np.zeros((21, 3)),                       # mauvaise dimension
        np.full((21, 2), np.nan),                # valeurs non finies
        np.zeros((21, 2)),                       # tous les points au poignet : échelle nulle
    ],
    ids=["20 points", "3 coordonnées", "NaN", "échelle nulle"],
)
def test_une_main_invalide_ne_donne_pas_de_descripteur(points):
    assert describe_hand(points) is None


def test_deux_articulations_confondues_ne_donnent_pas_de_descripteur():
    points = main_synthetique()
    points[7] = points[6]  # angle indéfini sur l'index

    assert describe_hand(points) is None
