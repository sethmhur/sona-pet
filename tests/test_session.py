"""Tests for lesson flow: drill, test, continuous, weighted, expiry."""
import tempfile
import time
import unittest

from sona_pet import models, session, storage


def make_test(**over):
    test = {
        "id": "", "title": "Flow Quiz", "description": "",
        "presentation": "drill", "sequence": "normal",
        "pool_count": None, "time_limit": None, "tries": 2,
        "repeat_seconds": 40, "prompts": dict(models.DEFAULT_PROMPTS),
        "teacher_email": "", "password_hash": "", "questions": [],
    }
    test.update(over)
    return test


def choice_q():
    return {"text": "Pick.", "type": "choice_number", "weight": 1,
            "choices": ["Up", "Down"], "correct_index": 0,
            "explanation": "", "image": "", "image_alt": "", "audio": ""}


def fill_q():
    return {"text": "Sky?", "type": "fill_blank", "weight": 1,
            "accepted": ["sun"], "explanation": "",
            "image": "", "image_alt": "", "audio": ""}


def essay_q():
    return {"text": "Say.", "type": "essay", "weight": 1,
            "explanation": "", "image": "", "image_alt": "", "audio": ""}


def info_q():
    return {"text": "Read.", "type": "information", "weight": 1,
            "explanation": "", "image": "", "image_alt": "", "audio": ""}


def tf_q(answer=True):
    return {"text": "True?", "type": "true_false", "weight": 1,
            "correct_bool": answer, "explanation": "",
            "image": "", "image_alt": "", "audio": ""}


class SessionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = storage.Store(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def start(self, test):
        self.store.save_test(test)
        sess = session.create(self.store, test, "Zed")
        session.begin(self.store, sess)
        return sess

    def test_drill_feedback_and_reveal(self):
        sess = self.start(make_test(questions=[choice_q(), fill_q()]))
        pos = session.current_position(sess)
        self.assertEqual(pos, 0)
        result = session.submit_drill(self.store, sess,
                                      self.store.get_test(sess["test_id"]),
                                      pos, 1)
        self.assertIn("Not correct", result["notice"])
        self.assertFalse(result["finished"])
        result = session.submit_drill(self.store, sess,
                                      self.store.get_test(sess["test_id"]),
                                      pos, 0)
        self.assertIn("Correct", result["notice"])
        pos = session.current_position(sess)
        self.assertEqual(pos, 1)
        test = self.store.get_test(sess["test_id"])
        session.submit_drill(self.store, sess, test, pos, "moon")
        result = session.submit_drill(self.store, sess, test, pos, "star")
        self.assertIn("The answer is", result["notice"])
        self.assertTrue(result["finished"])
        record = result["record"]
        earned, possible, _, _ = session.report_data(record)
        self.assertEqual((earned, possible), (1, 2))
        self.assertIn("The answer is", record["final_notice"])

    def test_blank_answer_asks_first(self):
        sess = self.start(make_test(questions=[choice_q()]))
        test = self.store.get_test(sess["test_id"])
        result = session.submit_drill(self.store, sess, test, 0, None)
        self.assertIn("first", result["notice"])
        self.assertFalse(result["finished"])

    def test_test_mode_saves_without_feedback(self):
        sess = self.start(make_test(presentation="test",
                                    questions=[tf_q(False), essay_q()]))
        sess["answers"]["0"] = "false"
        self.store.save_session(sess)
        done = session.advance(self.store, sess,
                               self.store.get_test(sess["test_id"]))
        self.assertFalse(done)
        self.assertEqual(session.current_position(sess), 1)
        sess["answers"]["1"] = "my thoughts"
        done = session.advance(self.store, sess,
                               self.store.get_test(sess["test_id"]))
        self.assertTrue(done)
        record = session.finish(self.store, sess,
                                self.store.get_test(sess["test_id"]))
        earned, possible, _, waiting = session.report_data(record)
        self.assertEqual((earned, possible, waiting), (1, 2, 1))
        self.store.set_manual_grade(record["id"], 1, True)
        record = self.store.get_record(record["id"])
        earned, _, _, waiting = session.report_data(record)
        self.assertEqual((earned, waiting), (2, 0))

    def test_continuous_timeouts(self):
        sess = self.start(make_test(presentation="continuous",
                                    questions=[tf_q(True), info_q()]))
        test = self.store.get_test(sess["test_id"])
        result = session.timeout_tick(self.store, sess, test, 0)
        self.assertIn("again", result["notice"])
        result = session.timeout_tick(self.store, sess, test, 0)
        self.assertIn("Time is up. The answer is", result["notice"])
        self.assertEqual(session.current_position(sess), 1)
        result = session.timeout_tick(self.store, sess, test, 1)
        self.assertTrue(result["finished"])

    def test_weighted_picks_subset(self):
        questions = [dict(tf_q(True), text="e", weight=1),
                     dict(tf_q(True), text="m", weight=2),
                     dict(tf_q(True), text="h", weight=3)]
        sess = self.start(make_test(sequence="weighted", pool_count=2,
                                    questions=questions))
        self.assertEqual(len(sess["order"]), 1)
        test = self.store.get_test(sess["test_id"])
        pos = session.current_position(sess)
        result = session.submit_drill(self.store, sess, test, pos, "true")
        self.assertFalse(result["finished"])
        sess = self.store.get_session(sess["id"])
        self.assertEqual(len(sess["order"]), 2)
        pos = session.current_position(sess)
        result = session.submit_drill(self.store, sess, test, pos, "true")
        self.assertTrue(result["finished"])
        self.assertEqual(len(result["record"]["order"]), 2)

    def test_random_limits_pool(self):
        questions = [tf_q(True), tf_q(False), tf_q(True)]
        sess = self.start(make_test(sequence="random", pool_count=2,
                                    questions=questions))
        self.assertEqual(len(sess["order"]), 2)

    def test_expiry(self):
        sess = self.start(make_test(time_limit=30, questions=[choice_q()]))
        self.assertFalse(session.expired(sess))
        sess["started_epoch"] = time.time() - 3600
        self.assertTrue(session.expired(sess))


if __name__ == "__main__":
    unittest.main()
