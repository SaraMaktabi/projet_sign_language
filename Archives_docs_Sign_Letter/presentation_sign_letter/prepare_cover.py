"""Reproduit le fond de l’accueil et intègre son illustration d’origine."""

from pathlib import Path
import argparse
import json

import numpy as np
from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / 'assets'
WIDTH, HEIGHT = 1920, 1080
PALETTE = json.loads((ASSETS / 'palette.json').read_text(encoding='utf-8'))


def rgb(value):
    return np.array([int(value[index:index + 2], 16) for index in (0, 2, 4)], dtype=np.float32)


def blend(canvas, tone, opacity):
    return canvas + (rgb(tone) - canvas) * opacity[..., None]


def make_cover(project):
    y, x = np.ogrid[0:HEIGHT, 0:WIDTH]
    top = round(.76 / 7.5 * HEIGHT)
    region = (y >= top)
    u, v = x / WIDTH, np.maximum(0, (y - top) / (HEIGHT - top))
    canvas = np.full((HEIGHT, WIDTH, 3), 255, dtype=np.float32)
    linear = np.clip((.55*u + .45*v - .44) / .96, 0, 1)
    canvas = blend(canvas, PALETTE['rose'], linear * .37 * region)
    for key, cx, cy, rx, ry in (
        ('peach', .88, .94, .39, .70),
        ('lavender', .03, .20, .40, .83),
    ):
        radial = np.clip(1 - np.sqrt(((u - cx) / rx)**2 + ((v - cy) / ry)**2), 0, 1)
        canvas = blend(canvas, PALETTE[key], radial * .86 * region)
    grids = ((x % 56 == 0) | ((y - top) % 56 == 0))
    canvas = blend(canvas, 'CDD9CD', grids * np.clip((v - .68) / .32, 0, 1) * .28)
    background = Image.fromarray(np.rint(canvas).astype(np.uint8))

    original = project / 'app/src/assets/signing-portrait.png'
    with Image.open(original) as illustration:
        size = round(5.98 / 7.5 * HEIGHT)
        figure = illustration.convert('RGB').resize((size, size), Image.Resampling.LANCZOS)
    left, upper = round(6.78 / (40 / 3) * WIDTH), round(.91 / 7.5 * HEIGHT)
    region = (left, upper, left + size, upper + size)
    background.paste(ImageChops.multiply(background.crop(region), figure), (left, upper))
    background.save(ASSETS / 'cover-landing.png', optimize=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path, nargs='?', default=ROOT.parents[1])
    make_cover(parser.parse_args().project)
