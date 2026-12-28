"""Lesson flow for Sona Pet: no web or GTK code here.

This module runs a student session: ordering, tries, feedback, time
limits, and grading. Both front ends use it, so the rules live in one
place. Behavior matches the public Teacher's Pet manuals.
"""

import random
import secrets
import time

from . import models


def now_stamp():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def create(store, test, student):
    """Start a session and save it. Returns the session dict."""
    rng = random.Random()
    session = {
        "id": secrets.token_urlsafe(12),
        "test_id": test["id"],
        "test_title": test["title"],
        "student": student,
        "presentation": test.get("presentation", "test"),
        "sequence": test.get("sequence", "normal"),
        "time_limit": test.get("time_limit"),
        "tries": int(test.get("tries", 3)),
        "repeat_seconds": int(test.get("repeat_seconds", 40)),
        "order": [],
        "current": 0,
        "answers": {},
        "attempts": {},
        "history": [],
        "level": models.starting_level(test.get("questions", [])),
        "revealed": [],
        "started": now_stamp(),
        "started_epoch": time.time(),
        "finished": False,
        "notice": "",
        "begun": False,
    }
    if session["sequence"] in ("normal", "random"):
        session["order"] = models.order_questions(test, rng)
    else:
        pool = test.get("pool_count")
        session["pool_target"] = pool if pool else len(test["questions"])
        pos, level = models.pick_weighted(
            test["questions"], set(), [], session["level"], rng)
        session["level"] = level
        if pos is not None:
            session["order"] = [pos]
    store.save_session(session)
    return session


def begin(store, session):
    session["begun"] = True
    session["started_epoch"] = time.time()
    session["started"] = now_stamp()
    store.save_session(session)


def expired(session):
    limit = session.get("time_limit")
    if not limit:
        return False
    end = session.get("started_epoch", time.time()) + limit * 60
    return time.time() >= end


def current_position(session):
    order = session.get("order", [])
    if session.get("current", 0) >= len(order):
        return None
    return order[session["current"]]


def advance(store, session, test):
    """Move past the current question. Returns True when done."""
    order = session["order"]
    questions = test.get("questions", [])
    if session["sequence"] == "weighted":
        if session["current"] < len(order) - 1:
            session["current"] += 1
            store.save_session(session)
            return False
        pos = order[session["current"]] if order else 0
        if questions and pos < len(questions):
            given = session.get("answers", {}).get(str(pos))
            session["history"].append(
                models.grade_answer(questions[pos], given))
        target = session.get("pool_target", len(questions))
        if len(order) >= target or len(order) >= len(questions):
            session["current"] = len(order)
            store.save_session(session)
            return True
        nxt, level = models.pick_weighted(
            questions, set(order), session["history"],
            session["level"], random.Random())
        session["level"] = level
        if nxt is None:
            session["current"] = len(order)
            store.save_session(session)
            return True
        order.append(nxt)
        session["current"] = len(order) - 1
        store.save_session(session)
        return False
    session["current"] += 1
    store.save_session(session)
    return session["current"] >= len(order)


def finish(store, session, test):
    """Grade the session into a record. Returns the record."""
    record = {
        "id": secrets.token_hex(8),
        "test_id": test["id"],
        "test_title": test.get("title", ""),
        "student": session.get("student", ""),
        "presentation": session.get("presentation", "test"),
        "started": session.get("started", ""),
        "finished": now_stamp(),
        "seconds": int(time.time()
                       - session.get("started_epoch", time.time())),
        "order": list(session.get("order", [])),
        "answers": dict(session.get("answers", {})),
        "manual": {},
        "questions": [dict(q) for q in test.get("questions", [])],
        "final_notice": session.get("notice", ""),
    }
    store.save_record(record)
    store.delete_session(session["id"])
    return record


def submit_drill(store, session, test, pos, given):
    """Grade one drill or continuous answer. Returns a result dict."""
    question = test["questions"][pos]
    result = {"notice": "", "finished": False, "record": None}
    if question.get("type") == "information":
        if advance(store, session, test):
            result["finished"] = True
            result["record"] = finish(store, session, test)
        return result
    if str(pos) in session.get("revealed", []):
        result["notice"] = "The answer was already shown."
        if advance(store, session, test):
            result["finished"] = True
            result["record"] = finish(store, session, test)
        return result
    if given is None:
        result["notice"] = "Pick or type an answer first."
        return result
    session["answers"][str(pos)] = given
    if question.get("type") == "essay":
        result["notice"] = "Saved. Your teacher will read it."
        if advance(store, session, test):
            result["finished"] = True
            result["record"] = finish(store, session, test)
        else:
            store.save_session(session)
        return result
    if models.grade_answer(question, given):
        result["notice"] = "Correct!"
        extra = str(question.get("explanation", "")).strip()
        if extra:
            result["notice"] += " " + extra
        if advance(store, session, test):
            result["finished"] = True
            session["notice"] = result["notice"]
            result["record"] = finish(store, session, test)
        else:
            session["notice"] = result["notice"]
            store.save_session(session)
        return result
    key = str(pos)
    attempts = session.setdefault("attempts", {})
    attempts[key] = attempts.get(key, 0) + 1
    left = session.get("tries", 3) - attempts[key]
    if left <= 0:
        result["notice"] = "The answer is: %s" % models.correct_text(
            question)
        extra = str(question.get("explanation", "")).strip()
        if extra:
            result["notice"] += " " + extra
        session.setdefault("revealed", []).append(key)
        if advance(store, session, test):
            result["finished"] = True
            session["notice"] = result["notice"]
            result["record"] = finish(store, session, test)
        else:
            session["notice"] = result["notice"]
            store.save_session(session)
    else:
        result["notice"] = "Not correct. Try again. %d %s left." % (
            left, "try" if left == 1 else "tries")
        session["notice"] = result["notice"]
        store.save_session(session)
    return result


def timeout_tick(store, session, test, pos):
    """Count one continuous-mode timeout as a missed try."""
    question = test["questions"][pos]
    result = {"notice": "", "finished": False, "record": None}
    if question.get("type") == "information":
        if advance(store, session, test):
            result["finished"] = True
            result["record"] = finish(store, session, test)
        return result
    key = str(pos)
    attempts = session.setdefault("attempts", {})
    attempts[key] = attempts.get(key, 0) + 1
    left = session.get("tries", 3) - attempts[key]
    if left <= 0:
        result["notice"] = "Time is up. The answer is: %s" % (
            models.correct_text(question))
        session.setdefault("revealed", []).append(key)
        if advance(store, session, test):
            result["finished"] = True
            session["notice"] = result["notice"]
            result["record"] = finish(store, session, test)
        else:
            session["notice"] = result["notice"]
            store.save_session(session)
    else:
        result["notice"] = "Time is up. Here is the question again."
        session["notice"] = result["notice"]
        store.save_session(session)
    return result


def report_data(record):
    """Score a record. Returns (earned, possible, details, waiting)."""
    questions = record.get("questions", [])
    earned, possible, details = models.score_session(
        questions, record.get("answers", {}), record.get("manual", {}))
    waiting = sum(1 for pos, correct in details
                  if correct is None
                  and questions[pos].get("type") == "essay")
    return earned, possible, details, waiting
