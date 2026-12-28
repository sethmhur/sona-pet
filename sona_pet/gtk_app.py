"""Main window for Sona Pet: navigation, options, help, startup."""

from . import gtk_env

gtk_env.ensure()

import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk  # noqa: E402

from . import (gtk_audio, gtk_student, gtk_teacher, gtk_widgets, samples,
               storage)  # noqa: E402

APP_NAME = "Sona Pet"
VERSION = "2.0.0"

THEMES = {
    "default": "",
    "dark": "* { background-color: #111111; color: #f0f0f0; }",
    "contrast": "* { background-color: #000000; color: #ffff00; }",
}
FONTS = {"normal": "Sans 10", "large": "Sans 14", "larger": "Sans 18"}


class App:
    def __init__(self, data_dir):
        self.store = storage.Store(data_dir)
        samples.ensure_samples(self.store)
        self.player = gtk_audio.Player()
        self.student = ""
        self.admin = False
        self.window = None
        self.stack = None
        self.current_view = None
        self.options = self.load_options()

    def load_options(self):
        import json
        import os
        path = os.path.join(self.store.folder, "options.json")
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            data = {}
        options = {"font": "normal", "theme": "default"}
        if data.get("font") in FONTS:
            options["font"] = data["font"]
        if data.get("theme") in THEMES:
            options["theme"] = data["theme"]
        return options

    def save_options(self):
        import json
        import os
        path = os.path.join(self.store.folder, "options.json")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(self.options, handle, indent=2)
        os.replace(tmp, path)

    def apply_options(self):
        settings = Gtk.Settings.get_default()
        if settings is not None:
            settings.set_property("gtk-font-name",
                                  FONTS[self.options["font"]])
        css = THEMES[self.options["theme"]]
        provider = Gtk.CssProvider()
        if css:
            provider.load_from_data(css.encode("utf-8"))
        screen = Gdk.Screen.get_default()
        if screen is not None:
            Gtk.StyleContext.add_provider_for_screen(
                screen, provider,
                Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def build(self):
        self.window = Gtk.Window(title=APP_NAME)
        self.window.set_default_size(760, 560)
        self.window.connect("destroy", self.on_destroy)
        self.stack = Gtk.Stack()
        self.stack.set_transition_type(
            Gtk.StackTransitionType.NONE)
        self.window.add(self.stack)
        self.apply_options()
        self.show_home()
        self.window.show_all()
        return self.window

    def on_destroy(self, _window):
        self.player.stop()
        Gtk.main_quit()

    def show(self, view, title):
        if self.current_view is not None:
            cleanup = getattr(self.current_view, "cleanup", None)
            if cleanup is not None:
                cleanup()
            self.stack.remove(self.current_view)
        self.current_view = view
        self.stack.add(view)
        self.stack.set_visible_child(view)
        self.window.set_title("%s - %s" % (title, APP_NAME))
        self.window.show_all()

    def show_home(self):
        self.show(gtk_student.HomeView(self), "Home")
        self.current_view.refresh()

    def show_intro(self, sess):
        self.show(gtk_student.IntroView(self, sess), "Introduction")

    def show_take(self, sess):
        self.show(gtk_student.TakeView(self, sess),
                  sess.get("test_title", "Take"))

    def show_review(self, sess):
        self.show(gtk_student.ReviewView(self, sess), "Review")

    def show_report(self, record, expired=False):
        self.show(gtk_student.ReportView(self, record, expired), "Report")

    def show_teacher(self):
        if not self.admin and not gtk_teacher.ensure_teacher(self):
            return
        self.show(gtk_teacher.TeacherView(self), "Teacher area")

    def show_test_editor(self, test):
        self.show(gtk_teacher.TestEditorView(self, test), "Edit test")

    def show_users(self):
        self.show(gtk_teacher.UsersView(self), "Students")

    def show_records(self):
        self.show(gtk_teacher.RecordsView(self), "Records")

    def show_import(self):
        self.show(gtk_teacher.ImportView(self), "Import")

    def show_options(self):
        self.show(OptionsView(self), "Display options")

    def show_help(self):
        self.show(HelpView(), "Help")


class OptionsView(Gtk.Box):
    def __init__(self, app):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.app = app
        self.set_border_width(12)
        self.font = Gtk.ComboBoxText()
        for value, label in (("normal", "Normal text"),
                             ("large", "Large text"),
                             ("larger", "Larger text")):
            self.font.append(value, label)
        self.font.set_active_id(app.options["font"])
        self.add(gtk_widgets.labeled_row("Text _size:", self.font))
        self.theme = Gtk.ComboBoxText()
        for value, label in (("default", "Default colors"),
                             ("dark", "Dark"),
                             ("contrast", "High contrast")):
            self.theme.append(value, label)
        self.theme.set_active_id(app.options["theme"])
        self.add(gtk_widgets.labeled_row("_Colors:", self.theme))
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        save = Gtk.Button(label="_Save display options")
        save.connect("clicked", self.on_save)
        back = Gtk.Button(label="_Back to home")
        back.connect("clicked", lambda _b: app.show_home())
        buttons.pack_start(save, False, False, 0)
        buttons.pack_start(back, False, False, 0)
        self.add(buttons)

    def on_save(self, _button):
        self.app.options["font"] = self.font.get_active_id()
        self.app.options["theme"] = self.theme.get_active_id()
        self.app.save_options()
        self.app.apply_options()
        gtk_widgets.message(self.app.window, "Display options saved.")
        self.app.show_home()


HELP_TEXT = """Sona Pet: accessible tests and drills.

For students:
- Pick a test on the home page and press Start.
- Read the introduction, then answer each question.
- Multiple choice: pick one answer with the arrow keys.
- True or false: pick True or False.
- Fill in the blank and essay: type in the box.
- Matching: pick a choice for every prompt.
- Back and Next move around. Answers save at each step.
- F2 or Repeat reads the question again. Play buttons play sounds.

Drills, tests, and continuous:
- Drill: you learn at once if you were right, and you may try again.
- Test: no feedback until you review and grade at the end.
- Continuous: questions move on by themselves after some seconds.

For teachers:
- Open the teacher area and set a teacher password first.
- New test: give a title, pick drill, test, or continuous, then add questions.
- Eight question types: information, essay, fill in the blank, matching by number or letter, choice by number or letter, and true or false.
- Information shows text, a picture, or a sound with no answer.
- Essays wait for you to grade them in the report.
- Fill in the blank accepts any answer you list. Big and small letters do not matter.
- Weight sets points and difficulty. Random order can take fewer questions than the pool. Weighted order gets harder after two right answers and easier after two wrong ones.
- Validate checks a test. Print prints it with answers. Export saves a file you can share or import.
- Records keep every session: score, time, and each answer.
"""


class HelpView(Gtk.Box):
    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.set_border_width(12)
        view = Gtk.TextView()
        view.set_wrap_mode(Gtk.WrapMode.WORD)
        view.set_editable(False)
        view.get_buffer().set_text(HELP_TEXT)
        self.add(gtk_widgets.scrolled(view, min_height=380))


def default_data_dir():
    import os
    override = os.environ.get("SONA_PET_DATA", "")
    if override:
        return override
    return os.path.join(os.path.expanduser("~"), ".local", "share",
                        "sona-pet")


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(
        description="Sona Pet: accessible tests and drills.")
    parser.add_argument("--data", default=None,
                        help="Data folder (default: ~/.local/share/sona-pet)")
    args = parser.parse_args(argv)
    app = App(args.data or default_data_dir())
    app.build()
    Gtk.main()


if __name__ == "__main__":
    main()
