import struct
import unittest

from tools.analyze_android_artifact import PAGE_SIZE, elf_load_alignment


class AndroidArtifactTests(unittest.TestCase):
    def make_elf64(self, alignment):
        data = bytearray(120)
        data[:4] = b"\x7fELF"
        data[4:6] = bytes((2, 1))
        struct.pack_into("<Q", data, 32, 64)
        struct.pack_into("<HH", data, 54, 56, 1)
        struct.pack_into("<IIQQQQQQ", data, 64, 1, 5, 0, 0, 0, 0, 0, alignment)
        return bytes(data)

    def test_reads_load_segment_alignment(self):
        self.assertEqual(elf_load_alignment(self.make_elf64(PAGE_SIZE)), [PAGE_SIZE])

    def test_rejects_non_elf_data(self):
        self.assertIsNone(elf_load_alignment(b"not an ELF file"))


if __name__ == "__main__":
    unittest.main()
