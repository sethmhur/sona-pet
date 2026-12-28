"""Headless tests for gtk_env path filtering. Needs no display."""

import os
import tempfile
import unittest

from sona_pet import gtk_env


def write(path, magic):
    with open(path, "wb") as handle:
        handle.write(magic)


class GtkEnvTest(unittest.TestCase):
    def test_elf_class(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        elf32 = os.path.join(tmp.name, "lib32.so")
        elf64 = os.path.join(tmp.name, "lib64.so")
        text = os.path.join(tmp.name, "note.txt")
        write(elf32, b"\x7fELF\x01rest")
        write(elf64, b"\x7fELF\x02rest")
        write(text, b"hello")
        self.assertEqual(gtk_env._elf_class(elf32), "32")
        self.assertEqual(gtk_env._elf_class(elf64), "64")
        self.assertIsNone(gtk_env._elf_class(text))
        self.assertIsNone(gtk_env._elf_class(
            os.path.join(tmp.name, "missing.so")))

    def test_usable_dirs_drops_32bit_packages(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)

        def package(name, magic):
            lib = os.path.join(tmp.name, name, "lib")
            typelibs = os.path.join(lib, "girepository-1.0")
            os.makedirs(typelibs)
            write(os.path.join(lib, "lib%s.so.0" % name), magic)
            return typelibs

        good = package("good", b"\x7fELF\x02rest")
        bad = package("bad", b"\x7fELF\x01rest")
        bare = os.path.join(tmp.name, "bare", "lib", "girepository-1.0")
        os.makedirs(bare)
        kept = gtk_env.usable_dirs([bad, good, bare])
        self.assertEqual(kept, [os.path.abspath(good),
                               os.path.abspath(bare)])

    def test_usable_dirs_checks_inside_plugin_folders(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        plugins = os.path.join(tmp.name, "pkg", "lib", "gstreamer-1.0")
        os.makedirs(plugins)
        write(os.path.join(plugins, "libgsttest.so"), b"\x7fELF\x01x")
        self.assertEqual(gtk_env.usable_dirs([plugins]), [])


if __name__ == "__main__":
    unittest.main()
