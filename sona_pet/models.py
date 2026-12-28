"""Core models for Sona Pet: questions, tests, grading, and ordering.

This module is plain logic with no web or file code, so tests can
exercise every rule directly. All behavior here was reimplemented
from the public Teacher's Pet manuals, not from original code.
"""

PRESENTATIONS = ("drill", "test", "continuous")
SEQUENCES = ("normal", "random", "weighted")
QUESTION_TYPES = (
    "information",
    "essay",
    "fill_blank",
    "matching_number",
    "matching_letter",
    "choice_number",
    "choice_letter",
    "true_false",
)

# Default answer prompts, matching the meanings in the public manual.
DEFAULT_PROMPTS = {
    "information": "Information",
    "essay": "Enter answer",
    "fill_blank": "Enter answer",
    "matching_number": "Select matching answer",
    "matching_letter": "Select matching answer",
    "choice_number": "Choose one of the following",
    "choice_letter": "Choose one of the following",
    "true_false": "Select True or False",
}

TYPE_NAMES = {
    "information": "Information",
    "essay": "Essay",
    "fill_blank": "Fill in the blank",
    "matching_number": "Matching by number",
    "matching_letter": "Matching by letter",
    "choice_number": "Multiple choice by number",
    "choice_letter": "Multiple choice by letter",
    "true_false": "True or false",
}


def normalize_text(value):
    """Lowercase, trim, and collapse spaces for fair comparison."""
    if value is None:
        return ""
    return " ".join(str(value).split()).casefold()


def label_for(index, style):
    """Return the display label for a choice: 1,2,3 or A,B,C."""
    if style == "letter":
        return chr(ord("A") + index)
    return str(index + 1)


def question_style(question):
    """Return 'number' or 'letter' for matching and choice types."""
    if question.get("type", "").endswith("_letter"):
        return "letter"
    return "number"


def grade_answer(question, answer):
    """Grade one answer. Return True, False, or None.

    None means the question cannot be auto graded: information
    screens have no answer, and essays wait for the teacher.
    """
    qtype = question.get("type")
    if qtype in ("information", "essay"):
        return None
    if qtype == "fill_blank":
        given = normalize_text(answer)
        for accepted in question.get("accepted", []):
            if given == normalize_text(accepted):
                return True
        return False
    if qtype in ("choice_number", "choice_letter"):
        try:
            picked = int(answer)
        except (TypeError, ValueError):
            return False
        return picked == question.get("correct_index")
    if qtype == "true_false":
        if isinstance(answer, bool):
            picked = answer
        else:
            text = normalize_text(answer)
            if text in ("true", "t", "yes", "1"):
                picked = True
            elif text in ("false", "f", "no", "0"):
                picked = False
            else:
                return False
        return picked == bool(question.get("correct_bool"))
    if qtype in ("matching_number", "matching_letter"):
        if not isinstance(answer, dict):
            return False
        correct_map = question.get("correct_map", [])
        prompts = question.get("prompts", [])
        choices = question.get("match_choices", [])
        if len(correct_map) != len(prompts):
            return False
        for pos in range(len(prompts)):
            try:
                picked = int(answer.get(pos, answer.get(str(pos))))
            except (TypeError, ValueError):
                return False
            if picked < 0 or picked >= len(choices):
                return False
            if picked != correct_map[pos]:
                return False
        return True
    return False


def correct_text(question):
    """Human readable correct answer for reports and feedback."""
    qtype = question.get("type")
    if qtype in ("choice_number", "choice_letter"):
        choices = question.get("choices", [])
        index = question.get("correct_index", 0)
        style = question_style(question)
        if 0 <= index < len(choices):
            return "%s. %s" % (label_for(index, style), choices[index])
        return ""
    if qtype == "true_false":
        return "True" if question.get("correct_bool") else "False"
    if qtype == "fill_blank":
        return "; ".join(question.get("accepted", []))
    if qtype in ("matching_number", "matching_letter"):
        style = question_style(question)
        prompts = question.get("prompts", [])
        choices = question.get("match_choices", [])
        correct_map = question.get("correct_map", [])
        parts = []
        for pos, prompt in enumerate(prompts):
            if pos < len(correct_map):
                slot = correct_map[pos]
                if 0 <= slot < len(choices):
                    parts.append("%s = %s. %s" % (
                        prompt, label_for(slot, style), choices[slot]))
        return "; ".join(parts)
    return ""


def answer_text(question, answer):
    """Human readable student answer for reports."""
    qtype = question.get("type")
    if answer is None:
        return "No answer"
    if qtype in ("choice_number", "choice_letter"):
        choices = question.get("choices", [])
        style = question_style(question)
        try:
            index = int(answer)
        except (TypeError, ValueError):
            return "No answer"
        if 0 <= index < len(choices):
            return "%s. %s" % (label_for(index, style), choices[index])
        return "No answer"
    if qtype == "true_false":
        if isinstance(answer, bool):
            return "True" if answer else "False"
        text = normalize_text(answer)
        if text in ("true", "t", "yes", "1"):
            return "True"
        if text in ("false", "f", "no", "0"):
            return "False"
        return "No answer"
    if qtype in ("matching_number", "matching_letter"):
        if not isinstance(answer, dict):
            return "No answer"
        style = question_style(question)
        prompts = question.get("prompts", [])
        choices = question.get("match_choices", [])
        parts = []
        for pos, prompt in enumerate(prompts):
            raw = answer.get(pos, answer.get(str(pos)))
            try:
                slot = int(raw)
            except (TypeError, ValueError):
                parts.append("%s = no answer" % prompt)
                continue
            if 0 <= slot < len(choices):
                parts.append("%s = %s. %s" % (
                    prompt, label_for(slot, style), choices[slot]))
            else:
                parts.append("%s = no answer" % prompt)
        return "; ".join(parts)
    text = str(answer).strip()
    return text if text else "No answer"


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def validate_question(question, number):
    """Return a list of problems with one question. Empty means valid."""
    errors = []
    tag = "Question %d" % number
    if not str(question.get("text", "")).strip():
        errors.append("%s: question text is empty." % tag)
    qtype = question.get("type")
    if qtype not in QUESTION_TYPES:
        errors.append("%s: unknown type %r." % (tag, qtype))
        return errors
    weight = question.get("weight", 1)
    if not _is_int(weight) or weight < 1:
        errors.append("%s: weight must be a whole number of 1 or more."
                      % tag)
    if qtype in ("choice_number", "choice_letter"):
        choices = question.get("choices", [])
        if len(choices) < 2:
            errors.append("%s: needs at least 2 choices." % tag)
        for choice in choices:
            if not str(choice).strip():
                errors.append("%s: a choice is empty." % tag)
                break
        index = question.get("correct_index")
        if not _is_int(index) or not 0 <= index < len(choices):
            errors.append("%s: correct choice is out of range." % tag)
    elif qtype == "true_false":
        if not isinstance(question.get("correct_bool"), bool):
            errors.append("%s: needs a true or false answer." % tag)
    elif qtype == "fill_blank":
        accepted = question.get("accepted", [])
        if not accepted or not any(str(a).strip() for a in accepted):
            errors.append("%s: needs at least one accepted answer."
                          % tag)
    elif qtype in ("matching_number", "matching_letter"):
        prompts = question.get("prompts", [])
        choices = question.get("match_choices", [])
        correct_map = question.get("correct_map", [])
        if not prompts or not choices:
            errors.append("%s: needs prompts and choices to match."
                          % tag)
        if len(correct_map) != len(prompts):
            errors.append("%s: every prompt needs a matched choice."
                          % tag)
        else:
            for slot in correct_map:
                if not _is_int(slot) or not 0 <= slot < len(choices):
                    errors.append("%s: a matched choice is out of range."
                                  % tag)
                    break
        for item in list(prompts) + list(choices):
            if not str(item).strip():
                errors.append("%s: a matching item is empty." % tag)
                break
    return errors


def validate_test(test):
    """Return a list of problems with a test. Empty means valid."""
    errors = []
    title = str(test.get("title", "")).strip()
    if not title:
        errors.append("The test needs a title.")
    elif len(title) > 255:
        errors.append("The title is longer than 255 characters.")
    if test.get("presentation") not in PRESENTATIONS:
        errors.append("Presentation must be drill, test, or continuous.")
    if test.get("sequence") not in SEQUENCES:
        errors.append("Sequence must be normal, random, or weighted.")
    pool_count = test.get("pool_count")
    if pool_count is not None:
        if not _is_int(pool_count) or pool_count < 1:
            errors.append("Pool count must be a whole number of 1 or more.")
    time_limit = test.get("time_limit")
    if time_limit is not None:
        if not _is_int(time_limit) or time_limit < 1:
            errors.append("Time limit must be minutes of 1 or more.")
    tries = test.get("tries", 3)
    if not _is_int(tries) or tries < 1:
        errors.append("Tries must be a whole number of 1 or more.")
    repeat = test.get("repeat_seconds", 40)
    if not _is_int(repeat) or repeat < 1:
        errors.append("Repeat seconds must be a whole number of 1 or more.")
    questions = test.get("questions", [])
    if not questions:
        errors.append("The test needs at least one question.")
    for pos, question in enumerate(questions, start=1):
        errors.extend(validate_question(question, pos))
    return errors


def order_questions(test, rng):
    """Pick the question order for normal and random sequences.

    Returns a list of question positions. Weighted order is picked
    one question at a time by pick_weighted while the student works.
    """
    count = len(test.get("questions", []))
    positions = list(range(count))
    if test.get("sequence") == "random":
        rng.shuffle(positions)
        pool_count = test.get("pool_count")
        if _is_int(pool_count) and pool_count >= 1:
            positions = positions[:pool_count]
    return positions


def pick_weighted(questions, asked, history, level, rng):
    """Pick the next question for weighted sequence.

    questions: full question list. asked: set of positions already
    shown. history: True/False answers in order (ungraded skipped).
    level: current difficulty level. Returns (position, new level).
    Two right answers in a row raise the level, two wrong lower it.
    """
    remaining = [pos for pos in range(len(questions)) if pos not in asked]
    if not remaining:
        return None, level
    weights = [int(q.get("weight", 1)) for q in questions]
    graded = [h for h in history if h is not None]
    if len(graded) >= 2 and graded[-1] and graded[-2]:
        level = min(max(weights), level + 1)
    elif len(graded) >= 2 and not graded[-1] and not graded[-2]:
        level = max(min(weights), level - 1)
    best = min(abs(weights[pos] - level) for pos in remaining)
    tied = [pos for pos in remaining if abs(weights[pos] - level) == best]
    return rng.choice(tied), level


def starting_level(questions):
    """Middle difficulty weight, where weighted order begins."""
    weights = sorted(int(q.get("weight", 1)) for q in questions)
    if not weights:
        return 1
    return weights[len(weights) // 2]


def score_session(questions, answers, manual=None):
    """Score finished answers. Returns (earned, possible, details).

    answers maps question position to the student answer. manual
    maps position to True/False for teacher graded essays. Each
    detail is (position, correct) where correct may be None when
    an essay still waits for grading.
    """
    manual = manual or {}
    earned = 0
    possible = 0
    details = []
    for pos, question in enumerate(questions):
        if question.get("type") == "information":
            details.append((pos, None))
            continue
        weight = int(question.get("weight", 1))
        possible += weight
        # Keys may be strings after a JSON round trip.
        given = answers.get(pos, answers.get(str(pos)))
        mark = manual.get(pos, manual.get(str(pos)))
        if mark is not None:
            correct = bool(mark)
        else:
            correct = grade_answer(question, given)
        details.append((pos, correct))
        if correct:
            earned += weight
    return earned, possible, details
