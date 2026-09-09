#!/usr/bin/env python3
"""Export reviewed class artwork from an Obsidian vault (requires Pillow)."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageOps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vault", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    manifest = json.loads((root / "docs/class-art-manifest.json").read_text())
    destination = root / "assets/img/loth/classes/characters"
    assets = [asset for entry in manifest["classes"]
              for asset in [entry["portrait"], *entry["gallery"]]]

    # Check every source before writing any exports.
    for asset in assets:
        source = args.vault / asset["source"]
        if hashlib.sha256(source.read_bytes()).hexdigest() != asset["source_sha256"]:
            raise ValueError(f"Source changed; review its crop before exporting: {source}")
        left, top, right, bottom = asset["crop"]
        if not (0 <= left < right <= 1 and 0 <= top < bottom <= 1):
            raise ValueError(f"Invalid crop: {asset['file']}")

    destination.mkdir(parents=True, exist_ok=True)
    for asset in assets:
        with Image.open(args.vault / asset["source"]) as original:
            original = ImageOps.exif_transpose(original).convert("RGB")
            width, height = original.size
            left, top, right, bottom = asset["crop"]
            exported = original.crop((round(left * width), round(top * height),
                                      round(right * width), round(bottom * height)))
            # Retain source detail without inventing resolution through upscaling.
            exported.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
            exported.save(destination / asset["file"], "WEBP", quality=88, method=6)
            if asset["file"].endswith("-portrait.webp"):
                social = asset["file"].replace("-portrait.webp", "-social.jpg")
                exported.save(destination / social, "JPEG", quality=90, optimize=True)
    print(f"Exported {len(assets)} WebP images and {len(manifest['classes'])} JPEG social previews.")


if __name__ == "__main__":
    main()
