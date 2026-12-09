"""Inspect APK/AAB ZIP contents and 16 KiB ELF load alignment."""
from __future__ import annotations

import argparse
import hashlib
import tempfile
import shutil
import struct
import zipfile
from collections import defaultdict
from pathlib import Path, PurePosixPath

PAGE_SIZE = 16 * 1024


def elf_load_alignment(data: bytes) -> list[int] | None:
    if len(data) < 64 or data[:4] != b"\x7fELF":
        return None
    elf_class = data[4]
    byte_order = data[5]
    if elf_class not in (1, 2) or byte_order not in (1, 2):
        return None
    endian = "<" if byte_order == 1 else ">"
    if elf_class == 2:
        phoff = struct.unpack_from(endian + "Q", data, 32)[0]
        phentsize, phnum = struct.unpack_from(endian + "HH", data, 54)
        fmt, align_offset = endian + "IIQQQQQQ", 48
    else:
        phoff = struct.unpack_from(endian + "I", data, 28)[0]
        phentsize, phnum = struct.unpack_from(endian + "HH", data, 42)
        fmt, align_offset = endian + "IIIIIIII", 28
    if phentsize < struct.calcsize(fmt):
        return None
    alignments = []
    for index in range(phnum):
        offset = phoff + index * phentsize
        if offset + phentsize > len(data):
            return None
        header = struct.unpack_from(fmt, data, offset)
        if header[0] == 1:  # PT_LOAD
            alignments.append(header[-1])
    return alignments or None


def category(name):
    path = PurePosixPath(name.lower())
    for package in ("pillow.libs", "pil", "flet", "flet_audio", "flet_notifications"):
        if package in path.parts:
            return package
    if path.name == "libflutter.so":
        return "Flutter engine"
    if path.name == "libapp.so":
        return "Dart AOT"
    if "python" in path.name or path.suffix in (".py", ".pyc"):
        return "Python"
    if path.suffix == ".so":
        return "Outras bibliotecas nativas"
    if path.suffix in (".ttf", ".wav", ".ogg", ".png", ".webp", ".ico"):
        return "Mídia e fontes"
    if "res" in path.parts or path.suffix in (".dex", ".arsc"):
        return "Android"
    return "Outros"


def inventory(archive, *, nested=False):
    totals = defaultdict(lambda: [0, 0])
    duplicates = defaultdict(list)
    for entry in archive.infolist():
        if entry.is_dir():
            continue
        name = entry.filename
        values = totals[category(name)]
        values[0] += entry.compress_size
        values[1] += entry.file_size
        with archive.open(entry) as stream:
            duplicates[hashlib.file_digest(stream, "sha256").digest()].append(name)
        if set(PurePosixPath(name).parts) & {"docs", "tests", "tools", "experiments"}:
            print("Revisar origem:", name)
        if not nested and name.lower().endswith((".zip", ".whl")):
            with tempfile.TemporaryFile() as temp, archive.open(entry) as stream:
                shutil.copyfileobj(stream, temp)
                if zipfile.is_zipfile(temp):
                    with zipfile.ZipFile(temp) as child:
                        print("Conteúdo interno de", name)
                        inventory(child, nested=True)
    print("Categoria | bytes comprimidos | bytes descomprimidos")
    for label, (packed, raw) in sorted(totals.items(), key=lambda item: -item[1][0]):
        print(label, packed, raw, sep=" | ")
    for names in duplicates.values():
        if len(names) > 1:
            print("Conteúdo idêntico:", ", ".join(names))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path, help="Path to an APK or AAB")
    args = parser.parse_args()
    if not args.artifact.is_file():
        parser.error(f"File not found: {args.artifact}")

    print(f"Artifact: {args.artifact}")
    print(f"Size: {args.artifact.stat().st_size:,} bytes")
    groups: dict[str, int] = defaultdict(int)
    native = []
    with zipfile.ZipFile(args.artifact) as archive:
        inventory(archive)
        entries = [entry for entry in archive.infolist() if not entry.is_dir()]
        print(f"Files: {len(entries)}")
        for entry in entries:
            top = entry.filename.split("/", 1)[0] or "[root]"
            groups[top] += entry.file_size
            if entry.filename.endswith(".so"):
                native.append(entry)
        print("Largest entries (uncompressed):")
        for entry in sorted(entries, key=lambda item: item.file_size, reverse=True)[:30]:
            print(f"{entry.file_size:>12,} bytes  {entry.filename}")
        print("Top-level groups (uncompressed):")
        for name, size in sorted(groups.items(), key=lambda item: item[1], reverse=True):
            print(f"{size:>12,} bytes  {name}/")
        print("Native libraries (ELF PT_LOAD p_align):")
        failed = False
        if not native:
            print("No .so files found")
        for entry in native:
            alignment = elf_load_alignment(archive.read(entry))
            if alignment is None:
                print(f"UNKNOWN       {entry.filename}")
                failed = True
            else:
                values = ", ".join(f"0x{value:x}" for value in alignment)
                compatible = all(value >= PAGE_SIZE for value in alignment)
                status = "16-KiB aligned" if compatible else "CHECK REQUIRED"
                print(f"{status}: {values}  {entry.filename}")
                failed |= not compatible
    print("Alignment result: review UNKNOWN/CHECK REQUIRED entries with Android tooling.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
