"""Student screens for Sona Pet: home, login, intro, take, report."""

from . import gtk_env

gtk_env.ensure()

import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib  # noqa: E402

from . import gtk_widgets, models, samples, session, storage  # noqa: E402


class HomeView(Gtk.Box):
    """Test list, resume list, and doors to every area."""

    def __init__(self, app):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.app = app
        self.set_border_width(12)
        self.title = Gtk.Label(xalign=0)
        self.title.set_markup("<b>Welcome to Sona Pet</b>")
        self.add(self.title)
        self.who = Gtk.Label(xalign=0)
        self.add(self.who)
        self.resume_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.add(self.resume_box)
        self.resume_list = None
        self.add(Gtk.Label(label="Take a test or drill:", xalign=0))
        self.test_list = Gtk.ListBox()
        gtk_widgets.set_accessible_name(self.test_list,
                                        "Take a test or drill")
        scroller = gtk_widgets.scrolled(self.test_list, min_height=200)
        self.add(scroller)
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.login_button = Gtk.Button(label="_Log in")
        self.login_button.connect("clicked", self.on_login)
        teacher = Gtk.Button(label="_Teacher area")
        teacher.connect("clicked", lambda _b: app.show_teacher())
        display = Gtk.Button(label="_Display options")
        display.connect("clicked", lambda _b: app.show_options())
        help_button = Gtk.Button(label="_Help")
        help_button.connect("clicked", lambda _b: app.show_help())
        for widget in (self.login_button, teacher, display, help_button):
            buttons.pack_start(widget, False, False, 0)
        self.add(buttons)

    def refresh(self):
        store = self.app.store
        for child in list(self.resume_box.get_children()):
            self.resume_box.remove(child)
        for child in list(self.test_list.get_children()):
            self.test_list.remove(child)
        student = self.app.student
        if student:
            self.who.set_text("Student: %s" % student)
            self.login_button.set_label("Log _out")
        else:
            self.who.set_text("Not logged in.")
            self.login_button.set_label("_Log in")
        open_sessions = store.student_sessions(student) if student else []
        self.resume_list = None
        if open_sessions:
            self.resume_box.add(Gtk.Label(
                label="Continue where you left off:", xalign=0))
            self.resume_list = Gtk.ListBox()
            gtk_widgets.set_accessible_name(
                self.resume_list, "Continue where you left off")
            for sess in open_sessions:
                done = len(sess.get("answers", {}))
                total = len(sess.get("order", []))
                text = "Continue %s (%d of %d answered)" % (
                    sess["test_title"], done, total)
                button = Gtk.Button(label=text)
                button.connect("clicked", self.on_resume, sess["id"])
                row = Gtk.ListBoxRow()
                row.add(button)
                gtk_widgets.set_accessible_name(row, text)
                self.resume_list.add(row)
            self.resume_box.add(self.resume_list)
        tests = store.list_tests()
        if not tests:
            self.test_list.add(Gtk.Label(
                label="No tests yet. Ask your teacher to make one.",
                xalign=0))
        for test in tests:
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            info = "%s (%s, %d questions)" % (
                test["title"], test.get("presentation", "test"),
                len(test.get("questions", [])))
            inner.pack_start(Gtk.Label(label=info, xalign=0), True, True, 0)
            start = Gtk.Button(label="_Start")
            gtk_widgets.set_accessible_name(
                start, "Start %s" % test["title"])
            start.connect("clicked", self.on_start, test["id"])
            inner.pack_start(start, False, False, 0)
            row = Gtk.ListBoxRow()
            row.add(inner)
            gtk_widgets.set_accessible_name(row, info)
            self.test_list.add(row)
        self.show_all()

    def on_login(self, _button):
        if self.app.student:
            self.app.student = ""
            self.refresh()
            return
        dialog = LoginDialog(self.app.window)
        name, password = dialog.run_and_get()
        if name is None:
            return
        store = self.app.store
        if name in store.list_students():
            if not store.check_student(name, password):
                gtk_widgets.message(self.app.window, "Wrong password.",
                                     Gtk.MessageType.ERROR)
                return
        else:
            store.add_student(name)
        self.app.student = name
        self.refresh()

    def on_start(self, _button, test_id):
        app = self.app
        if not app.student:
            dialog = LoginDialog(app.window)
            name, password = dialog.run_and_get()
            if name is None:
                return
            if name in app.store.list_students():
                if not app.store.check_student(name, password):
                    gtk_widgets.message(app.window, "Wrong password.",
                                         Gtk.MessageType.ERROR)
                    return
            else:
                app.store.add_student(name)
            app.student = name
        test = app.store.get_test(test_id)
        if test is None:
            return
        sess = session.create(app.store, test, app.student)
        app.show_intro(sess)

    def on_resume(self, _button, session_id):
        sess = self.app.store.get_session(session_id)
        if sess is None:
            self.refresh()
            return
        if sess.get("begun"):
            self.app.show_take(sess)
        else:
            self.app.show_intro(sess)


class LoginDialog(Gtk.Dialog):
    def __init__(self, parent):
        super().__init__(title="Log in", transient_for=parent, modal=True)
        self.add_buttons(Gtk.STOCK_CANCEL, Gtk.ResponseType.CANCEL,
                         Gtk.STOCK_OK, Gtk.ResponseType.OK)
        self.set_default_response(Gtk.ResponseType.OK)
        area = self.get_content_area()
        area.set_border_width(12)
        area.set_spacing(6)
        self.name = Gtk.Entry()
        self.password = Gtk.Entry()
        self.password.set_visibility(False)
        area.add(gtk_widgets.labeled_row("_Your name:", self.name))
        area.add(gtk_widgets.labeled_row(
            "_Password (if your teacher set one):", self.password))
        area.add(Gtk.Label(
            label="New here? Just type your name.", xalign=0))
        self.show_all()

    def run_and_get(self):
        answer = self.run()
        name = self.name.get_text().strip()
        password = self.password.get_text()
        self.destroy()
        if answer != Gtk.ResponseType.OK or not name:
            return None, ""
        return name, password


class IntroView(Gtk.Box):
    def __init__(self, app, sess):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.app = app
        self.session = sess
        self.set_border_width(12)
        test = app.store.get_test(sess["test_id"])
        title = sess.get("test_title", "")
        heading = Gtk.Label(xalign=0)
        heading.set_markup("<b>%s</b>" % GLib.markup_escape_text(title))
        self.add(heading)
        if test and str(test.get("description", "")).strip():
            text = Gtk.Label(label=test["description"], xalign=0)
            text.set_line_wrap(True)
            self.add(text)
        facts = ["Presentation: %s" % sess.get("presentation", "test"),
                 "Questions: %d" % len(sess.get("order", []))]
        if sess.get("time_limit"):
            facts.append("Time limit: %d minutes" % sess["time_limit"])
        self.add(Gtk.Label(label="\n".join(facts), xalign=0))
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        begin = Gtk.Button(label="_Begin")
        begin.connect("clicked", self.on_begin)
        back = Gtk.Button(label="_Back")
        back.connect("clicked", lambda _b: app.show_home())
        buttons.pack_start(begin, False, False, 0)
        buttons.pack_start(back, False, False, 0)
        self.add(buttons)

    def on_begin(self, _button):
        session.begin(self.app.store, self.session)
        self.app.show_take(self.session)


class TakeView(Gtk.Box):
    """One question at a time, with feedback and navigation."""

    def __init__(self, app, sess):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.app = app
        self.session = sess
        self.set_border_width(12)
        self.position = Gtk.Label(xalign=0)
        self.add(self.position)
        self.time_label = Gtk.Label(xalign=0)
        self.add(self.time_label)
        self.notice = Gtk.Label(xalign=0)
        self.notice.set_line_wrap(True)
        self.notice.set_can_focus(True)
        self.add(self.notice)
        self.countdown = Gtk.Label(xalign=0)
        self.add(self.countdown)
        self.work = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.add(gtk_widgets.scrolled(self.work, min_height=260))
        self.nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.add(self.nav)
        self.answer_box = None
        self.question_label = None
        self.seconds_left = 0
        self.timer_id = GLib.timeout_add_seconds(1, self.on_tick)
        self.connect("key-press-event", self.on_key)
        self.refresh()

    def cleanup(self):
        if self.timer_id:
            GLib.source_remove(self.timer_id)
            self.timer_id = 0
        self.app.player.stop()

    def test(self):
        return self.app.store.get_test(self.session["test_id"])

    def show_notice(self, text):
        self.notice.set_text(text)
        if text:
            self.notice.grab_focus()

    def refresh(self):
        sess = self.session
        test = self.test()
        if test is None:
            self.app.show_home()
            return
        if session.expired(sess):
            record = session.finish(self.app.store, sess, test)
            self.app.show_report(record, expired=True)
            return
        order = sess.get("order", [])
        if sess.get("current", 0) >= len(order):
            if sess.get("presentation") == "test":
                self.app.show_review(sess)
            else:
                record = session.finish(self.app.store, sess, test)
                self.app.show_report(record)
            return
        for child in list(self.work.get_children()):
            self.work.remove(child)
        for child in list(self.nav.get_children()):
            self.nav.remove(child)
        pos = order[sess["current"]]
        question = test["questions"][pos]
        total = len(order)
        if sess.get("sequence") == "weighted":
            total = sess.get("pool_target", total)
        self.position.set_text("Question %d of %d. %s." % (
            sess["current"] + 1, total,
            models.TYPE_NAMES.get(question.get("type"), "")))
        self.question_label = Gtk.Label(xalign=0)
        self.question_label.set_text(question.get("text", ""))
        self.question_label.set_line_wrap(True)
        self.question_label.set_selectable(True)
        self.question_label.set_can_focus(True)
        self.work.add(self.question_label)
        if question.get("image") or question.get("audio"):
            self.work.add(gtk_widgets.MediaBox(
                self.app.store, test["id"], question, self.app.player))
        prompts = test.get("prompts", {})
        prompt = prompts.get(question.get("type"),
                             models.DEFAULT_PROMPTS.get(
                                 question.get("type"), "Answer"))
        saved = sess.get("answers", {}).get(str(pos))
        qtype = question.get("type")
        if qtype == "information":
            go = Gtk.Button(label="_Continue")
            go.connect("clicked", self.on_info_next)
            self.work.add(go)
        else:
            self.answer_box = gtk_widgets.AnswerWidget(
                question, prompt, saved)
            self.work.add(self.answer_box)
            actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,
                              spacing=6)
            if sess.get("presentation") == "test":
                save = Gtk.Button(label="_Save answer")
                save.connect("clicked", self.on_save, False)
                save_next = Gtk.Button(label="Save and _next")
                save_next.connect("clicked", self.on_save, True)
                actions.pack_start(save, False, False, 0)
                actions.pack_start(save_next, False, False, 0)
            else:
                submit = Gtk.Button(label="_Submit answer")
                submit.connect("clicked", self.on_submit)
                actions.pack_start(submit, False, False, 0)
            self.work.add(actions)
        self.build_nav()
        self.seconds_left = sess.get("repeat_seconds", 40)
        self.update_time()
        stored = sess.pop("notice", "")
        if stored:
            self.show_notice(stored)
        self.show_all()

    def build_nav(self):
        sess = self.session
        order = sess.get("order", [])
        if sess.get("current", 0) > 0:
            back = Gtk.Button(label="_Back")
            back.connect("clicked", self.on_back)
            self.nav.pack_start(back, False, False, 0)
        forward = Gtk.Button(label="_Next")
        forward.connect("clicked", self.on_next)
        repeat = Gtk.Button(label="_Repeat question")
        repeat.connect("clicked", self.on_repeat)
        if sess.get("presentation") == "test":
            finish = Gtk.Button(label="_Finish and review")
        else:
            finish = Gtk.Button(label="_Finish")
        finish.connect("clicked", self.on_finish)
        self.nav.pack_start(forward, False, False, 0)
        self.nav.pack_start(repeat, False, False, 0)
        self.nav.pack_start(finish, False, False, 0)
        goto = Gtk.ComboBoxText()
        for index in range(len(order)):
            mark = "answered" if str(order[index]) in sess.get(
                "answers", {}) else "not answered"
            goto.append(str(index), "Question %d (%s)" % (index + 1, mark))
        goto.set_active(sess.get("current", 0))
        goto_label = Gtk.Label(label="Go to:", use_underline=True)
        goto_label.set_mnemonic_widget(goto)
        go = Gtk.Button(label="_Go")
        go.connect("clicked", self.on_goto, goto)
        self.nav.pack_start(goto_label, False, False, 0)
        self.nav.pack_start(goto, False, False, 0)
        self.nav.pack_start(go, False, False, 0)

    def on_key(self, _widget, event):
        if event.keyval == Gdk.KEY_F2 and self.question_label is not None:
            self.question_label.grab_focus()
            return True
        return False

    def update_time(self):
        sess = self.session
        if sess.get("time_limit"):
            import time
            left = int(sess.get("started_epoch", time.time())
                       + sess["time_limit"] * 60 - time.time())
            left = max(0, left)
            self.time_label.set_text("Time left: %d minutes %d seconds."
                                     % (left // 60, left % 60))
        else:
            self.time_label.set_text("")
        if sess.get("presentation") == "continuous":
            self.countdown.set_text("Moving on in %d seconds."
                                    % max(0, self.seconds_left))
        else:
            self.countdown.set_text("")

    def on_tick(self):
        if not self.timer_id:
            return False
        sess = self.session
        test = self.test()
        if test is None:
            return False
        if session.expired(sess):
            record = session.finish(self.app.store, sess, test)
            self.app.show_report(record, expired=True)
            return False
        if sess.get("presentation") == "continuous":
            self.seconds_left -= 1
            if self.seconds_left <= 0:
                pos = session.current_position(sess)
                if pos is None:
                    if sess.get("current", 0) >= len(sess.get("order", [])):
                        record = session.finish(self.app.store, sess, test)
                        self.app.show_report(record)
                        return False
                else:
                    result = session.timeout_tick(
                        self.app.store, sess, test, pos)
                    if result["finished"]:
                        self.app.show_report(result["record"])
                        return False
                    self.refresh()
                    self.show_notice(result["notice"])
                    return True
        self.update_time()
        return True

    def current_q(self):
        sess = self.session
        test = self.test()
        pos = session.current_position(sess)
        if test is None or pos is None:
            return None, None, None
        return test, pos, test["questions"][pos]

    def on_submit(self, _button):
        test, pos, _ = self.current_q()
        if test is None:
            return
        given = self.answer_box.get_answer()
        result = session.submit_drill(self.app.store, self.session,
                                      test, pos, given)
        if result["finished"]:
            self.app.show_report(result["record"])
        else:
            self.refresh()
            self.show_notice(result["notice"])

    def on_save(self, _button, move_next):
        test, pos, _ = self.current_q()
        if test is None:
            return
        given = self.answer_box.get_answer()
        if given is None:
            self.show_notice("Pick or type an answer first.")
            return
        self.session["answers"][str(pos)] = given
        self.app.store.save_session(self.session)
        if move_next:
            if session.advance(self.app.store, self.session, test):
                self.app.show_review(self.session)
                return
            self.refresh()
        else:
            self.show_notice("Answer saved.")

    def on_info_next(self, _button):
        test = self.test()
        if test is None:
            return
        if session.advance(self.app.store, self.session, test):
            if self.session.get("presentation") == "test":
                self.app.show_review(self.session)
            else:
                record = session.finish(self.app.store, self.session, test)
                self.app.show_report(record)
        else:
            self.refresh()

    def on_back(self, _button):
        sess = self.session
        sess["current"] = max(0, sess.get("current", 0) - 1)
        self.app.store.save_session(sess)
        self.refresh()

    def on_next(self, _button):
        test = self.test()
        if test is None:
            return
        if session.advance(self.app.store, self.session, test):
            if self.session.get("presentation") == "test":
                self.app.show_review(self.session)
            else:
                record = session.finish(self.app.store, self.session, test)
                self.app.show_report(record)
        else:
            self.refresh()

    def on_repeat(self, _button):
        if self.question_label is not None:
            self.question_label.grab_focus()

    def on_goto(self, _button, goto):
        index = goto.get_active()
        if index is not None and index >= 0:
            self.session["current"] = index
            self.app.store.save_session(self.session)
            self.refresh()

    def on_finish(self, _button):
        test = self.test()
        if test is None:
            return
        if self.session.get("presentation") == "test":
            self.app.show_review(self.session)
        else:
            record = session.finish(self.app.store, self.session, test)
            self.app.show_report(record)


class ReviewView(Gtk.Box):
    def __init__(self, app, sess):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.app = app
        self.session = sess
        self.set_border_width(12)
        self.add(Gtk.Label(label="End of test. Review your answers, "
                                 "or grade it.", xalign=0))
        test = app.store.get_test(sess["test_id"])
        self.answer_list = Gtk.ListBox()
        gtk_widgets.set_accessible_name(self.answer_list,
                                        "Answers to review")
        order = sess.get("order", [])
        questions = test.get("questions", []) if test else []
        for index, pos in enumerate(order):
            if pos >= len(questions):
                continue
            question = questions[pos]
            given = sess.get("answers", {}).get(str(pos))
            inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            text = "Q%d: %s\nYour answer: %s" % (
                index + 1, question.get("text", ""),
                models.answer_text(question, given))
            inner.pack_start(Gtk.Label(label=text, xalign=0), True, True, 0)
            change = Gtk.Button(label="Change")
            change.connect("clicked", self.on_change, index)
            gtk_widgets.set_accessible_name(
                change, "Change answer to question %d" % (index + 1))
            inner.pack_start(change, False, False, 0)
            row = Gtk.ListBoxRow()
            row.add(inner)
            gtk_widgets.set_accessible_name(
                row, "Q%d: %s. Your answer: %s" % (
                    index + 1, question.get("text", ""),
                    models.answer_text(question, given)))
            self.answer_list.add(row)
        self.add(gtk_widgets.scrolled(self.answer_list, min_height=260))
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        grade = Gtk.Button(label="_Grade the test")
        grade.connect("clicked", self.on_grade)
        buttons.pack_start(grade, False, False, 0)
        self.add(buttons)

    def on_change(self, _button, index):
        self.session["current"] = index
        self.app.store.save_session(self.session)
        self.app.show_take(self.session)

    def on_grade(self, _button):
        test = self.app.store.get_test(self.session["test_id"])
        if test is None:
            self.app.show_home()
            return
        record = session.finish(self.app.store, self.session, test)
        self.app.show_report(record)


class ReportView(Gtk.Box):
    def __init__(self, app, record, expired=False):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.app = app
        self.record = record
        self.set_border_width(12)
        questions = record.get("questions", [])
        earned, possible, details, waiting = session.report_data(record)
        if expired:
            self.add(Gtk.Label(label="Time ran out. This is what was "
                                     "answered.", xalign=0))
        if record.get("final_notice"):
            self.add(Gtk.Label(label=record["final_notice"], xalign=0))
        percent = (100.0 * earned / possible) if possible else 0.0
        minutes, secs = divmod(int(record.get("seconds", 0)), 60)
        summary = [
            "Test: %s" % record.get("test_title", ""),
            "Student: %s" % record.get("student", ""),
            "Finished: %s" % record.get("finished", ""),
            "Time spent: %d minutes %d seconds." % (minutes, secs),
            "Score: %d out of %d points (%.0f%%)."
            % (earned, possible, percent),
        ]
        if waiting:
            summary.append("%d essay answer(s) wait for the teacher."
                           % waiting)
        self.add(Gtk.Label(label="\n".join(summary), xalign=0))
        self.result_list = Gtk.ListBox()
        gtk_widgets.set_accessible_name(self.result_list,
                                        "Question results")
        order = record.get("order") or list(range(len(questions)))
        answers = record.get("answers", {})
        manual = record.get("manual", {})
        for number, pos in enumerate(order, start=1):
            if pos >= len(questions):
                continue
            question = questions[pos]
            if question.get("type") == "information":
                item = Gtk.ListBoxRow()
                item.add(Gtk.Label(
                    label="Info: %s" % question.get("text", ""), xalign=0))
                gtk_widgets.set_accessible_name(
                    item, "Info: %s" % question.get("text", ""))
                self.result_list.add(item)
                continue
            given = answers.get(pos, answers.get(str(pos)))
            mark = manual.get(pos, manual.get(str(pos)))
            if mark is not None:
                verdict = "Correct" if mark else "Wrong"
            else:
                correct = models.grade_answer(question, given)
                verdict = ("Waits for grading" if correct is None
                           else "Correct" if correct else "Wrong")
            lines = ["Q: %s" % question.get("text", ""),
                     "Result: %s" % verdict,
                     "Your answer: %s" % models.answer_text(
                         question, given)]
            if question.get("type") != "essay":
                lines.append("Right answer: %s" % models.correct_text(
                    question))
            extra = str(question.get("explanation", "")).strip()
            if extra:
                lines.append("Explanation: %s" % extra)
            lines.append("Weight: %s" % question.get("weight", 1))
            item = Gtk.ListBoxRow()
            item.add(Gtk.Label(label="\n".join(lines), xalign=0))
            gtk_widgets.set_accessible_name(
                item, "Question %d: %s. Result: %s" % (
                    number, question.get("text", ""), verdict))
            self.result_list.add(item)
            if app.admin and question.get("type") == "essay":
                grade_inner = Gtk.Box(
                    orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                grade_inner.add(Gtk.Label(label="Grade this essay:"))
                right = Gtk.Button(label="Right")
                wrong = Gtk.Button(label="Wrong")
                right.connect("clicked", self.on_mark, pos, True)
                wrong.connect("clicked", self.on_mark, pos, False)
                gtk_widgets.set_accessible_name(
                    right, "Mark question %d essay right" % number)
                gtk_widgets.set_accessible_name(
                    wrong, "Mark question %d essay wrong" % number)
                grade_inner.pack_start(right, False, False, 0)
                grade_inner.pack_start(wrong, False, False, 0)
                grade_row = Gtk.ListBoxRow()
                grade_row.add(grade_inner)
                gtk_widgets.set_accessible_name(
                    grade_row, "Grade the essay in question %d" % number)
                self.result_list.add(grade_row)
        self.add(gtk_widgets.scrolled(self.result_list, min_height=260))
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        mail = Gtk.Button(label="_Email these results")
        mail.connect("clicked", self.on_mail)
        close = Gtk.Button(label="_Close")
        close.connect("clicked", lambda _b: app.show_home())
        buttons.pack_start(mail, False, False, 0)
        buttons.pack_start(close, False, False, 0)
        self.add(buttons)

    def on_mark(self, _button, pos, correct):
        self.app.store.set_manual_grade(self.record["id"], pos, correct)
        self.record = self.app.store.get_record(self.record["id"])
        self.app.show_report(self.record)

    def on_mail(self, _button):
        import urllib.parse
        record = self.record
        questions = record.get("questions", [])
        answers = record.get("answers", {})
        earned, possible, _, _ = session.report_data(record)
        lines = ["Test: %s" % record.get("test_title", ""),
                 "Student: %s" % record.get("student", ""),
                 "Finished: %s" % record.get("finished", ""),
                 "Score: %d out of %d" % (earned, possible), ""]
        order = record.get("order") or list(range(len(questions)))
        for number, pos in enumerate(order, start=1):
            if pos >= len(questions):
                continue
            question = questions[pos]
            given = answers.get(pos, answers.get(str(pos)))
            lines.append("Q%d: %s" % (number, question.get("text", "")))
            lines.append("Answer: %s" % models.answer_text(question, given))
            lines.append("")
        test = self.app.store.get_test(record.get("test_id", ""))
        address = ""
        if test:
            address = str(test.get("teacher_email", "")).strip()
        query = urllib.parse.urlencode({
            "subject": "Results: %s (%s)" % (
                record.get("test_title", ""), record.get("student", "")),
            "body": "\n".join(lines),
        })
        uri = "mailto:%s?%s" % (urllib.parse.quote(address), query)
        try:
            Gtk.show_uri_on_window(self.app.window, uri,
                                   Gdk.CURRENT_TIME)
        except Exception:
            gtk_widgets.message(self.app.window,
                                 "Could not open your mail app.",
                                 Gtk.MessageType.ERROR)
