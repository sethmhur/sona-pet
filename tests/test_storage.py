"""Tests for JSON storage: tests, users, records, sessions, media."""
import json
import os
import tempfile
import unittest

from sona_pet import storage


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = storage.Store(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_passwords_hash_and_check(self):
        hashed = storage.hash_password("secret")
        self.assertNotIn("secret", hashed)
        self.assertTrue(storage.check_password("secret", hashed))
        self.assertFalse(storage.check_password("wrong", hashed))
        self.assertFalse(storage.check_password("secret", "broken"))

    def test_test_round_trip(self):
        test = {"id": "", "title": "Quiz", "questions": []}
        test_id = self.store.save_test(test)
        self.assertTrue(test_id)
        self.assertEqual(self.store.get_test(test_id)["title"], "Quiz")
        self.assertEqual(len(self.store.list_tests()), 1)
        self.assertTrue(self.store.delete_test(test_id))
        self.assertIsNone(self.store.get_test(test_id))

    def test_bad_ids_are_rejected(self):
        self.assertIsNone(self.store.get_test("../x"))
        self.assertIsNone(self.store.get_test(""))

    def test_admin_and_students(self):
        self.assertFalse(self.store.admin_has_password())
        self.store.set_admin_password("teach")
        self.assertTrue(self.store.admin_has_password())
        self.assertTrue(self.store.check_admin("teach"))
        self.assertFalse(self.store.check_admin("nope"))
        self.assertTrue(self.store.add_student("Ann"))
        self.assertFalse(self.store.add_student("Ann"))
        self.assertFalse(self.store.add_student("  "))
        self.assertEqual(self.store.list_students(), ["Ann"])
        self.assertTrue(self.store.check_student("Ann", ""))
        self.store.set_student_password("Ann", "pw")
        self.assertTrue(self.store.check_student("Ann", "pw"))
        self.assertFalse(self.store.check_student("Ann", ""))
        self.assertTrue(self.store.delete_student("Ann"))
        self.assertFalse(self.store.delete_student("Ann"))

    def test_records(self):
        record = {"id": "r1", "student": "Ann", "finished": "2026-01-01",
                  "answers": {}, "manual": {}}
        self.store.save_record(record)
        self.assertEqual(self.store.get_record("r1")["student"], "Ann")
        self.assertTrue(self.store.set_manual_grade("r1", 2, True))
        self.assertTrue(self.store.get_record("r1")["manual"]["2"])
        self.assertEqual(len(self.store.list_records("Ann")), 1)
        self.assertEqual(len(self.store.list_records("Bob")), 0)
        self.assertTrue(self.store.delete_record("r1"))
        self.assertFalse(self.store.delete_record("r1"))

    def test_sessions(self):
        session = {"id": "s1", "student": "Ann", "finished": False}
        self.store.save_session(session)
        self.assertEqual(self.store.get_session("s1")["student"], "Ann")
        self.assertEqual(len(self.store.student_sessions("Ann")), 1)
        self.store.delete_session("s1")
        self.assertIsNone(self.store.get_session("s1"))

    def test_uploads_and_missing_media(self):
        name = self.store.save_upload("t1", "pic.png", b"123", "image")
        self.assertTrue(name.endswith(".png"))
        self.assertEqual(self.store.save_upload("t1", "evil.exe", b"1",
                                                "image"), "")
        self.assertEqual(self.store.save_upload("t1", "", b"1", "image"),
                         "")
        trav = self.store.save_upload("t1", "../../x.png", b"1", "image")
        self.assertTrue(trav.endswith("x.png"))
        test = {"id": "t1", "questions": [
            {"image": name, "audio": "gone.wav"},
            {"image": "", "audio": ""}]}
        missing = self.store.missing_media(test)
        self.assertEqual(len(missing), 1)
        self.assertIn("gone.wav", missing[0])
        self.assertEqual(storage.safe_name("../../Etc.PNG"), "etc.png")

    def test_files_are_json_on_disk(self):
        self.store.save_test({"id": "t9", "title": "Q", "questions": []})
        with open(os.path.join(self.tmp.name, "tests", "t9.json")) as handle:
            self.assertEqual(json.load(handle)["title"], "Q")


if __name__ == "__main__":
    unittest.main()
