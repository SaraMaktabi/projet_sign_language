"""Compte les photos réelles et vérifie les recadrages MediaPipe."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from src.data_utils import REAL_DIR, iter_real_photos, load_label_mapping, read_photo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REAL_DIR, help="Dossier des photos réelles")
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error(f"Dossier introuvable : {args.root}")

    from src.preprocess import crop_hand

    counts = defaultdict(Counter)
    found, readable, detected = Counter(), Counter(), Counter()
    issues = []
    letters = [letter for _, letter in sorted(load_label_mapping().items())]
    for photo in iter_real_photos(args.root):
        found[photo.person] += 1
        relative_path = photo.path.relative_to(args.root)
        try:
            image = read_photo(photo.path)
        except OSError:
            issues.append((relative_path, "image illisible"))
            continue
        readable[photo.person] += 1
        counts[photo.person][photo.letter] += 1
        crop = crop_hand(image)
        if crop is not None and crop.size:
            detected[photo.person] += 1
        else:
            issues.append((relative_path, "aucun recadrage"))

    people = sorted(path.name for path in args.root.iterdir() if path.is_dir())
    print("Photos lisibles par lettre")
    print(f"{'Personne':<14}" + " ".join(f"{letter:>3}" for letter in letters))
    for person in people:
        print(f"{person:<14}" + " ".join(f"{counts[person][letter]:>3}" for letter in letters))
    for person in people:
        missing = ", ".join(letter for letter in letters if not counts[person][letter])
        print(f"{person}: {readable[person]}/{found[person]} photos lisibles, "
              f"{detected[person]}/{readable[person]} recadrages, "
              f"lettres manquantes : {missing or 'aucune'}")
    total = sum(readable.values())
    hands = sum(detected.values())
    rate = f" ({hands / total:.1%})" if total else ""
    print(f"Total : {total} lisibles, {sum(found.values()) - total} illisibles, "
          f"{hands}/{total} recadrages{rate}")
    for path, reason in issues:
        print(f"  {path} : {reason}")


if __name__ == "__main__":
    main()
