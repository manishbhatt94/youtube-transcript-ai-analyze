import unittest

from pydantic import ValidationError

from app.schemas import EvidencePoint, QuizItem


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
