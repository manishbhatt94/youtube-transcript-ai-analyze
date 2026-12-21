import unittest

from app.services.transcript import prepare_passages


class TranscriptTests(unittest.TestCase):
    def test_srt_joins_cues_and_keeps_time(self):
        passages = prepare_passages(
            "1\n00:00:01,000 --> 00:00:02,000\nHello\n\n"
            "2\n00:00:02,000 --> 00:00:04,000\nworld.\n",
            is_srt=True,
        )
        self.assertEqual(len(passages), 1)
        self.assertEqual(passages[0].text, "Hello world.")
        self.assertEqual(passages[0].start_seconds, 1)
        self.assertEqual(passages[0].end_seconds, 4)

    def test_untimed_text_has_no_invented_time(self):
        passage = prepare_passages("A sentence.\nAnother sentence.")[0]
        self.assertEqual(passage.id, "P1")
        self.assertIsNone(passage.start_seconds)

    def test_timed_text(self):
        passage = prepare_passages("[00:10] First.\n[00:20] Second.")[0]
        self.assertEqual(passage.start_seconds, 10)
        self.assertEqual(passage.end_seconds, 20)

    def test_timestamp_ranges(self):
        passage = prepare_passages(
            "00:00:00 - 00:01:21\nFirst.\n\n"
            "00:00:41 - 00:01:47\nSecond."
        )[0]
        self.assertEqual(passage.text, "First. Second.")
        self.assertEqual(passage.start_seconds, 0)
        self.assertEqual(passage.end_seconds, 107)


if __name__ == "__main__":
    unittest.main()
