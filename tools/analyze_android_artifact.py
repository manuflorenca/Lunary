"""Inspect APK/AAB ZIP contents and 16 KiB ELF load alignment."""
from __future__ import annotations

import argparse
import struct
import zipfile
from collections import defaultdict
from pathlib import Path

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
    alignments = []
    for index in range(phnum):
        offset = phoff + index * phentsize
        if offset + phentsize > len(data):
            return None
        header = struct.unpack_from(fmt, data, offset)
        if header[0] == 1:  # PT_LOAD
            alignments.append(header[-1])
    return alignments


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
