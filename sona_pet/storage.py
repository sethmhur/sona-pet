"""File storage for Sona Pet: tests, users, records, and sessions.

Everything lives as plain JSON under one data folder, so a teacher
can copy, back up, or inspect it with any tool. Writes are atomic:
each save writes a temp file and then moves it into place.
"""

import hashlib
import json
import os
import secrets
import time

USERS_FILE = "users.json"
RECORDS_FILE = "records.json"
SESSIONS_FILE = "sessions.json"
TESTS_DIR = "tests"
MEDIA_DIR = "media"

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")
AUDIO_EXTENSIONS = (".wav", ".mp3", ".ogg", ".oga", ".m4a", ".flac")
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def hash_password(password):
    """Hash a password with a random salt. Returns salt$hash hex."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), 100000)
    return "%s$%s" % (salt, digest.hex())


def check_password(password, stored):
    """Return True when password matches a stored salt$hash value."""
    if not stored or "$" not in stored:
        return False
    salt, _, want = stored.partition("$")
    try:
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), 100000)
    except ValueError:
        return False
    return secrets.compare_digest(digest.hex(), want)


def safe_name(name):
    """Clean an uploaded file name so it stays a plain file name."""
    base = os.path.basename(str(name)).strip().lower()
    cleaned = "".join(c for c in base if c.isalnum() or c in "._-")
    cleaned = cleaned.strip("._")
    if not cleaned or "." not in cleaned:
        return ""
    return cleaned[-80:]


class Store:
    """Loads and saves every JSON file under a data folder."""

    def __init__(self, folder):
        self.folder = folder
        self.tests_dir = os.path.join(folder, TESTS_DIR)
        self.media_dir = os.path.join(folder, MEDIA_DIR)
        os.makedirs(self.tests_dir, exist_ok=True)
        os.makedirs(self.media_dir, exist_ok=True)

    def _path(self, name):
        return os.path.join(self.folder, name)

    def _read(self, name, default):
        path = self._path(name)
        if not os.path.exists(path):
            return default
        try:
            with open(path, "r", encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, ValueError):
            return default

    def _write(self, name, value):
        path = self._path(name)
        tmp = "%s.%d.tmp" % (path, os.getpid())
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(value, handle, indent=2, ensure_ascii=False)
        os.replace(tmp, path)

    # -- tests ---------------------------------------------------

    def list_tests(self):
        found = []
        for name in sorted(os.listdir(self.tests_dir)):
            if not name.endswith(".json"):
                continue
            test = self.get_test(name[:-5])
            if test is not None:
                found.append(test)
        return found

    def get_test(self, test_id):
        if not test_id or "/" in test_id or "\\" in test_id:
            return None
        path = os.path.join(self.tests_dir, test_id + ".json")
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, ValueError):
            return None

    def save_test(self, test):
        if not test.get("id"):
            test["id"] = secrets.token_hex(8)
        test["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        path = os.path.join(self.tests_dir, test["id"] + ".json")
        tmp = "%s.tmp" % path
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(test, handle, indent=2, ensure_ascii=False)
        os.replace(tmp, path)
        return test["id"]

    def delete_test(self, test_id):
        test = self.get_test(test_id)
        if test is None:
            return False
        path = os.path.join(self.tests_dir, test_id + ".json")
        os.remove(path)
        return True

    # -- media ---------------------------------------------------

    def media_folder(self, test_id):
        folder = os.path.join(self.media_dir, test_id)
        os.makedirs(folder, exist_ok=True)
        return folder

    def media_path(self, test_id, name):
        cleaned = safe_name(name)
        if not cleaned:
            return None
        folder = os.path.join(self.media_dir, test_id)
        path = os.path.join(folder, cleaned)
        if os.path.dirname(os.path.abspath(path)) != os.path.abspath(folder):
            return None
        return path

    def save_upload(self, test_id, name, data, kind):
        """Save an uploaded image or audio file. Returns the name."""
        cleaned = safe_name(name)
        if not cleaned or len(data) > MAX_UPLOAD_BYTES:
            return ""
        if kind == "image" and not cleaned.endswith(IMAGE_EXTENSIONS):
            return ""
        if kind == "audio" and not cleaned.endswith(AUDIO_EXTENSIONS):
            return ""
        stamped = "%s_%s" % (secrets.token_hex(4), cleaned)
        path = os.path.join(self.media_folder(test_id), stamped)
        with open(path, "wb") as handle:
            handle.write(data)
        return stamped

    def missing_media(self, test):
        """List media files a test names but that are not on disk."""
        missing = []
        folder = os.path.join(self.media_dir, test.get("id", ""))
        for pos, question in enumerate(test.get("questions", []), start=1):
            for key in ("image", "audio"):
                name = question.get(key)
                if name and not os.path.exists(os.path.join(folder, name)):
                    missing.append("Question %d: %s file %r is missing."
                                   % (pos, key, name))
        return missing

    # -- users ---------------------------------------------------

    def _users(self):
        data = self._read(USERS_FILE, {})
        if not isinstance(data, dict):
            return {}
        data.setdefault("admin_hash", "")
        if not isinstance(data.get("students"), dict):
            data["students"] = {}
        return data

    def admin_has_password(self):
        return bool(self._users().get("admin_hash"))

    def check_admin(self, password):
        return check_password(password, self._users().get("admin_hash", ""))

    def set_admin_password(self, password):
        data = self._users()
        data["admin_hash"] = hash_password(password)
        self._write(USERS_FILE, data)

    def list_students(self):
        return sorted(self._users()["students"])

    def add_student(self, name):
        name = str(name).strip()
        if not name:
            return False
        data = self._users()
        if name in data["students"]:
            return False
        data["students"][name] = {"hash": ""}
        self._write(USERS_FILE, data)
        return True

    def delete_student(self, name):
        data = self._users()
        if name not in data["students"]:
            return False
        del data["students"][name]
        self._write(USERS_FILE, data)
        return True

    def set_student_password(self, name, password):
        data = self._users()
        if name not in data["students"]:
            return False
        data["students"][name]["hash"] = hash_password(password)
        self._write(USERS_FILE, data)
        return True

    def check_student(self, name, password):
        data = self._users()
        entry = data["students"].get(name)
        if entry is None:
            return False
        if not entry.get("hash"):
            return True
        return check_password(password, entry.get("hash", ""))

    def clear_students(self):
        data = self._users()
        data["students"] = {}
        self._write(USERS_FILE, data)

    # -- records -------------------------------------------------

    def list_records(self, student=None):
        records = self._read(RECORDS_FILE, [])
        if not isinstance(records, list):
            return []
        if student and student != "All":
            records = [r for r in records if r.get("student") == student]
        records.sort(key=lambda r: r.get("finished", ""), reverse=True)
        return records

    def get_record(self, record_id):
        for record in self.list_records():
            if record.get("id") == record_id:
                return record
        return None

    def save_record(self, record):
        records = [r for r in self.list_records()
                   if r.get("id") != record.get("id")]
        records.append(record)
        self._write(RECORDS_FILE, records)
        return record["id"]

    def delete_record(self, record_id):
        records = self._read(RECORDS_FILE, [])
        kept = [r for r in records if r.get("id") != record_id]
        self._write(RECORDS_FILE, kept)
        return len(kept) != len(records)

    def delete_student_records(self, student):
        records = self._read(RECORDS_FILE, [])
        kept = [r for r in records if r.get("student") != student]
        self._write(RECORDS_FILE, kept)
        return len(records) - len(kept)

    def delete_all_records(self):
        self._write(RECORDS_FILE, [])

    def set_manual_grade(self, record_id, position, correct):
        record = self.get_record(record_id)
        if record is None:
            return False
        manual = record.setdefault("manual", {})
        manual[str(position)] = bool(correct)
        self.save_record(record)
        return True

    # -- sessions ------------------------------------------------

    def _sessions(self):
        data = self._read(SESSIONS_FILE, {})
        return data if isinstance(data, dict) else {}

    def get_session(self, session_id):
        return self._sessions().get(session_id)

    def save_session(self, session):
        data = self._sessions()
        data[session["id"]] = session
        self._write(SESSIONS_FILE, data)

    def delete_session(self, session_id):
        data = self._sessions()
        if session_id in data:
            del data[session_id]
            self._write(SESSIONS_FILE, data)

    def student_sessions(self, student):
        return [s for s in self._sessions().values()
                if s.get("student") == student and not s.get("finished")]
