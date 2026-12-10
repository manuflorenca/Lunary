"""Measure exact reconstruction from an aligned base and compressed RGBA residuals."""
import argparse
import struct
import zlib
from time import perf_counter
from PIL import Image, ImageChops
from prototype_webp_compression import load_frames


def align(frame, box):
    left, top, right, bottom = box
    body = frame.crop(frame.getchannel("A").getbbox())
    body = body.resize((right-left, bottom-top), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", frame.size)
    canvas.paste(body, (left, top))
    return canvas


def measure(base, dressed):
    bases, times, loop = load_frames(base)
    dressed_frames, other_times, other_loop = load_frames(dressed)
    if times != other_times or loop != other_loop:
        raise ValueError("Timelines differ")
    size = 0
    decode_ms = 0
    for frame, target in zip(bases, dressed_frames):
        if frame.size != target.size:
            raise ValueError("Different canvas sizes")
        box = target.getchannel("A").getbbox()
        reference = align(frame, box)
        residual = ImageChops.subtract_modulo(target, reference)
        # Store position/scale and losslessly compressed correction per frame.
        payload = struct.pack("<4H", *box) + zlib.compress(residual.tobytes(), 9)
        start = perf_counter()
        correction = Image.frombytes("RGBA", frame.size, zlib.decompress(payload[8:]))
        result = ImageChops.add_modulo(align(frame, struct.unpack("<4H", payload[:8])), correction)
        decode_ms += (perf_counter()-start)*1000
        assert result.tobytes() == target.tobytes()
        size += len(payload)
    print(dressed, len(times), size, round(decode_ms, 2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("dressed")
    args = parser.parse_args()
    measure(args.base, args.dressed)
