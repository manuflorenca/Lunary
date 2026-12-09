import io
import struct
import unittest
from contextlib import redirect_stdout
from zipfile import ZipFile
from tools.analyze_android_artifact import elf_load_alignment, inventory


class InventoryTests(unittest.TestCase):
    def test_nested_app_and_duplicate_contents(self):
        inner = io.BytesIO()
        with ZipFile(inner, 'w') as child:
            child.writestr('tests/example.py', 'pass')
            child.writestr('copy.py', 'pass')
        stream = io.BytesIO()
        with ZipFile(stream, 'w') as outer:
            outer.writestr('assets/app.zip', inner.getvalue())
        result = io.StringIO()
        with ZipFile(stream) as archive, redirect_stdout(result):
            inventory(archive)
        for expected in ('tests/example.py', 'Conteúdo idêntico', 'bytes comprimidos', 'Python'):
            self.assertIn(expected, result.getvalue())

    def test_empty_load_table_is_unknown(self):
        data = bytearray(64)
        data[:6] = b'\x7fELF\x02\x01'
        struct.pack_into('<H', data, 54, 56)
        self.assertIsNone(elf_load_alignment(data))
