import unittest

from pydantic import ValidationError

from app.schemas import AnalysisResult, EvidencePoint, QuizItem


class EvidenceTests(unittest.TestCase):
    def test_accepts_five_references(self):
        ids = [f"P{i}" for i in range(1, 6)]
        self.assertEqual(EvidencePoint(text="A point", passage_ids=ids).passage_ids, ids)
        self.assertEqual(
            QuizItem(question="Question?", answer="Answer", passage_ids=ids).passage_ids,
            ids,
        )

    def test_requires_evidence(self):
        with self.assertRaises(ValidationError):
            EvidencePoint(text="A point", passage_ids=[])


class ResultCountTests(unittest.TestCase):
    def make_result(self, quiz_count, action_items=None):
        return AnalysisResult(
            summary_points=[EvidencePoint(text="Main point", passage_ids=["P1"])],
            action_items=action_items or [],
            quiz=[
                QuizItem(
                    question=f"Question {index}?",
                    answer="Answer",
                    passage_ids=["P1"],
                )
                for index in range(quiz_count)
            ],
            quiz_insufficient_reason=(
                "Not enough distinct supported topics." if quiz_count < 5 else None
            ),
            focus_status="not_requested",
            focus_sentence=None,
        )

    def test_quiz_allows_zero_through_five_items(self):
        for count in range(6):
            with self.subTest(count=count):
                self.assertEqual(len(self.make_result(count).quiz), count)

    def test_quiz_rejects_more_than_five_items(self):
        with self.assertRaises(ValidationError):
            self.make_result(6)

    def test_action_items_can_be_empty_or_present(self):
        self.assertEqual(self.make_result(5).action_items, [])
        item = EvidencePoint(text="Review the example", passage_ids=["P1"])
        self.assertEqual(self.make_result(5, [item]).action_items, [item])
