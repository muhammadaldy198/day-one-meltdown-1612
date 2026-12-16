import os
import struct
import subprocess
import sys
import unittest


class EntryTest(unittest.TestCase):
    def run_main(self):
        subprocess.run([sys.executable, "-P", "-s", "main.py"],
                       check=True, timeout=60)
        with open("/output/entry.png", "rb") as f:
            return f.read()

    def test_gate_png_1024_under_1mib(self):
        data = self.run_main()
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        w, h = struct.unpack(">II", data[16:24])
        self.assertEqual((w, h), (1024, 1024))
        self.assertLessEqual(len(data), 1048576)

    def test_deterministic(self):
        self.assertEqual(self.run_main(), self.run_main())

    def test_stdlib_only(self):
        src = open("main.py").read()
        for banned in ("PIL", "numpy", "requests", "urllib", "socket"):
            self.assertNotIn(banned, src)


if __name__ == "__main__":
    unittest.main()
