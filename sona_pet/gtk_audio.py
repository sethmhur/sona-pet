"""Question sounds for Sona Pet, played with GStreamer.

No speech of its own: the screen reader reads everything. This only
plays the sound files a teacher attached to questions.
"""

from . import gtk_env

gtk_env.ensure()

import gi  # noqa: E402

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

Gst.init(None)


class Player:
    """Plays one sound file at a time through a playbin pipeline."""

    def __init__(self, sink=None):
        # Tests pass a fake sink so nothing audible plays.
        self.sink = sink
        self.pipe = None

    def play(self, path, done=None):
        """Play a file. done(success) runs on the main loop at the end."""
        import urllib.parse
        self.stop()
        self.pipe = Gst.ElementFactory.make("playbin", "sona-pet")
        if self.sink is not None:
            self.pipe.set_property("audio-sink", self.sink)
        uri = "file://" + urllib.parse.quote(path)
        self.pipe.set_property("uri", uri)
        bus = self.pipe.get_bus()
        bus.add_signal_watch()
        if done is not None:
            from gi.repository import GLib

            def on_message(_bus, message):
                kind = message.type
                if kind == Gst.MessageType.EOS:
                    done(True)
                elif kind == Gst.MessageType.ERROR:
                    done(False)
                else:
                    return True
                bus.remove_signal_watch()
                return False

            bus.connect("message", on_message)
        self.pipe.set_state(Gst.State.PLAYING)

    def stop(self):
        if self.pipe is not None:
            self.pipe.set_state(Gst.State.NULL)
            self.pipe = None

    def play_to_end(self, path, timeout_ms=10000):
        """Play a file to the end, blocking. Returns True on success."""
        import urllib.parse
        pipe = Gst.ElementFactory.make("playbin", "sona-pet-test")
        fake = Gst.ElementFactory.make("fakesink", "sink")
        pipe.set_property("audio-sink", fake)
        uri = "file://" + urllib.parse.quote(path)
        pipe.set_property("uri", uri)
        bus = pipe.get_bus()
        pipe.set_state(Gst.State.PLAYING)
        message = bus.timed_pop_filtered(
            timeout_ms * Gst.MSECOND,
            Gst.MessageType.EOS | Gst.MessageType.ERROR)
        pipe.set_state(Gst.State.NULL)
        return message is not None and message.type == Gst.MessageType.EOS
