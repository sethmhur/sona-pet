"""Teacher screens for Sona Pet: tests, students, records, print."""

from . import gtk_env

gtk_env.ensure()

import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Pango, PangoCairo  # noqa: E402

from . import gtk_widgets, models, session  # noqa: E402


def export_payload(store, test):
    """Build the shareable dict for a test, media included."""
    import base64
    import os
    media = {}
    folder = os.path.join(store.media_dir, test["id"])
    for question in test.get("questions", []):
        for key in ("image", "audio"):
            name = question.get(key, "")
            if name and name not in media:
                path = os.path.join(folder, name)
                if os.path.exists(path):
                    with open(path, "rb") as handle:
                        media[name] = base64.b64encode(
                            handle.read()).decode("ascii")
    return {"sona_pet": 1, "test": test, "media": media}


def import_payload(store, payload):
    """Store an imported test. Returns (test_id, error)."""
    import base64
    import json
    import os
    from . import storage
    if isinstance(payload, dict) and "test" in payload:
        test = payload["test"]
        media = payload.get("media", {})
    elif isinstance(payload, dict) and "questions" in payload:
        test = payload
        media = {}
    else:
        return None, "That file is not a test file."
    if not isinstance(test, dict):
        return None, "That file is not a test file."
    errors = models.validate_test(test)
    if errors:
        return None, "; ".join(errors)
    test = json.loads(json.dumps(test))
    test["id"] = ""
    test["password_hash"] = ""
    test_id = store.save_test(test)
    if isinstance(media, dict):
        folder = store.media_folder(test_id)
        for name, blob in media.items():
            cleaned = storage.safe_name(name)
            if not cleaned:
                continue
            try:
                raw = base64.b64decode(blob)
            except (ValueError, TypeError):
                continue
            if len(raw) > storage.MAX_UPLOAD_BYTES:
                continue
            with open(os.path.join(folder, cleaned), "wb") as handle:
                handle.write(raw)
    return test_id, ""


class SetupDialog(Gtk.Dialog):
    """First run teacher password."""

    def __init__(self, parent):
        super().__init__(title="Teacher setup", transient_for=parent,
                         modal=True)
        self.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                         Gtk.STOCK_OK, Gtk.ResponseType.OK)
        area = self.get_content_area()
        area.set_border_width(12)
        area.set_spacing(6)
        area.add(Gtk.Label(
            label="First, set a teacher password.", xalign=0))
        self.first = Gtk.Entry()
        self.first.set_visibility(False)
        self.second = Gtk.Entry()
        self.second.set_visibility(False)
        area.add(gtk_widgets.labeled_row("_New password:", self.first))
        area.add(gtk_widgets.labeled_row("Type it _again:", self.second))
        self.show_all()

    def run_and_get(self):
        answer = self.run()
        first = self.first.get_text()
        second = self.second.get_text()
        self.destroy()
        if answer != Gtk.ResponseType.OK:
            return None
        if len(first) < 4:
            return "short"
        if first != second:
            return "mismatch"
        return first


class TeacherLoginDialog(Gtk.Dialog):
    def __init__(self, parent):
        super().__init__(title="Teacher login", transient_for=parent,
                         modal=True)
        self.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                         Gtk.STOCK_OK, Gtk.ResponseType.OK)
        area = self.get_content_area()
        area.set_border_width(12)
        area.set_spacing(6)
        self.password = Gtk.Entry()
        self.password.set_visibility(False)
        area.add(gtk_widgets.labeled_row("_Teacher password:",
                                         self.password))
        self.show_all()

    def run_and_get(self):
        answer = self.run()
        password = self.password.get_text()
        self.destroy()
        if answer != Gtk.ResponseType.OK:
            return None
        return password


def ensure_teacher(app):
    """Log the teacher in. Returns True when the area may open."""
    store = app.store
    if not store.admin_has_password():
        result = SetupDialog(app.window).run_and_get()
        if result in (None, "short", "mismatch"):
            if result == "short":
                gtk_widgets.message(app.window, "Use at least 4 characters.",
                                     Gtk.MessageType.ERROR)
            elif result == "mismatch":
                gtk_widgets.message(app.window, "The two passwords differ.",
                                     Gtk.MessageType.ERROR)
            return False
        store.set_admin_password(result)
        app.admin = True
        return True
    password = TeacherLoginDialog(app.window).run_and_get()
    if password is None:
        return False
    if not store.check_admin(password):
        gtk_widgets.message(app.window, "Wrong password.",
                             Gtk.MessageType.ERROR)
        return False
    app.admin = True
    return True


class TeacherView(Gtk.Box):
    def __init__(self, app):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.app = app
        self.set_border_width(12)
        self.add(Gtk.Label(label="Teacher area", xalign=0))
        self.rows = Gtk.ListBox()
        gtk_widgets.set_accessible_name(self.rows, "Tests")
        self.add(gtk_widgets.scrolled(self.rows, min_height=220))
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        new = Gtk.Button(label="_New test")
        new.connect("clicked", lambda _b: app.show_test_editor(None))
        imp = Gtk.Button(label="_Import a test")
        imp.connect("clicked", lambda _b: app.show_import())
        users = Gtk.Button(label="_Students")
        users.connect("clicked", lambda _b: app.show_users())
        records = Gtk.Button(label="_Records")
        records.connect("clicked", lambda _b: app.show_records())
        back = Gtk.Button(label="_Back to home")
        back.connect("clicked", lambda _b: app.show_home())
        for widget in (new, imp, users, records, back):
            buttons.pack_start(widget, False, False, 0)
        self.add(buttons)
        self.refresh()

    def refresh(self):
        for child in list(self.rows.get_children()):
            self.rows.remove(child)
        tests = self.app.store.list_tests()
        if not tests:
            self.rows.add(Gtk.Label(label="No tests yet.", xalign=0))
        for test in tests:
            title = test.get("title", "")
            frame = Gtk.Frame(label="%s (%s, %s order, %d questions)" % (
                title, test.get("presentation", ""),
                test.get("sequence", ""),
                len(test.get("questions", []))))
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            inner.set_border_width(6)
            edit = Gtk.Button(label="_Edit")
            edit.connect("clicked", self.on_edit, test["id"])
            gtk_widgets.set_accessible_name(edit, "Edit %s" % title)
            validate = Gtk.Button(label="_Validate")
            validate.connect("clicked", self.on_validate, test["id"])
            gtk_widgets.set_accessible_name(validate, "Validate %s" % title)
            printer = Gtk.Button(label="_Print")
            printer.connect("clicked", self.on_print, test["id"])
            gtk_widgets.set_accessible_name(printer, "Print %s" % title)
            export = Gtk.Button(label="E_xport")
            export.connect("clicked", self.on_export, test["id"])
            gtk_widgets.set_accessible_name(export, "Export %s" % title)
            delete = Gtk.Button(label="_Delete")
            delete.connect("clicked", self.on_delete, test["id"])
            gtk_widgets.set_accessible_name(delete, "Delete %s" % title)
            for widget in (edit, validate, printer, export, delete):
                inner.pack_start(widget, False, False, 0)
            frame.add(inner)
            row = Gtk.ListBoxRow()
            row.add(frame)
            gtk_widgets.set_accessible_name(
                row, "%s, %s, %s order, %d questions" % (
                    title, test.get("presentation", ""),
                    test.get("sequence", ""),
                    len(test.get("questions", []))))
            self.rows.add(row)
        self.show_all()

    def on_edit(self, _button, test_id):
        test = self.app.store.get_test(test_id)
        if test is not None:
            self.app.show_test_editor(test)

    def on_validate(self, _button, test_id):
        test = self.app.store.get_test(test_id)
        if test is None:
            return
        errors = list(models.validate_test(test))
        errors.extend(self.app.store.missing_media(test))
        if not errors:
            gtk_widgets.message(self.app.window,
                                 "This test is valid. All pictures and "
                                 "sounds are present.")
        else:
            gtk_widgets.message(self.app.window,
                                 "Problems found:\n" + "\n".join(errors),
                                 Gtk.MessageType.ERROR)

    def on_print(self, _button, test_id):
        test = self.app.store.get_test(test_id)
        if test is not None:
            run_print(self.app.window, "Test: " + test.get("title", ""),
                      print_text_for_test(test))

    def on_export(self, _button, test_id):
        test = self.app.store.get_test(test_id)
        if test is None:
            return
        dialog = Gtk.FileChooserDialog(
            title="Export test", transient_for=self.app.window,
            action=Gtk.FileChooserAction.SAVE)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                           Gtk.STOCK_SAVE, Gtk.ResponseType.OK)
        dialog.set_do_overwrite_confirmation(True)
        dialog.set_current_name("".join(
            c if c.isalnum() else "_" for c in test.get(
                "title", "test"))[:40] + ".json")
        answer = dialog.run()
        path = dialog.get_filename()
        dialog.destroy()
        if answer != Gtk.ResponseType.OK or not path:
            return
        import json
        try:
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(export_payload(self.app.store, test), handle,
                          indent=2)
        except OSError:
            gtk_widgets.message(self.app.window, "Could not write %s."
                                 % path, Gtk.MessageType.ERROR)

    def on_delete(self, _button, test_id):
        test = self.app.store.get_test(test_id)
        if test is None:
            return
        if gtk_widgets.ask_yes_no(
                self.app.window, "Delete %r with its %d questions? "
                "This cannot be undone." % (
                    test.get("title", ""),
                    len(test.get("questions", [])))):
            self.app.store.delete_test(test_id)
            self.refresh()


def blank_test():
    return {
        "id": "", "title": "", "description": "",
        "presentation": "drill", "sequence": "normal",
        "pool_count": None, "time_limit": None, "tries": 3,
        "repeat_seconds": 40, "prompts": dict(models.DEFAULT_PROMPTS),
        "teacher_email": "", "password_hash": "", "questions": [],
    }


class TestEditorView(Gtk.Box):
    def __init__(self, app, test):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.app = app
        self.test = test or blank_test()
        self.set_border_width(12)
        form = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.title_entry = Gtk.Entry()
        self.title_entry.set_text(self.test.get("title", ""))
        form.add(gtk_widgets.labeled_row("_Title:", self.title_entry))
        desc_label = Gtk.Label(label="Introduction for the student:",
                               use_underline=True, xalign=0)
        self.desc_view = Gtk.TextView()
        self.desc_view.set_wrap_mode(Gtk.WrapMode.WORD)
        self.desc_view.get_buffer().set_text(
            self.test.get("description", ""))
        desc_label.set_mnemonic_widget(self.desc_view)
        form.add(desc_label)
        form.add(gtk_widgets.scrolled(self.desc_view, min_height=70))
        self.presentation = Gtk.ComboBoxText()
        for value, label in (("drill", "Drill (feedback at once)"),
                             ("test", "Test (grade at the end)"),
                             ("continuous",
                              "Continuous (moves on by itself)")):
            self.presentation.append(value, label)
        self.presentation.set_active_id(self.test.get("presentation",
                                                      "drill"))
        form.add(gtk_widgets.labeled_row("_Presentation:",
                                         self.presentation))
        self.sequence = Gtk.ComboBoxText()
        for value, label in (("normal", "Normal (in order)"),
                             ("random", "Random"),
                             ("weighted", "Weighted (adapts)")):
            self.sequence.append(value, label)
        self.sequence.set_active_id(self.test.get("sequence", "normal"))
        form.add(gtk_widgets.labeled_row("_Order:", self.sequence))
        self.pool = Gtk.Entry()
        if self.test.get("pool_count"):
            self.pool.set_text(str(self.test["pool_count"]))
        form.add(gtk_widgets.labeled_row(
            "Questions from _pool (blank means all):", self.pool))
        self.limit = Gtk.Entry()
        if self.test.get("time_limit"):
            self.limit.set_text(str(self.test["time_limit"]))
        form.add(gtk_widgets.labeled_row(
            "Time _limit in minutes (blank means none):", self.limit))
        self.tries = Gtk.Entry()
        self.tries.set_text(str(self.test.get("tries", 3)))
        form.add(gtk_widgets.labeled_row("T_ries per question:",
                                         self.tries))
        self.repeat = Gtk.Entry()
        self.repeat.set_text(str(self.test.get("repeat_seconds", 40)))
        form.add(gtk_widgets.labeled_row("_Seconds until repeat:",
                                         self.repeat))
        self.email = Gtk.Entry()
        self.email.set_text(self.test.get("teacher_email", ""))
        form.add(gtk_widgets.labeled_row("Teacher _email for results:",
                                         self.email))
        form.add(Gtk.Label(label="Answer prompts:", xalign=0))
        self.prompt_entries = {}
        prompts = self.test.get("prompts", {})
        for qtype in models.QUESTION_TYPES:
            entry = Gtk.Entry()
            entry.set_text(prompts.get(qtype,
                                       models.DEFAULT_PROMPTS[qtype]))
            self.prompt_entries[qtype] = entry
            form.add(gtk_widgets.labeled_row(
                "%s:" % models.TYPE_NAMES[qtype], entry))
        save = Gtk.Button(label="_Save test settings")
        save.connect("clicked", self.on_save)
        form.add(save)
        self.add(gtk_widgets.scrolled(form, min_height=220))
        self.pool_box = Gtk.ListBox()
        gtk_widgets.set_accessible_name(self.pool_box, "Question pool")
        self.add(Gtk.Label(label="Question pool:", xalign=0))
        self.add(gtk_widgets.scrolled(self.pool_box, min_height=140))
        add_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.add_type = Gtk.ComboBoxText()
        for qtype in models.QUESTION_TYPES:
            self.add_type.append(qtype, models.TYPE_NAMES[qtype])
        self.add_type.set_active(0)
        add = Gtk.Button(label="_Add question")
        add.connect("clicked", self.on_add)
        back = Gtk.Button(label="_Back to teacher area")
        back.connect("clicked", lambda _b: app.show_teacher())
        add_row.pack_start(self.add_type, False, False, 0)
        add_row.pack_start(add, False, False, 0)
        add_row.pack_start(back, False, False, 0)
        self.add(add_row)
        self.refresh_pool()

    def refresh_pool(self):
        for child in list(self.pool_box.get_children()):
            self.pool_box.remove(child)
        questions = self.test.get("questions", [])
        if not questions:
            self.pool_box.add(Gtk.Label(label="No questions yet.",
                                        xalign=0))
        for pos, question in enumerate(questions):
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            info = "Q%d: %s (%s, weight %s)" % (
                pos + 1, question.get("text", "")[:60],
                models.TYPE_NAMES.get(question.get("type"), ""),
                question.get("weight", 1))
            inner.pack_start(Gtk.Label(label=info, xalign=0), True, True, 0)
            edit = Gtk.Button(label="Edit")
            edit.connect("clicked", self.on_edit_question, pos)
            gtk_widgets.set_accessible_name(
                edit, "Edit question %d" % (pos + 1))
            up = Gtk.Button(label="Up")
            up.connect("clicked", self.on_move, pos, -1)
            gtk_widgets.set_accessible_name(
                up, "Move question %d up" % (pos + 1))
            down = Gtk.Button(label="Down")
            down.connect("clicked", self.on_move, pos, 1)
            gtk_widgets.set_accessible_name(
                down, "Move question %d down" % (pos + 1))
            delete = Gtk.Button(label="Delete")
            delete.connect("clicked", self.on_delete_question, pos)
            gtk_widgets.set_accessible_name(
                delete, "Delete question %d" % (pos + 1))
            for widget in (edit, up, down, delete):
                inner.pack_start(widget, False, False, 0)
            row = Gtk.ListBoxRow()
            row.add(inner)
            gtk_widgets.set_accessible_name(row, info)
            self.pool_box.add(row)
        self.show_all()

    @staticmethod
    def opt_int(text):
        text = str(text or "").strip()
        if not text:
            return None
        try:
            return int(text)
        except ValueError:
            return text

    @staticmethod
    def req_int(text, default):
        try:
            return int(str(text or "").strip())
        except ValueError:
            return default

    def on_save(self, _button):
        test = self.test
        test["title"] = self.title_entry.get_text().strip()
        buffer = self.desc_view.get_buffer()
        test["description"] = buffer.get_text(buffer.get_start_iter(),
                                              buffer.get_end_iter(), False)
        test["presentation"] = self.presentation.get_active_id()
        test["sequence"] = self.sequence.get_active_id()
        test["pool_count"] = self.opt_int(self.pool.get_text())
        test["time_limit"] = self.opt_int(self.limit.get_text())
        test["tries"] = self.req_int(self.tries.get_text(), 3)
        test["repeat_seconds"] = self.req_int(self.repeat.get_text(), 40)
        test["teacher_email"] = self.email.get_text().strip()
        prompts = {}
        for qtype, entry in self.prompt_entries.items():
            given = entry.get_text().strip()
            prompts[qtype] = given or models.DEFAULT_PROMPTS[qtype]
        test["prompts"] = prompts
        errors = [e for e in models.validate_test(test)
                  if e != "The test needs at least one question."]
        if errors:
            gtk_widgets.message(self.app.window, "\n".join(errors),
                                 Gtk.MessageType.ERROR)
            return
        self.app.store.save_test(test)
        gtk_widgets.message(self.app.window, "Test settings saved.")
        self.app.show_test_editor(test)

    def on_add(self, _button):
        if not self.test.get("id"):
            gtk_widgets.message(self.app.window,
                                 "Save the settings first, then add "
                                 "questions.")
            return
        dialog = QuestionDialog(self.app.window, self.app.store,
                                self.test, None,
                                self.add_type.get_active_id())
        if dialog.run_and_save():
            self.test = self.app.store.get_test(self.test["id"])
            self.refresh_pool()

    def on_edit_question(self, _button, pos):
        dialog = QuestionDialog(self.app.window, self.app.store,
                                self.test, pos,
                                self.test["questions"][pos]["type"])
        if dialog.run_and_save():
            self.test = self.app.store.get_test(self.test["id"])
            self.refresh_pool()

    def on_move(self, _button, pos, step):
        questions = self.test.get("questions", [])
        other = pos + step
        if 0 <= other < len(questions):
            questions[pos], questions[other] = (questions[other],
                                                questions[pos])
            self.app.store.save_test(self.test)
            self.refresh_pool()

    def on_delete_question(self, _button, pos):
        if gtk_widgets.ask_yes_no(self.app.window,
                                   "Delete question %d?" % (pos + 1)):
            del self.test.get("questions", [])[pos]
            self.app.store.save_test(self.test)
            self.refresh_pool()


def blank_question(qtype):
    return {
        "text": "", "type": qtype, "weight": 1,
        "choices": ["", ""], "correct_index": 0,
        "correct_bool": True, "accepted": [""],
        "prompts": [""], "match_choices": [""],
        "correct_map": [0], "explanation": "",
        "image": "", "image_alt": "", "audio": "",
    }


def split_lines(text):
    return [line.strip() for line in str(text).replace("\r", "").split("\n")
            if line.strip()]


def parse_map(raw, count):
    result = []
    for token in str(raw).split():
        token = token.strip().upper()
        if token.isdigit():
            result.append(int(token) - 1)
        elif len(token) == 1 and "A" <= token <= "Z":
            result.append(ord(token) - ord("A"))
        else:
            return None
    if len(result) != count:
        return None
    return result


class QuestionDialog(Gtk.Dialog):
    def __init__(self, parent, store, test, pos, qtype):
        title = "Edit question" if pos is not None else "Add question"
        super().__init__(title=title, transient_for=parent, modal=True)
        self.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                         Gtk.STOCK_SAVE, Gtk.ResponseType.OK)
        self.store = store
        self.test = test
        self.pos = pos
        self.qtype = qtype
        questions = test.get("questions", [])
        old = questions[pos] if pos is not None else blank_question(qtype)
        self.old_media = {"image": old.get("image", ""),
                          "audio": old.get("audio", "")}
        area = self.get_content_area()
        area.set_border_width(12)
        area.set_spacing(4)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        area.add(gtk_widgets.scrolled(box, min_height=420))
        box.add(Gtk.Label(
            label="Type: %s." % models.TYPE_NAMES.get(qtype, qtype),
            xalign=0))
        text_label = Gtk.Label(label="Question _text:", use_underline=True,
                               xalign=0)
        self.text_view = Gtk.TextView()
        self.text_view.set_wrap_mode(Gtk.WrapMode.WORD)
        self.text_view.get_buffer().set_text(old.get("text", ""))
        text_label.set_mnemonic_widget(self.text_view)
        box.add(text_label)
        box.add(gtk_widgets.scrolled(self.text_view, min_height=70))
        self.weight = Gtk.Entry()
        self.weight.set_text(str(old.get("weight", 1)))
        box.add(gtk_widgets.labeled_row(
            "_Weight (points and difficulty):", self.weight))
        self.extra = {}
        if qtype in ("choice_number", "choice_letter"):
            self.extra["choices"] = Gtk.TextView()
            self.extra["choices"].get_buffer().set_text(
                "\n".join(old.get("choices", [])))
            box.add(Gtk.Label(label="Choices, one per line:", xalign=0))
            box.add(gtk_widgets.scrolled(self.extra["choices"],
                                         min_height=80))
            self.extra["correct_index"] = Gtk.Entry()
            self.extra["correct_index"].set_text(
                str(int(old.get("correct_index", 0)) + 1))
            box.add(gtk_widgets.labeled_row(
                "Correct choice _number (1 for the first):",
                self.extra["correct_index"]))
        elif qtype == "true_false":
            picked = bool(old.get("correct_bool", True))
            first = Gtk.RadioButton.new_with_mnemonic(None, "_True")
            second = Gtk.RadioButton.new_with_mnemonic_from_widget(
                first, "_False")
            if picked:
                first.set_active(True)
            else:
                second.set_active(True)
            self.extra["bool_true"] = first
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            row.add(Gtk.Label(label="Right answer:"))
            row.pack_start(first, False, False, 0)
            row.pack_start(second, False, False, 0)
            box.add(row)
        elif qtype == "fill_blank":
            self.extra["accepted"] = Gtk.TextView()
            self.extra["accepted"].get_buffer().set_text(
                "\n".join(old.get("accepted", [])))
            box.add(Gtk.Label(label="Accepted answers, one per line:",
                              xalign=0))
            box.add(gtk_widgets.scrolled(self.extra["accepted"],
                                         min_height=70))
        elif qtype in ("matching_number", "matching_letter"):
            self.extra["prompts"] = Gtk.TextView()
            self.extra["prompts"].get_buffer().set_text(
                "\n".join(old.get("prompts", [])))
            box.add(Gtk.Label(label="Prompts, one per line:", xalign=0))
            box.add(gtk_widgets.scrolled(self.extra["prompts"],
                                         min_height=70))
            self.extra["match_choices"] = Gtk.TextView()
            self.extra["match_choices"].get_buffer().set_text(
                "\n".join(old.get("match_choices", [])))
            box.add(Gtk.Label(label="Choices, one per line:", xalign=0))
            box.add(gtk_widgets.scrolled(self.extra["match_choices"],
                                         min_height=70))
            style = models.question_style(old)
            tokens = [models.label_for(i, style)
                      for i in old.get("correct_map", [])]
            self.extra["correct_map"] = Gtk.Entry()
            self.extra["correct_map"].set_text(" ".join(tokens))
            box.add(gtk_widgets.labeled_row(
                "Right _match per prompt (for example 2 1 3):",
                self.extra["correct_map"]))
        explain_label = Gtk.Label(label="E_xplanation (optional):",
                                  use_underline=True, xalign=0)
        self.explain_view = Gtk.TextView()
        self.explain_view.set_wrap_mode(Gtk.WrapMode.WORD)
        self.explain_view.get_buffer().set_text(old.get("explanation", ""))
        explain_label.set_mnemonic_widget(self.explain_view)
        box.add(explain_label)
        box.add(gtk_widgets.scrolled(self.explain_view, min_height=60))
        self.alt = Gtk.Entry()
        self.alt.set_text(old.get("image_alt", ""))
        box.add(gtk_widgets.labeled_row(
            "Picture _description for the screen reader:", self.alt))
        self.image_path = None
        self.audio_path = None
        self.image_label = Gtk.Label(
            label="Picture now: %s" % (self.old_media["image"]
                                       or "none"), xalign=0)
        image_pick = Gtk.Button(label="Choose _picture")
        image_pick.connect("clicked", self.on_pick, "image")
        self.image_remove = Gtk.CheckButton(label="Remove picture")
        box.add(self.image_label)
        box.add(image_pick)
        box.add(self.image_remove)
        self.audio_label = Gtk.Label(
            label="Sound now: %s" % (self.old_media["audio"] or "none"),
            xalign=0)
        audio_pick = Gtk.Button(label="Choose _sound")
        audio_pick.connect("clicked", self.on_pick, "audio")
        self.audio_remove = Gtk.CheckButton(label="Remove sound")
        box.add(self.audio_label)
        box.add(audio_pick)
        box.add(self.audio_remove)
        self.show_all()

    def on_pick(self, _button, kind):
        dialog = Gtk.FileChooserDialog(
            title="Choose " + kind, transient_for=self,
            action=Gtk.FileChooserAction.OPEN)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                           Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        answer = dialog.run()
        path = dialog.get_filename()
        dialog.destroy()
        if answer != Gtk.ResponseType.OK or not path:
            return
        if kind == "image":
            self.image_path = path
            self.image_label.set_text("Picture now: %s (new file)" % path)
        else:
            self.audio_path = path
            self.audio_label.set_text("Sound now: %s (new file)" % path)

    def view_text(self, view):
        buffer = view.get_buffer()
        return buffer.get_text(buffer.get_start_iter(),
                               buffer.get_end_iter(), False)

    def build(self):
        import os
        try:
            weight = int(self.weight.get_text().strip())
        except ValueError:
            weight = 0
        question = {
            "text": self.view_text(self.text_view),
            "type": self.qtype, "weight": weight,
            "explanation": self.view_text(self.explain_view),
            "image": self.old_media["image"],
            "audio": self.old_media["audio"],
            "image_alt": self.alt.get_text(),
        }
        if self.qtype in ("choice_number", "choice_letter"):
            question["choices"] = split_lines(
                self.view_text(self.extra["choices"]))
            try:
                question["correct_index"] = int(
                    self.extra["correct_index"].get_text().strip()) - 1
            except ValueError:
                question["correct_index"] = -1
        elif self.qtype == "true_false":
            question["correct_bool"] = self.extra[
                "bool_true"].get_active()
        elif self.qtype == "fill_blank":
            question["accepted"] = split_lines(
                self.view_text(self.extra["accepted"]))
        elif self.qtype in ("matching_number", "matching_letter"):
            prompts = split_lines(self.view_text(self.extra["prompts"]))
            choices = split_lines(
                self.view_text(self.extra["match_choices"]))
            question["prompts"] = prompts
            question["match_choices"] = choices
            parsed = parse_map(self.extra["correct_map"].get_text(),
                               len(prompts))
            question["correct_map"] = parsed if parsed is not None else []
        picks = (("image", self.image_path, self.image_remove),
                 ("audio", self.audio_path, self.audio_remove))
        for kind, path, remove in picks:
            if remove.get_active():
                question[kind] = ""
            if path:
                try:
                    with open(path, "rb") as handle:
                        data = handle.read()
                except OSError:
                    continue
                saved = self.store.save_upload(
                    self.test["id"], os.path.basename(path), data, kind)
                if saved:
                    question[kind] = saved
        return question

    def run_and_save(self):
        while True:
            answer = self.run()
            if answer != Gtk.ResponseType.OK:
                self.destroy()
                return False
            question = self.build()
            questions = self.test.get("questions", [])
            number = (self.pos + 1 if self.pos is not None
                      else len(questions) + 1)
            errors = models.validate_question(question, number)
            if errors:
                gtk_widgets.message(self, "\n".join(errors),
                                     Gtk.MessageType.ERROR)
                continue
            if self.pos is None:
                questions.append(question)
            else:
                questions[self.pos] = question
            self.test["questions"] = questions
            self.store.save_test(self.test)
            self.destroy()
            return True


class UsersView(Gtk.Box):
    def __init__(self, app):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.app = app
        self.set_border_width(12)
        self.add(Gtk.Label(label="Students", xalign=0))
        self.rows = Gtk.ListBox()
        gtk_widgets.set_accessible_name(self.rows, "Students")
        self.add(gtk_widgets.scrolled(self.rows, min_height=180))
        add_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.name = Gtk.Entry()
        add_row.add(gtk_widgets.labeled_row("_Name:", self.name))
        add = Gtk.Button(label="_Add student")
        add.connect("clicked", self.on_add)
        add_row.pack_start(add, False, False, 0)
        self.add(add_row)
        tools = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        clear = Gtk.Button(label="_Remove all students")
        clear.connect("clicked", self.on_clear)
        admin_label = Gtk.Label(label="New _teacher password:",
                                use_underline=True)
        self.admin_pw = Gtk.Entry()
        self.admin_pw.set_visibility(False)
        admin_label.set_mnemonic_widget(self.admin_pw)
        change = Gtk.Button(label="_Change teacher password")
        change.connect("clicked", self.on_admin_pw)
        back = Gtk.Button(label="_Back to teacher area")
        back.connect("clicked", lambda _b: app.show_teacher())
        tools.pack_start(clear, False, False, 0)
        tools.pack_start(admin_label, False, False, 0)
        tools.pack_start(self.admin_pw, False, False, 0)
        tools.pack_start(change, False, False, 0)
        tools.pack_start(back, False, False, 0)
        self.add(tools)
        self.refresh()

    def refresh(self):
        for child in list(self.rows.get_children()):
            self.rows.remove(child)
        students = self.app.store.list_students()
        if not students:
            self.rows.add(Gtk.Label(label="No students yet.", xalign=0))
        for name in students:
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            inner.pack_start(Gtk.Label(label=name, xalign=0), True, True, 0)
            password = Gtk.Entry()
            password.set_visibility(False)
            password.set_placeholder_text("New password")
            gtk_widgets.set_accessible_name(
                password, "New password for %s" % name)
            set_pw = Gtk.Button(label="Set password")
            set_pw.connect("clicked", self.on_password, name, password)
            gtk_widgets.set_accessible_name(
                set_pw, "Set password for %s" % name)
            delete = Gtk.Button(label="Delete")
            delete.connect("clicked", self.on_delete, name)
            gtk_widgets.set_accessible_name(
                delete, "Delete student %s" % name)
            inner.pack_start(password, False, False, 0)
            inner.pack_start(set_pw, False, False, 0)
            inner.pack_start(delete, False, False, 0)
            row = Gtk.ListBoxRow()
            row.add(inner)
            gtk_widgets.set_accessible_name(row, "Student %s" % name)
            self.rows.add(row)
        self.show_all()

    def on_add(self, _button):
        name = self.name.get_text().strip()
        if self.app.store.add_student(name):
            gtk_widgets.message(self.app.window, "Added %s." % name)
        else:
            gtk_widgets.message(self.app.window, "Could not add that name.",
                                 Gtk.MessageType.ERROR)
        self.name.set_text("")
        self.refresh()

    def on_password(self, _button, name, entry):
        password = entry.get_text()
        if not password:
            gtk_widgets.message(self.app.window, "Type a password first.",
                                 Gtk.MessageType.ERROR)
            return
        self.app.store.set_student_password(name, password)
        gtk_widgets.message(self.app.window,
                             "Set a password for %s." % name)
        self.refresh()

    def on_delete(self, _button, name):
        if gtk_widgets.ask_yes_no(self.app.window,
                                   "Delete student %s?" % name):
            self.app.store.delete_student(name)
            self.refresh()

    def on_clear(self, _button):
        if gtk_widgets.ask_yes_no(
                self.app.window, "Remove every student to start fresh?"):
            self.app.store.clear_students()
            self.refresh()

    def on_admin_pw(self, _button):
        password = self.admin_pw.get_text()
        if len(password) < 4:
            gtk_widgets.message(self.app.window, "Use at least 4 characters.",
                                 Gtk.MessageType.ERROR)
            return
        self.app.store.set_admin_password(password)
        gtk_widgets.message(self.app.window, "Changed teacher password.")
        self.admin_pw.set_text("")


class RecordsView(Gtk.Box):
    def __init__(self, app):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.app = app
        self.set_border_width(12)
        self.add(Gtk.Label(label="Records", xalign=0))
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.who = Gtk.ComboBoxText()
        self.who.connect("changed", self.on_filter)
        top.add(gtk_widgets.labeled_row("Show records _for:", self.who))
        back = Gtk.Button(label="_Back to teacher area")
        back.connect("clicked", lambda _b: app.show_teacher())
        top.pack_start(back, False, False, 0)
        self.add(top)
        self.rows = Gtk.ListBox()
        gtk_widgets.set_accessible_name(self.rows, "Records")
        self.add(gtk_widgets.scrolled(self.rows, min_height=220))
        tools = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.student = Gtk.Entry()
        tools.add(gtk_widgets.labeled_row("_Student name:", self.student))
        delete_one = Gtk.Button(label="Delete one student's records")
        delete_one.connect("clicked", self.on_delete_student)
        delete_all = Gtk.Button(label="Delete all records")
        delete_all.connect("clicked", self.on_delete_all)
        tools.pack_start(delete_one, False, False, 0)
        tools.pack_start(delete_all, False, False, 0)
        self.add(tools)
        self.refresh_names()
        self.refresh()

    def refresh_names(self):
        store = self.app.store
        names = sorted({r.get("student", "")
                        for r in store.list_records()} | set(
                            store.list_students()))
        self.who.remove_all()
        self.who.append("All", "All")
        for name in names:
            if name:
                self.who.append(name, name)
        self.who.set_active_id("All")

    def current_filter(self):
        return self.who.get_active_id() or "All"

    def on_filter(self, _combo):
        self.refresh()

    def refresh(self):
        for child in list(self.rows.get_children()):
            self.rows.remove(child)
        who = self.current_filter()
        records = self.app.store.list_records(
            None if who == "All" else who)
        if not records:
            self.rows.add(Gtk.Label(label="No records yet.", xalign=0))
        for record in records:
            earned, possible, _, _ = session.report_data(record)
            who = "%s, %s" % (record.get("student", ""),
                              record.get("test_title", ""))
            info = "%s: %d of %d points, %s" % (
                who, earned, possible, record.get("finished", ""))
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            inner.pack_start(Gtk.Label(label=info, xalign=0), True, True, 0)
            details = Gtk.Button(label="Details")
            details.connect("clicked", self.on_details, record["id"])
            gtk_widgets.set_accessible_name(
                details, "Details for %s" % who)
            delete = Gtk.Button(label="Delete")
            delete.connect("clicked", self.on_delete, record["id"])
            gtk_widgets.set_accessible_name(
                delete, "Delete record for %s" % who)
            inner.pack_start(details, False, False, 0)
            inner.pack_start(delete, False, False, 0)
            row = Gtk.ListBoxRow()
            row.add(inner)
            gtk_widgets.set_accessible_name(row, info)
            self.rows.add(row)
        self.show_all()

    def on_details(self, _button, record_id):
        record = self.app.store.get_record(record_id)
        if record is not None:
            self.app.show_report(record)

    def on_delete(self, _button, record_id):
        if gtk_widgets.ask_yes_no(self.app.window, "Delete this record?"):
            self.app.store.delete_record(record_id)
            self.refresh_names()
            self.refresh()

    def on_delete_student(self, _button):
        name = self.student.get_text().strip()
        if name and gtk_widgets.ask_yes_no(
                self.app.window, "Delete every record for %s?" % name):
            self.app.store.delete_student_records(name)
            self.refresh_names()
            self.refresh()

    def on_delete_all(self, _button):
        if gtk_widgets.ask_yes_no(self.app.window,
                                   "Delete every record for everyone?"):
            self.app.store.delete_all_records()
            self.refresh_names()
            self.refresh()


class ImportView(Gtk.Box):
    def __init__(self, app):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.app = app
        self.set_border_width(12)
        self.add(Gtk.Label(label="Import a test JSON file made by Export. "
                                 "Pictures and sounds come along.", xalign=0))
        self.path_label = Gtk.Label(label="No file chosen.", xalign=0)
        self.add(self.path_label)
        self.path = ""
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        choose = Gtk.Button(label="_Choose file")
        choose.connect("clicked", self.on_choose)
        go = Gtk.Button(label="_Import")
        go.connect("clicked", self.on_import)
        back = Gtk.Button(label="_Back to teacher area")
        back.connect("clicked", lambda _b: app.show_teacher())
        for widget in (choose, go, back):
            buttons.pack_start(widget, False, False, 0)
        self.add(buttons)

    def on_choose(self, _button):
        dialog = Gtk.FileChooserDialog(
            title="Choose test file", transient_for=self.app.window,
            action=Gtk.FileChooserAction.OPEN)
        dialog.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                           Gtk.STOCK_OPEN, Gtk.ResponseType.OK)
        answer = dialog.run()
        path = dialog.get_filename()
        dialog.destroy()
        if answer == Gtk.ResponseType.OK and path:
            self.path = path
            self.path_label.set_text("File: %s" % path)

    def on_import(self, _button):
        import json
        if not self.path:
            gtk_widgets.message(self.app.window, "Choose a file first.",
                                 Gtk.MessageType.ERROR)
            return
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except (OSError, ValueError):
            gtk_widgets.message(self.app.window,
                                 "That file is not a test file.",
                                 Gtk.MessageType.ERROR)
            return
        test_id, error = import_payload(self.app.store, payload)
        if error:
            gtk_widgets.message(self.app.window, error,
                                 Gtk.MessageType.ERROR)
            return
        test = self.app.store.get_test(test_id)
        self.app.show_test_editor(test)


def print_text_for_test(test):
    lines = [test.get("title", ""), ""]
    lines.append(test.get("description", "") or "No introduction.")
    lines.append("Presentation: %s. Order: %s." % (
        test.get("presentation", ""), test.get("sequence", "")))
    lines.append("")
    for number, question in enumerate(test.get("questions", []), start=1):
        lines.append("Q%d: %s (%s, weight %s)" % (
            number, question.get("text", ""),
            models.TYPE_NAMES.get(question.get("type"), ""),
            question.get("weight", 1)))
        qtype = question.get("type")
        if qtype in ("choice_number", "choice_letter"):
            style = models.question_style(question)
            for pos, choice in enumerate(question.get("choices", [])):
                mark = " (right answer)" if pos == question.get(
                    "correct_index") else ""
                lines.append("  %s. %s%s" % (
                    models.label_for(pos, style), choice, mark))
        else:
            right = models.correct_text(question)
            if right:
                lines.append("  Right answer: %s" % right)
        extra = str(question.get("explanation", "")).strip()
        if extra:
            lines.append("  Explanation: %s" % extra)
        lines.append("")
    return "\n".join(lines)


def run_print(parent, job_name, text, settings=None,
              action=Gtk.PrintOperationAction.PRINT_DIALOG,
              export_path=None):
    """Print plain text with Pango layout. Returns True when printed.

    Exporting needs export_path: settings alone cannot drive it.
    """
    operation = Gtk.PrintOperation()
    operation.set_job_name(job_name)
    if settings is not None:
        operation.set_print_settings(settings)
    if export_path is not None:
        operation.set_export_filename(export_path)
    layout_holder = {}

    def begin(_op, _ctx):
        pass

    def paginate(op, ctx):
        layout = ctx.create_pango_layout()
        layout.set_font_description(Pango.FontDescription("Sans 11"))
        width = ctx.get_width()
        layout.set_width(int(width * Pango.SCALE))
        layout.set_text(text, -1)
        count = layout.get_line_count()
        lines_per_page = 55
        pages = max(1, (count + lines_per_page - 1) // lines_per_page)
        op.set_n_pages(pages)
        layout_holder["layout"] = layout
        return True

    def draw(_op, ctx, page):
        layout = layout_holder["layout"]
        cr = ctx.get_cairo_context()
        cr.move_to(0, -page * ctx.get_height())
        PangoCairo.show_layout(cr, layout)

    operation.connect("begin-print", begin)
    operation.connect("paginate", paginate)
    operation.connect("draw-page", draw)
    try:
        result = operation.run(action, parent)
    except Exception:
        return False
    return result == Gtk.PrintOperationResult.APPLY
