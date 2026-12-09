"""Model ZIP payload savings without changing the input APK or its signature."""
import argparse
from copy import copy
from io import BytesIO
from pathlib import Path
import zlib
from zipfile import ZipFile


def packed_size(data):
    compressor = zlib.compressobj(6, zlib.DEFLATED, -15)
    return len(compressor.compress(data) + compressor.flush())


def measure(path, candidates):
    with ZipFile(path) as apk, ZipFile(BytesIO(apk.read('assets/app.zip'))) as app:
        libs = [f for f in apk.infolist() if f.filename.endswith('.so')]
        print('native (packed, deflate model)', sum(f.compress_size for f in libs),
              sum(packed_size(apk.read(f)) for f in libs))
        if not any(n.endswith('.ogg') for n in app.namelist()):
            raise ValueError('The model requires the experimental APK with OGG and WAV')
        for mode in ('baseline', 'safe', 'ogg', 'ogg-q90'):
            if mode == 'ogg-q90' and not candidates:
                continue
            output = BytesIO()
            with ZipFile(output, 'w') as rebuilt:
                for entry in app.infolist():
                    name = entry.filename
                    data = app.read(entry)
                    if mode != 'baseline':
                        if name in ('README.md', 'CHANGELOG.md') or name.startswith('screens/atualizar_darkmode_'):
                            continue
                        if mode.startswith('ogg') and name.startswith('assets/sounds/') and name.endswith('.wav'):
                            continue
                        if name.startswith('assets/') and name.endswith(('.png', '.webp')) and Path(name).is_file():
                            data = Path(name).read_bytes()
                            if mode == 'ogg-q90' and name.endswith('.webp'):
                                sample = candidates / Path(name).relative_to('assets')
                                if sample.is_file() and sample.stat().st_size < len(data):
                                    data = sample.read_bytes()
                    rebuilt.writestr(copy(entry), data)
            print(mode, len(output.getbuffer()), packed_size(output.getvalue()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('apk', type=Path)
    parser.add_argument('--candidates', type=Path)
    args = parser.parse_args()
    measure(args.apk, args.candidates)
