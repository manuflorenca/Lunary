"""Build a visual base-plus-accessory comparison from existing animations."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageSequence


def read_animation(path: Path) -> tuple[list[Image.Image], list[int], int]:
    with Image.open(path) as animation:
        frames = []
        durations = []
        for index in range(animation.n_frames):
            animation.seek(index)
            frames.append(animation.convert("RGBA").copy())
            durations.append(animation.info.get("duration", 100))
        return frames, durations, animation.info.get("loop", 0)


def make_overlay(base: Image.Image, dressed: Image.Image) -> Image.Image:
    difference = ImageChops.difference(base, dressed).convert("RGB")
    mask = difference.getbbox()
    overlay = dressed.copy()
    if mask is None:
        overlay.putalpha(0)
        return overlay

    changed = ImageChops.difference(base, dressed).convert("RGB").convert("L")
    changed = changed.point(lambda value: 255 if value else 0)
    overlay.putalpha(ImageChops.multiply(dressed.getchannel("A"), changed))
    return overlay


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=Path("assets/luna/luna_idle.webp"))
    parser.add_argument("--dressed", type=Path, default=Path("assets/accessories/crown/luna_idle.webp"))
    parser.add_argument("--output", type=Path, default=Path("experiments/luna_layer_prototype"))
    args = parser.parse_args()

    base_frames, base_durations, base_loop = read_animation(args.base)
    dressed_frames, dressed_durations, dressed_loop = read_animation(args.dressed)
    if len(base_frames) != len(dressed_frames):
        raise SystemExit("Animation frame counts differ, so the frames cannot be aligned safely.")
    if base_durations != dressed_durations or base_loop != dressed_loop:
        raise SystemExit("Animation timing differs, so the frames cannot be compared safely.")
    if any(base.size != dressed.size for base, dressed in zip(base_frames, dressed_frames)):
        raise SystemExit("Animation frame dimensions differ.")

    args.output.mkdir(parents=True, exist_ok=True)
    overlays = []
    composites = []
    total_pixels = 0
    different_pixels = 0
    for base, dressed in zip(base_frames, dressed_frames):
        overlay = make_overlay(base, dressed)
        composite = Image.alpha_composite(base, overlay)
        overlays.append(overlay)
        composites.append(composite)
        difference = ImageChops.difference(dressed, composite).convert("RGB").convert("L")
        histogram = difference.histogram()
        different_pixels += sum(histogram[1:])
        total_pixels += difference.width * difference.height

    base_frames[0].save(args.output / "base.webp", save_all=True,
                        append_images=base_frames[1:], duration=base_durations,
                        loop=base_loop, lossless=True, exact=True)
    overlays[0].save(args.output / "accessory_overlay.webp", save_all=True,
                     append_images=overlays[1:], duration=base_durations,
                     loop=base_loop, lossless=True, exact=True)
    composites[0].save(args.output / "reconstructed.webp", save_all=True,
                       append_images=composites[1:], duration=base_durations,
                       loop=base_loop, lossless=True, exact=True)
    canvas = Image.new("RGBA", (base_frames[0].width * 3, base_frames[0].height))
    for column, frame in enumerate((base_frames[0], composites[0], dressed_frames[0])):
        canvas.alpha_composite(frame, (column * frame.width, 0))
    canvas.save(args.output / "comparison.png", optimize=True)
    percentage = different_pixels * 100 / total_pixels if total_pixels else 0
    print(f"Frames: {len(base_frames)}")
    print(f"Duration: {sum(base_durations)} ms")
    print(f"Pixels differing after overlay: {different_pixels}/{total_pixels} ({percentage:.4f}%)")
    print(f"Saved prototype to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
