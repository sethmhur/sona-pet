"""Headless media tests: real decode of tones, real load of drawings."""
import os
import tempfile
import unittest

from sona_pet import gtk_audio, samples, storage
from sona_pet.gtk_widgets import load_picture


class MediaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = storage.Store(self.tmp.name)
        samples.ensure_samples(self.store)
        folder = os.path.join(self.tmp.name, "media")
        self.listen = os.path.join(folder, "sample-listening")
        self.shapes = os.path.join(folder, "sample-shapes")

    def tearDown(self):
        self.tmp.cleanup()

    def test_tones_decode_to_end(self):
        player = gtk_audio.Player()
        for name in ("high-tone.wav", "low-tone.wav"):
            self.assertTrue(
                player.play_to_end(os.path.join(self.listen, name)),
                name)

    def test_missing_sound_fails(self):
        player = gtk_audio.Player()
        self.assertFalse(player.play_to_end(
            os.path.join(self.listen, "nope.wav"), timeout_ms=2000))

    def test_drawings_load_and_scale(self):
        for name in ("circle.svg", "square.svg", "triangle.svg"):
            pixbuf = load_picture(os.path.join(self.shapes, name), 320)
            self.assertIsNotNone(pixbuf, name)
            self.assertLessEqual(max(pixbuf.get_width(),
                                     pixbuf.get_height()), 320)
        small = load_picture(os.path.join(self.shapes, "circle.svg"), 40)
        self.assertLessEqual(
            max(small.get_width(), small.get_height()), 40)

    def test_missing_picture_is_none(self):
        self.assertIsNone(load_picture(
            os.path.join(self.shapes, "nope.png"), 320))


if __name__ == "__main__":
    unittest.main()
