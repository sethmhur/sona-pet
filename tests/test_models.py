"""Tests for grading, validation, ordering, and scoring rules."""
import random
import unittest

from sona_pet import models


def choice():
    return {"type": "choice_letter", "weight": 1, "text": "Pick one.",
            "choices": ["Apple", "Banana", "Cherry"], "correct_index": 1}


def matching():
    return {"type": "matching_number", "weight": 2,
            "prompts": ["Cat", "Dog"],
            "match_choices": ["Barks", "Meows"], "correct_map": [1, 0]}


class GradeTest(unittest.TestCase):
    def test_information_and_essay_are_not_auto_graded(self):
        self.assertIsNone(models.grade_answer({"type": "information"},
                                              "anything"))
        self.assertIsNone(models.grade_answer({"type": "essay"}, "text"))

    def test_fill_blank_matches_any_answer_case_insensitive(self):
        question = {"type": "fill_blank", "accepted": ["George Washington",
                                                       "Washington"]}
        self.assertTrue(models.grade_answer(question, "washington"))
        self.assertTrue(models.grade_answer(question, "  George   Washington "))
        self.assertFalse(models.grade_answer(question, "Adams"))
        self.assertFalse(models.grade_answer(question, ""))

    def test_choice(self):
        self.assertTrue(models.grade_answer(choice(), 1))
        self.assertTrue(models.grade_answer(choice(), "1"))
        self.assertFalse(models.grade_answer(choice(), 0))
        self.assertFalse(models.grade_answer(choice(), ""))
        self.assertFalse(models.grade_answer(choice(), None))

    def test_true_false(self):
        question = {"type": "true_false", "correct_bool": True}
        self.assertTrue(models.grade_answer(question, True))
        self.assertTrue(models.grade_answer(question, "T"))
        self.assertTrue(models.grade_answer(question, "true"))
        self.assertFalse(models.grade_answer(question, "false"))
        self.assertFalse(models.grade_answer(question, "maybe"))

    def test_matching_needs_every_pair(self):
        self.assertTrue(models.grade_answer(matching(), {"0": 1, "1": 0}))
        self.assertTrue(models.grade_answer(matching(), {0: 1, 1: 0}))
        self.assertFalse(models.grade_answer(matching(), {"0": 0, "1": 0}))
        self.assertFalse(models.grade_answer(matching(), {"0": 1}))
        self.assertFalse(models.grade_answer(matching(), "nope"))

    def test_correct_and_answer_text(self):
        self.assertEqual(models.correct_text(choice()), "B. Banana")
        self.assertEqual(models.answer_text(choice(), 2), "C. Cherry")
        self.assertEqual(models.answer_text(choice(), None), "No answer")
        self.assertEqual(models.correct_text(matching()),
                         "Cat = 2. Meows; Dog = 1. Barks")


class ValidateTest(unittest.TestCase):
    def test_good_test_passes(self):
        test = {"title": "Quiz", "presentation": "drill",
                "sequence": "normal", "pool_count": None,
                "time_limit": None, "tries": 3, "repeat_seconds": 40,
                "questions": [choice()]}
        self.assertEqual(models.validate_test(test), [])

    def test_bad_test_fails_every_rule(self):
        test = {"title": "", "presentation": "nope", "sequence": "nope",
                "pool_count": 0, "time_limit": -1, "tries": 0,
                "repeat_seconds": 0, "questions": []}
        errors = models.validate_test(test)
        self.assertGreaterEqual(len(errors), 7)

    def test_question_rules(self):
        bad_choice = {"type": "choice_number", "weight": 1,
                      "choices": ["only"], "correct_index": 5}
        self.assertTrue(models.validate_question(bad_choice, 1))
        bad_fill = {"type": "fill_blank", "weight": 1, "accepted": []}
        self.assertTrue(models.validate_question(bad_fill, 2))
        bad_tf = {"type": "true_false", "weight": 1}
        self.assertTrue(models.validate_question(bad_tf, 3))
        bad_match = {"type": "matching_letter", "weight": 1,
                     "prompts": ["a"], "match_choices": ["b"],
                     "correct_map": [4]}
        self.assertTrue(models.validate_question(bad_match, 4))
        good_tf = {"type": "true_false", "weight": 2, "text": "Sky?",
                   "correct_bool": False}
        self.assertEqual(models.validate_question(good_tf, 5), [])


class OrderTest(unittest.TestCase):
    def test_normal_keeps_order(self):
        test = {"sequence": "normal", "questions": [{}, {}, {}]}
        self.assertEqual(models.order_questions(test, random.Random(1)),
                         [0, 1, 2])

    def test_random_limits_pool(self):
        test = {"sequence": "random", "pool_count": 2,
                "questions": [{}, {}, {}]}
        order = models.order_questions(test, random.Random(1))
        self.assertEqual(len(order), 2)
        self.assertEqual(sorted(order), sorted(set(order)))

    def test_weighted_moves_with_streaks(self):
        questions = [{"weight": 1}, {"weight": 2}, {"weight": 3}]
        rng = random.Random(5)
        # Two right answers raise the level toward harder questions.
        pos, level = models.pick_weighted(questions, {0}, [True, True],
                                          1, rng)
        self.assertEqual(level, 2)
        self.assertIn(pos, (1, 2))
        # Two wrong answers lower it.
        pos, level = models.pick_weighted(questions, {0}, [False, False],
                                          3, rng)
        self.assertEqual(level, 2)
        # Nothing left returns None.
        pos, _ = models.pick_weighted(questions, {0, 1, 2}, [], 1, rng)
        self.assertIsNone(pos)

    def test_starting_level_is_middle(self):
        self.assertEqual(models.starting_level([{"weight": 1},
                                                {"weight": 5},
                                                {"weight": 3}]), 3)


class ScoreTest(unittest.TestCase):
    def test_scores_use_weights_and_manual_marks(self):
        questions = [choice(),
                     {"type": "essay", "weight": 2},
                     {"type": "information", "weight": 9}]
        earned, possible, details = models.score_session(
            questions, {"0": 1, "1": "my essay"})
        self.assertEqual((earned, possible), (1, 3))
        self.assertEqual(details[1], (1, None))
        earned, _, _ = models.score_session(
            questions, {"0": 1, "1": "my essay"}, {"1": True})
        self.assertEqual(earned, 3)


if __name__ == "__main__":
    unittest.main()
