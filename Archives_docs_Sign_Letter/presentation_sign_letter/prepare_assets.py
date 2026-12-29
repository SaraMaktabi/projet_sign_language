"""Recrée les figures à partir des données et du code de Sign Letter."""

from pathlib import Path
from shutil import copyfile
from unittest.mock import patch
import json
import re
import sys

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parent
PROJECT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT.parents[1]
sys.path.insert(0, str(PROJECT))

from src.data_utils import read_photo
from src.preprocess import crop_hand_with_landmarks
from src.preprocess_mask import _HAND_CHAINS, masked_hand_crops


ASSETS = ROOT / 'assets'
ASSETS.mkdir(exist_ok=True)
EXAMPLES = {}


def save(key, array):
    if array.ndim == 3:
        array = cv2.cvtColor(array, cv2.COLOR_BGR2RGB)
    image = Image.fromarray(array)
    image.thumbnail((1100, 1100), Image.Resampling.LANCZOS)
    image.save(ASSETS / f'{key}.png', optimize=True)
    return image.width, image.height


def example(person, letter, key):
    photos = sorted(path for path in (PROJECT / 'data/real' / person / letter).iterdir()
                    if path.suffix.lower() in ('.jpg', '.jpeg', '.png'))
    for photo in photos:
        image = read_photo(photo)
        crop, points = crop_hand_with_landmarks(image)
        if points is not None and crop.size:
            EXAMPLES[key] = str(photo.relative_to(PROJECT)).replace('\\', '/')
            return image, crop, points
    raise RuntimeError(f'Main non détectée pour {key}')


def pack(array, points):
    h, w = array.shape[:2]
    return (points / np.array([w, h])).round(6).tolist()


def square_center(arr):
    h, w = arr.shape[:2]
    side = min(h, w)
    y, x = (h - side) // 2, (w - side) // 2
    return arr[y:y + side, x:x + side]


hero, hero_crop, hero_points = example('malak', 'B', 'hero')
save('hero', hero_crop)
save('real-B', hero)
data = {'chains': _HAND_CHAINS, 'hero': pack(hero_crop, hero_points)}
for person, letter in [('zineb', 'L'), ('salma', 'Y')]:
    photo, _, _ = example(person, letter, f'real-{letter}')
    save(f'real-{letter}', photo)

photo, crop, points = example('zineb', 'L', 'preprocess')
match = cv2.matchTemplate(cv2.cvtColor(photo, cv2.COLOR_BGR2GRAY),
                          cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), cv2.TM_SQDIFF_NORMED)
_, _, (x, y), _ = cv2.minMaxLoc(match)
h, w = photo.shape[:2]
ch, cw = crop.shape[:2]
save('prep-original', photo)
save('prep-crop', crop)
save('prep-gray', cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY))
small = cv2.resize(square_center(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)),
                   (28, 28), interpolation=cv2.INTER_AREA)
save('prep-small', cv2.resize(small, (252, 252), interpolation=cv2.INTER_NEAREST))
data['detect'] = {
    'points': pack(photo, points + [x, y]),
    'box': [x/w, y/h, cw/w, ch/h],
    'sample': int(small[14, 14]),
}

# Capture les états de l’algorithme sans modifier le prétraitement du projet.
original_grabcut, original_close = cv2.grabCut, cv2.morphologyEx
intermediates = {}


def capture_seeds(image, seeds, *args):
    intermediates['seeds'] = seeds.copy()
    return original_grabcut(image, seeds, *args)


def capture_closing(source, operation, kernel):
    if operation == cv2.MORPH_CLOSE:
        intermediates['raw'] = source.copy()
    return original_close(source, operation, kernel)


seg, _, seg_points = example('malak', 'Y', 'grabcut')
with patch('cv2.grabCut', capture_seeds), patch('cv2.morphologyEx', capture_closing):
    seg_crop, masked, mask = masked_hand_crops(seg)
assert mask is not None and 'raw' in intermediates and 'seeds' in intermediates
save('gc-original', seg_crop)
save('gc-raw', intermediates['raw'] * 255)
save('gc-close', mask.astype('uint8') * 255)
save('gc-result', masked)
seed_colors = np.array([[31, 39, 35], [132, 221, 42], [75, 98, 76], [196, 236, 178]],
                       dtype='uint8')
save('gc-seeds', seed_colors[intermediates['seeds']])
data['grabcut'] = pack(seg_crop, seg_points)

for letter in ('G', 'Q'):
    _, roi, joints = example('malak', letter, letter)
    data[letter] = pack(roi, joints)

labels = json.loads((PROJECT / 'data/idx_to_letter.json').read_text(encoding='utf-8'))
with np.load(PROJECT / 'data/sign_mnist_prepared.npz') as source:
    x_train, y_train, y_test = source['X_train'], source['y_train'], source['y_test']
    data['dataset'] = {'train': len(y_train), 'test': len(y_test), 'classes': len(labels)}
    for letter in ('A', 'B', 'L', 'Y'):
        index = next(int(key) for key, value in labels.items() if value == letter)
        sample = x_train[np.flatnonzero(y_train == index)[0], :, :, 0]
        pixels = np.rint(sample * 255).astype('uint8')
        save(f'mnist-{letter}', cv2.resize(pixels, (252, 252), interpolation=cv2.INTER_NEAREST))
        if letter == 'B':
            base = sample

# Exemples indépendants illustrant les opérations du notebook 03b.
rng = np.random.default_rng(42)
augmentations = {
    'source': base,
    'rotation': cv2.warpAffine(base, cv2.getRotationMatrix2D((13.5, 13.5), 14, 1), (28, 28),
                               borderMode=cv2.BORDER_REFLECT_101),
    'translation': cv2.warpAffine(base, np.float32([[1, 0, 3], [0, 1, -3]]), (28, 28),
                                  borderMode=cv2.BORDER_REFLECT_101),
    'zoom': cv2.warpAffine(base, cv2.getRotationMatrix2D((13.5, 13.5), 0, 1.25), (28, 28),
                           borderMode=cv2.BORDER_REFLECT_101),
    'contraste': (base - base.mean()) * 1.4 + base.mean(),
    'luminosite': base + .22,
    'bruit': base + rng.normal(0, .05, base.shape),
}
for key, transformed in augmentations.items():
    pixels = np.rint(np.clip(transformed, 0, 1) * 255).astype('uint8')
    save(f'aug-{key}', cv2.resize(pixels, (252, 252), interpolation=cv2.INTER_NEAREST))

data['examples'] = EXAMPLES
(ASSETS / 'geometry.json').write_text(json.dumps(data, indent=2), encoding='utf-8')

for name in ('results', 'real_results', 'vision_mask_results', 'lopo_results',
             'landmarks_lopo_results'):
    copyfile(PROJECT / 'docs' / f'{name}.json', ASSETS / f'{name}.json')

css = (PROJECT / 'app/src/styles.css').read_text(encoding='utf-8')
declarations = css.split('}', 1)[0]
palette = dict(re.findall(r'--([\w-]+):\s*#([0-9a-fA-F]+)', declarations))
palette['background'] = re.search(r'\bbackground:\s*#([0-9a-fA-F]+)', declarations).group(1)
palette['dark'] = re.search(r'background:\s*#(14261f)', css, re.IGNORECASE).group(1)
palette = {key: (value*2 if len(value) == 3 and value == 'fff' else value).upper()
           for key, value in palette.items()}
(ASSETS / 'palette.json').write_text(json.dumps(palette, indent=2), encoding='utf-8')
print(f'Ressources générées dans {ASSETS}')
