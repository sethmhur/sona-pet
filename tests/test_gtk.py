"""Display tests for the GTK front end. Needs a display.

Run under the hidden Xvfb harness: python3 tests/run_gui_tests.py
Without a display each test skips itself.
"""

import os
import tempfile
import unittest

from sona_pet import gtk_env

GUI_OK = False
if os.environ.get("DISPLAY") and gtk_env.ensure():
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gtk, Gdk
    ok, _ = Gtk.init_check()
    GUI_OK = ok

if GUI_OK:
    from sona_pet import (gtk_app, gtk_audio, gtk_student, gtk_teacher,
                          gtk_widgets, models, samples, session, storage)


def pump():
    while Gtk.events_pending():
        Gtk.main_iteration()


def walk(widget):
    yield widget
    if hasattr(widget, "get_children"):
        for child in widget.get_children():
            yield from walk(child)
    if isinstance(widget, Gtk.Bin):
        inner = widget.get_child()
        if inner is not None:
            yield from walk(inner)


def find_label(root, text):
    for widget in walk(root):
        if isinstance(widget, Gtk.Label) and text in widget.get_text():
            return widget
    return None


def find_button(root, text):
    for widget in walk(root):
        if isinstance(widget, Gtk.Button) and text in widget.get_label():
            return widget
    return None


def capture(window, name):
    shot_dir = os.environ.get("SONA_PET_SHOT_DIR", "")
    if not shot_dir:
        return
    pump()
    gdk_window = window.get_window()
    width, height = window.get_size()
    pixbuf = Gdk.pixbuf_get_from_window(gdk_window, 0, 0, width, height)
    if pixbuf is not None:
        pixbuf.savev(os.path.join(shot_dir, name + ".png"), "png", [], [])


class GtkCase(unittest.TestCase):
    def setUp(self):
        if not GUI_OK:
            self.skipTest("no display")
        self.tmp = tempfile.TemporaryDirectory()
        self.app = gtk_app.App(os.path.join(self.tmp.name, "data"))
        self.app.build()
        pump()

    def tearDown(self):
        if GUI_OK:
            self.app.player.stop()
            self.app.window.destroy()
            pump()
            self.tmp.cleanup()

    def login(self, name="Zed"):
        self.app.store.add_student(name)
        self.app.student = name

    def test_home_lists_samples(self):
        self.login()
        self.app.show_home()
        pump()
        self.assertIsNotNone(find_label(self.app.window,
                                        "First Spelling Practice"))
        self.assertIsNotNone(find_label(self.app.window,
                                        "Listening: High or Low"))
        capture(self.app.window, "home")

    def test_home_lists_expose_names_to_screen_reader(self):
        self.login()
        test = self.app.store.get_test("sample-spelling")
        session.create(self.app.store, test, "Zed")
        self.app.show_home()
        pump()
        view = self.app.current_view
        self.assertIsInstance(view.test_list, Gtk.ListBox)
        self.assertTrue(view.test_list.get_accessible().get_name())
        starts = []
        for row in view.test_list.get_children():
            self.assertIsInstance(row, Gtk.ListBoxRow)
            self.assertTrue(row.get_accessible().get_name())
            start = find_button(row, "Start")
            self.assertIsNotNone(start)
            name = start.get_accessible().get_name()
            self.assertTrue(name and "Start" in name)
            starts.append(name)
        self.assertGreater(len(starts), 1)
        self.assertEqual(len(set(starts)), len(starts))
        self.assertIsNotNone(view.resume_list)
        self.assertIsInstance(view.resume_list, Gtk.ListBox)
        self.assertTrue(view.resume_list.get_accessible().get_name())
        rows = view.resume_list.get_children()
        self.assertTrue(rows)
        for row in rows:
            self.assertIsInstance(row, Gtk.ListBoxRow)

    def test_other_lists_expose_names_to_screen_reader(self):
        self.login()
        self.app.store.add_student("Amy")
        self.app.store.set_admin_password("teach")
        self.app.admin = True
        self.app.show_teacher()
        pump()
        view = self.app.current_view
        self.assertIsInstance(view.rows, Gtk.ListBox)
        self.assertTrue(view.rows.get_accessible().get_name())
        edits = []
        for row in view.rows.get_children():
            self.assertIsInstance(row, Gtk.ListBoxRow)
            self.assertTrue(row.get_accessible().get_name())
            edit = find_button(row, "Edit")
            self.assertIsNotNone(edit)
            edits.append(edit.get_accessible().get_name())
        self.assertGreater(len(edits), 1)
        self.assertEqual(len(set(edits)), len(edits))
        shapes = self.app.store.get_test("sample-shapes")
        self.app.show_test_editor(shapes)
        pump()
        view = self.app.current_view
        self.assertIsInstance(view.pool_box, Gtk.ListBox)
        self.assertTrue(view.pool_box.get_accessible().get_name())
        for row in view.pool_box.get_children():
            self.assertIsInstance(row, Gtk.ListBoxRow)
            self.assertTrue(row.get_accessible().get_name())
        self.app.show_users()
        pump()
        view = self.app.current_view
        self.assertIsInstance(view.rows, Gtk.ListBox)
        self.assertTrue(view.rows.get_accessible().get_name())
        deletes = []
        for row in view.rows.get_children():
            self.assertIsInstance(row, Gtk.ListBoxRow)
            delete = find_button(row, "Delete")
            self.assertIsNotNone(delete)
            deletes.append(delete.get_accessible().get_name())
        self.assertGreater(len(deletes), 1)
        self.assertEqual(len(set(deletes)), len(deletes))
        for name in ("Zed", "Amy"):
            sess = session.create(self.app.store, shapes, name)
            session.begin(self.app.store, sess)
            session.finish(self.app.store, sess, shapes)
        self.app.show_records()
        pump()
        view = self.app.current_view
        self.assertIsInstance(view.rows, Gtk.ListBox)
        self.assertTrue(view.rows.get_accessible().get_name())
        details = []
        for row in view.rows.get_children():
            self.assertIsInstance(row, Gtk.ListBoxRow)
            button = find_button(row, "Details")
            self.assertIsNotNone(button)
            details.append(button.get_accessible().get_name())
        self.assertGreater(len(details), 1)
        self.assertEqual(len(set(details)), len(details))
        sess = session.create(self.app.store, shapes, "Zed")
        session.begin(self.app.store, sess)
        self.app.show_review(sess)
        pump()
        view = self.app.current_view
        self.assertIsInstance(view.answer_list, Gtk.ListBox)
        self.assertTrue(view.answer_list.get_accessible().get_name())
        changes = []
        for row in view.answer_list.get_children():
            self.assertIsInstance(row, Gtk.ListBoxRow)
            change = find_button(row, "Change")
            self.assertIsNotNone(change)
            changes.append(change.get_accessible().get_name())
        self.assertGreater(len(changes), 1)
        self.assertEqual(len(set(changes)), len(changes))
        computer = self.app.store.get_test("sample-computer")
        sess = session.create(self.app.store, computer, "Zed")
        sess["order"] = [5]
        session.begin(self.app.store, sess)
        record = session.finish(self.app.store, sess, computer)
        self.app.show_report(record)
        pump()
        view = self.app.current_view
        self.assertIsInstance(view.result_list, Gtk.ListBox)
        self.assertTrue(view.result_list.get_accessible().get_name())
        for row in view.result_list.get_children():
            self.assertIsInstance(row, Gtk.ListBoxRow)
            self.assertTrue(row.get_accessible().get_name())
        right = find_button(view, "Right")
        self.assertIsNotNone(right)
        self.assertIn("Mark question", right.get_accessible().get_name())

    def test_answer_widgets_round_trip(self):
        choice = {"type": "choice_letter", "weight": 1,
                  "choices": ["Aye", "Bee"], "correct_index": 1}
        widget = gtk_widgets.AnswerWidget(choice, "Pick", None)
        self.assertIsNone(widget.get_answer())
        widget.radios[1].set_active(True)
        self.assertEqual(widget.get_answer(), 1)
        widget.destroy()
        boolean = {"type": "true_false", "correct_bool": False}
        widget = gtk_widgets.AnswerWidget(boolean, "Pick", None)
        self.assertIsNone(widget.get_answer())
        widget.radios[1].set_active(True)
        self.assertEqual(widget.get_answer(), "false")
        widget.destroy()
        widget = gtk_widgets.AnswerWidget(choice, "Pick", None)
        self.assertIsNone(widget.get_answer())
        widget.radios[0].clicked()
        self.assertEqual(widget.get_answer(), 0)
        widget.destroy()
        fill = {"type": "fill_blank"}
        widget = gtk_widgets.AnswerWidget(fill, "Type", None)
        widget.entry.set_text("sun")
        self.assertEqual(widget.get_answer(), "sun")
        widget.destroy()
        essay = {"type": "essay"}
        widget = gtk_widgets.AnswerWidget(essay, "Write", None)
        widget.textview.get_buffer().set_text("hello")
        self.assertEqual(widget.get_answer(), "hello")
        widget.destroy()
        match = {"type": "matching_number", "prompts": ["Cat", "Dog"],
                 "match_choices": ["Barks", "Meows"]}
        widget = gtk_widgets.AnswerWidget(match, "Match", None)
        self.assertIsNone(widget.get_answer())
        widget.combos[0].set_active_id("1")
        widget.combos[1].set_active_id("0")
        self.assertEqual(widget.get_answer(), {"0": 1, "1": 0})
        widget.destroy()

    def test_drill_flow_to_report(self):
        self.login()
        test = self.app.store.get_test("sample-spelling")
        sess = session.create(self.app.store, test, "Zed")
        session.begin(self.app.store, sess)
        self.app.show_take(sess)
        pump()
        capture(self.app.window, "take")
        for _ in range(8):
            view = self.app.current_view
            if isinstance(view, gtk_student.ReportView):
                break
            self.assertIsInstance(view, gtk_student.TakeView)
            pos = session.current_position(view.session)
            question = test["questions"][pos]
            view.answer_box.entry.set_text(question["accepted"][0])
            view.on_submit(None)
            pump()
        view = self.app.current_view
        self.assertIsInstance(view, gtk_student.ReportView)
        self.assertIsNotNone(find_label(view, "5 out of 5"))
        capture(self.app.window, "report")

    def test_review_and_essay_grading(self):
        self.login("Amy")
        test = self.app.store.get_test("sample-computer")
        self.app.store.save_test({
            "id": "", "title": "Flow", "description": "",
            "presentation": "test", "sequence": "normal",
            "pool_count": None, "time_limit": None, "tries": 3,
            "repeat_seconds": 40, "prompts": dict(models.DEFAULT_PROMPTS),
            "teacher_email": "", "password_hash": "",
            "questions": [dict(test["questions"][0]),
                          dict(test["questions"][5])]})
        flow = [t for t in self.app.store.list_tests()
                if t["title"] == "Flow"][0]
        sess = session.create(self.app.store, flow, "Amy")
        session.begin(self.app.store, sess)
        self.app.show_take(sess)
        pump()
        view = self.app.current_view
        view.answer_box.radios[0].set_active(True)
        view.on_save(None, True)
        pump()
        view = self.app.current_view
        view.answer_box.textview.get_buffer().set_text("my thoughts")
        view.on_save(None, True)
        pump()
        self.assertIsInstance(self.app.current_view,
                              gtk_student.ReviewView)
        capture(self.app.window, "review")
        self.app.current_view.on_grade(None)
        pump()
        view = self.app.current_view
        self.assertIsInstance(view, gtk_student.ReportView)
        self.assertIsNotNone(find_label(view, "Waits for grading"))
        self.app.admin = True
        self.app.show_report(view.record)
        pump()
        view = self.app.current_view
        right = find_button(view, "Right")
        self.assertIsNotNone(right)
        right.clicked()
        pump()
        self.assertIsNotNone(find_label(self.app.current_view,
                                        "2 out of 2"))

    def test_continuous_tick(self):
        self.login("Connie")
        test = self.app.store.get_test("sample-listening")
        sess = session.create(self.app.store, test, "Connie")
        sess["presentation"] = "continuous"
        sess["tries"] = 1
        session.begin(self.app.store, sess)
        self.app.show_take(sess)
        pump()
        view = self.app.current_view
        self.assertIn("Moving on", view.countdown.get_text())
        # The first two screens are information, so ticks move on.
        view.seconds_left = 1
        view.on_tick()
        pump()
        self.assertIn("Question 2", view.position.get_text())
        view.seconds_left = 1
        view.on_tick()
        pump()
        self.assertIn("Question 3", view.position.get_text())
        # A timeout on a real question with one try reveals it.
        view.seconds_left = 1
        view.on_tick()
        pump()
        self.assertIn("Time is up", view.notice.get_text())

    def test_teacher_editor_saves(self):
        import unittest.mock as mock
        self.app.store.set_admin_password("teach")
        self.app.admin = True
        self.app.show_teacher()
        pump()
        capture(self.app.window, "teacher")
        with mock.patch.object(gtk_widgets, "message") as noted:
            self.app.show_test_editor(None)
            pump()
            view = self.app.current_view
            view.title_entry.set_text("Gui Quiz")
            view.on_save(None)
            pump()
            self.assertTrue(noted.called)
        made = [t for t in self.app.store.list_tests()
                if t["title"] == "Gui Quiz"]
        self.assertEqual(len(made), 1)

    def test_question_dialog_builds(self):
        self.app.store.set_admin_password("teach")
        self.app.admin = True
        test = self.app.store.get_test("sample-spelling")
        fills = {
            "choice_letter": {"choices": "Red\nBlue", "correct_index": "2"},
            "true_false": {"correct_bool": False},
            "fill_blank": {"accepted": "yes\n Yeah "},
            "matching_number": {"prompts": "a\nb", "match_choices": "1\n2",
                                "correct_map": "2 1"},
            "essay": {},
            "information": {},
        }
        for qtype, values in fills.items():
            dialog = gtk_teacher.QuestionDialog(
                self.app.window, self.app.store, test, None, qtype)
            dialog.text_view.get_buffer().set_text("Built %s?" % qtype)
            for key, value in values.items():
                if key == "correct_bool":
                    continue
                widget = dialog.extra[key]
                if isinstance(widget, Gtk.TextView):
                    widget.get_buffer().set_text(value)
                elif isinstance(widget, Gtk.Entry):
                    widget.set_text(value)
            if qtype == "true_false":
                dialog.extra["bool_true"].set_active(values["correct_bool"])
            question = dialog.build()
            dialog.destroy()
            pump()
            self.assertEqual(models.validate_question(question, 1), [],
                             qtype)

    def test_print_exports_pdf(self):
        test = self.app.store.get_test("sample-shapes")
        out = os.path.join(self.tmp.name, "quiz.pdf")
        settings = Gtk.PrintSettings()
        settings.set(Gtk.PRINT_SETTINGS_OUTPUT_FILE_FORMAT, "pdf")
        settings.set(Gtk.PRINT_SETTINGS_OUTPUT_URI, "file://" + out)
        done = gtk_teacher.run_print(
            self.app.window, "test job",
            gtk_teacher.print_text_for_test(test), settings,
            Gtk.PrintOperationAction.EXPORT, export_path=out)
        pump()
        self.assertTrue(done)
        self.assertTrue(os.path.exists(out))
        self.assertGreater(os.path.getsize(out), 500)


if __name__ == "__main__":
    unittest.main()
