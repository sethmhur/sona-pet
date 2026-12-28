"""Shared widgets for Sona Pet: answers, media, and small dialogs.

Every control gets a real label so the screen reader names it. No
custom drawing anywhere.
"""

from . import gtk_env

gtk_env.ensure()

import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GdkPixbuf  # noqa: E402

from . import models  # noqa: E402


def message(parent, text, kind=Gtk.MessageType.INFO):
    dialog = Gtk.MessageDialog(
        transient_for=parent, modal=True, message_type=kind,
        buttons=Gtk.ButtonsType.OK, text=text)
    dialog.run()
    dialog.destroy()


def ask_yes_no(parent, text):
    dialog = Gtk.MessageDialog(
        transient_for=parent, modal=True,
        message_type=Gtk.MessageType.QUESTION,
        buttons=Gtk.ButtonsType.YES_NO, text=text)
    answer = dialog.run()
    dialog.destroy()
    return answer == Gtk.ResponseType.YES


def labeled_row(label_text, widget):
    """A label bound to a control, so readers name the control."""
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    label = Gtk.Label(label=label_text, use_underline=True)
    label.set_mnemonic_widget(widget)
    box.pack_start(label, False, False, 0)
    box.pack_start(widget, True, True, 0)
    return box


def scrolled(child, min_height=120):
    view = Gtk.ScrolledWindow()
    view.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    view.set_min_content_height(min_height)
    view.add(child)
    return view


def set_accessible_name(widget, name):
    """Name a widget for the screen reader. Never raises."""
    try:
        accessible = widget.get_accessible()
    except Exception:
        return
    if accessible is None:
        return
    try:
        accessible.set_name(name)
    except Exception:
        pass


class AnswerWidget(Gtk.Box):
    """Answer controls for one question. get_answer may return None."""

    def __init__(self, question, prompt, saved=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.question = question
        qtype = question.get("type")
        self.add(Gtk.Label(label=prompt, xalign=0))
        self.radios = []
        # A radio group always keeps one button active, so "no answer
        # yet" needs its own hidden member holding the active state.
        self._none = None
        self.entry = None
        self.textview = None
        self.combos = []
        if qtype in ("choice_number", "choice_letter"):
            self._build_choice(question, saved)
        elif qtype == "true_false":
            self._build_bool(question, saved)
        elif qtype == "fill_blank":
            self.entry = Gtk.Entry()
            if isinstance(saved, str):
                self.entry.set_text(saved)
            self.add(labeled_row("_Answer:", self.entry))
        elif qtype == "essay":
            self.textview = Gtk.TextView()
            self.textview.set_wrap_mode(Gtk.WrapMode.WORD)
            if isinstance(saved, str):
                self.textview.get_buffer().set_text(saved)
            label = Gtk.Label(label="_Answer:", use_underline=True)
            label.set_mnemonic_widget(self.textview)
            self.add(label)
            self.add(scrolled(self.textview))
        elif qtype in ("matching_number", "matching_letter"):
            self._build_matching(question, saved)

    def _new_group(self):
        """A radio group whose active member starts out hidden."""
        self._none = Gtk.RadioButton()
        self._none.set_can_focus(False)
        return self._none

    def _build_choice(self, question, saved):
        style = models.question_style(question)
        frame = Gtk.Frame(label="Answers")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        group = self._new_group()
        for pos, choice in enumerate(question.get("choices", [])):
            tag = models.label_for(pos, style)
            radio = Gtk.RadioButton.new_with_mnemonic_from_widget(
                group, "_%s. %s" % (tag, choice))
            if saved == pos:
                radio.set_active(True)
            self.radios.append(radio)
            box.pack_start(radio, False, False, 0)
        if saved is None:
            self._none.set_active(True)
        frame.add(box)
        self.add(frame)

    def _build_bool(self, question, saved):
        picked = models.answer_text(question, saved)
        frame = Gtk.Frame(label="Answers")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        group = self._new_group()
        first = Gtk.RadioButton.new_with_mnemonic_from_widget(
            group, "_True")
        second = Gtk.RadioButton.new_with_mnemonic_from_widget(
            first, "_False")
        if picked == "True":
            first.set_active(True)
        elif picked == "False":
            second.set_active(True)
        else:
            self._none.set_active(True)
        self.radios = [first, second]
        box.pack_start(first, False, False, 0)
        box.pack_start(second, False, False, 0)
        frame.add(box)
        self.add(frame)

    def _build_matching(self, question, saved):
        style = models.question_style(question)
        choices = question.get("match_choices", [])
        if not isinstance(saved, dict):
            saved = {}
        grid = Gtk.Grid(column_spacing=6, row_spacing=4)
        for pos, item in enumerate(question.get("prompts", [])):
            label = Gtk.Label(label=item, xalign=0)
            combo = Gtk.ComboBoxText()
            combo.append("", "Pick one")
            for slot, choice in enumerate(choices):
                combo.append(str(slot), "%s. %s" % (
                    models.label_for(slot, style), choice))
            raw = saved.get(pos, saved.get(str(pos), ""))
            try:
                picked = int(raw)
            except (TypeError, ValueError):
                picked = -1
            combo.set_active_id(str(picked) if picked >= 0 else "")
            match_label = Gtk.Label(label="Match for %s:" % item,
                                    use_underline=True)
            match_label.set_mnemonic_widget(combo)
            grid.attach(label, 0, pos, 1, 1)
            grid.attach(match_label, 1, pos, 1, 1)
            grid.attach(combo, 2, pos, 1, 1)
            self.combos.append(combo)
        self.add(grid)

    def get_answer(self):
        qtype = self.question.get("type")
        if qtype in ("choice_number", "choice_letter"):
            for pos, radio in enumerate(self.radios):
                if radio.get_active():
                    return pos
            return None
        if qtype == "true_false":
            if self.radios[0].get_active():
                return "true"
            if self.radios[1].get_active():
                return "false"
            return None
        if qtype == "fill_blank":
            return self.entry.get_text()
        if qtype == "essay":
            buffer = self.textview.get_buffer()
            return buffer.get_text(buffer.get_start_iter(),
                                   buffer.get_end_iter(), False)
        if qtype in ("matching_number", "matching_letter"):
            result = {}
            for pos, combo in enumerate(self.combos):
                key = combo.get_active_id()
                if key:
                    result[str(pos)] = int(key)
            return result if result else None
        return None


IMAGE_SIZES = (("Small", 160), ("Normal", 320), ("Large", 640))


def load_picture(path, max_size):
    """Load an image scaled to fit max_size. Returns a pixbuf or None."""
    try:
        full = GdkPixbuf.Pixbuf.new_from_file(path)
    except Exception:
        full = None
    if full is None and path.lower().endswith(".svg"):
        try:
            import gi
            gi.require_version("Rsvg", "2.0")
            from gi.repository import Rsvg
            handle = Rsvg.Handle.new_from_file(path)
            dims = handle.get_dimensions()
            scale = min(1.0, max_size / max(dims.width, dims.height, 1))
            width = max(1, int(dims.width * scale))
            height = max(1, int(dims.height * scale))
            return handle.get_pixbuf().scale_simple(
                width, height, GdkPixbuf.InterpType.BILINEAR)
        except Exception:
            return None
    if full is None:
        return None
    width = full.get_width()
    height = full.get_height()
    scale = min(1.0, max_size / max(width, height, 1))
    if scale >= 1.0:
        return full
    return full.scale_simple(max(1, int(width * scale)),
                             max(1, int(height * scale)),
                             GdkPixbuf.InterpType.BILINEAR)


class MediaBox(Gtk.Box):
    """Picture with zoom buttons plus sound with play and stop."""

    def __init__(self, store, test_id, question, player):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.store = store
        self.player = player
        self.image_name = question.get("image", "")
        self.audio_name = question.get("audio", "")
        self.test_id = test_id
        self.size_index = 1
        self.image = None
        if self.image_name:
            alt = question.get("image_alt", "") or "Picture for question."
            self.image = Gtk.Image()
            try:
                self.image.get_accessible().set_name(alt)
            except Exception:
                pass
            self.image.set_tooltip_text(alt)
            self.add(self.image)
            self.add(Gtk.Label(label=alt, xalign=0))
            zoom = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            smaller = Gtk.Button(label="_Smaller picture")
            larger = Gtk.Button(label="_Larger picture")
            smaller.connect("clicked", self.on_zoom, -1)
            larger.connect("clicked", self.on_zoom, 1)
            zoom.pack_start(smaller, False, False, 0)
            zoom.pack_start(larger, False, False, 0)
            self.add(zoom)
            self.show_picture()
        if self.audio_name:
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            play = Gtk.Button(label="_Play sound")
            stop = Gtk.Button(label="_Stop sound")
            play.connect("clicked", self.on_play)
            stop.connect("clicked", self.on_stop)
            row.pack_start(play, False, False, 0)
            row.pack_start(stop, False, False, 0)
            self.status = Gtk.Label(label="")
            row.pack_start(self.status, False, False, 0)
            self.add(row)

    def show_picture(self):
        path = self.store.media_path(self.test_id, self.image_name)
        size = IMAGE_SIZES[self.size_index][1]
        pixbuf = load_picture(path, size) if path else None
        if pixbuf is None:
            self.image.clear()
            self.image.set_from_icon_name("image-missing",
                                          Gtk.IconSize.DIALOG)
        else:
            self.image.set_from_pixbuf(pixbuf)

    def on_zoom(self, _button, step):
        self.size_index = min(2, max(0, self.size_index + step))
        self.show_picture()

    def on_play(self, _button):
        from gi.repository import GLib
        path = self.store.media_path(self.test_id, self.audio_name)
        if not path:
            self.status.set_text("Sound file is missing.")
            return
        self.status.set_text("Playing.")

        def done(ok):
            self.status.set_text("" if ok else "Cannot play this sound.")
            return False

        try:
            self.player.play(path, lambda ok: GLib.idle_add(done, ok))
        except Exception:
            self.status.set_text("Cannot play this sound.")

    def on_stop(self, _button):
        self.player.stop()
        self.status.set_text("")
