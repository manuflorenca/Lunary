"""Create a lossily recompressed sample and compare it with the original."""
from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageChops


def load_frames(path: Path) -> tuple[list[Image.Image], list[int], int]:
    with Image.open(path) as animation:
        frames = []
        durations = []
        for index in range(animation.n_frames):
            animation.seek(index)
            frames.append(animation.convert("RGBA").copy())
            durations.append(animation.info.get("duration", 100))
        return frames, durations, animation.info.get("loop", 0)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--quality", type=int, default=90)
    args = parser.parse_args()
    frames, durations, loop = load_frames(args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(args.output, format="WEBP", save_all=True,
                    append_images=frames[1:], duration=durations, loop=loop,
                    quality=args.quality, method=4, exact=True)

    output_frames, output_durations, output_loop = load_frames(args.output)
    if len(frames) != len(output_frames) or durations != output_durations or loop != output_loop:
        raise SystemExit("Output changed the frame count or animation timing.")
    alpha_differences = sum(
        a.getchannel("A").tobytes() != b.getchannel("A").tobytes()
        for a, b in zip(frames, output_frames)
    )
    error = squared_error = samples = 0
    for original, compressed in zip(frames, output_frames):
        left = original.convert("RGB").tobytes()
        right = compressed.convert("RGB").tobytes()
        for a, b in zip(left, right):
            difference = abs(a - b)
            error += difference
            squared_error += difference * difference
            samples += 1
    mse = squared_error / samples if samples else 0
    psnr = math.inf if mse == 0 else 10 * math.log10(255 * 255 / mse)
    print(f"Source bytes: {args.source.stat().st_size}")
    print(f"Prototype bytes: {args.output.stat().st_size}")
    print(f"Frames: {len(frames)}")
    print(f"Duration: {sum(durations)} ms")
    print(f"Alpha frame differences: {alpha_differences}")
    print(f"Mean absolute RGB error: {error / samples:.4f}")
    print(f"RGB PSNR: {psnr:.2f} dB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
