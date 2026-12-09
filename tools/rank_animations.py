"""Compare every Luna animation with a candidate in a separate directory."""
import argparse
import csv
from pathlib import Path
from time import perf_counter
from PIL import ImageChops, ImageStat
from prototype_webp_compression import load_frames


def compare(path, quality, output):
    start = perf_counter()
    frames, durations, loop = load_frames(path)
    before_ms = (perf_counter() - start) * 1000
    target = output / path.relative_to("assets")
    target.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(target, save_all=True, append_images=frames[1:], quality=quality,
                   method=4, duration=durations, loop=loop, exact=True)
    start = perf_counter()
    decoded, times, repeat = load_frames(target)
    after_ms = (perf_counter() - start) * 1000
    if times != durations or repeat != loop:
        raise ValueError(f"Timing mismatch in {path}")
    error = 0
    alpha = 0
    for original, candidate in zip(frames, decoded):
        diff = ImageChops.difference(original, candidate)
        alpha += sum(diff.getchannel("A").histogram()[1:])
        error += sum(ImageStat.Stat(diff.convert("RGB")).mean) / 3
    return (str(path), path.stat().st_size - target.stat().st_size, path.stat().st_size,
            target.stat().st_size, *frames[0].size, len(frames), sum(times), alpha,
            round(error/len(frames), 3), round(before_ms, 2), round(after_ms, 2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--quality", type=int, default=90)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output directory")
    rows = [compare(p, args.quality, args.output) for p in sorted(Path("assets").rglob("*.webp"))]
    with (args.output / "ranking.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("path saved original candidate width height frames duration_ms alpha_differences rgb_mae decode_before_ms decode_after_ms".split())
        writer.writerows(sorted(rows, key=lambda row: -row[1]))
