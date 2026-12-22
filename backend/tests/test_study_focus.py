"""Check request handling and final citation validation without calling OpenRouter."""

import io
import json
import unittest
from unittest.mock import patch

from fastapi import HTTPException, UploadFile

from app.main import analyze, topics
from app.schemas import AnalysisResult, Topic, TopicsResult
from app.services.llm import validate_analysis_citations
from app.services.transcript import prepare_passages


def upload():
    """Make a fresh uploaded file for each request."""
    return UploadFile(
        filename="video.txt", file=io.BytesIO(b"Time blocking helps focus.")
    )


class StudyFocusTests(unittest.IsolatedAsyncioTestCase):
    async def test_invalid_topic_rejected_before_model(self):
        """An invalid topic must produce a 400 without calling the model."""
        # A topic can contain only a name. The extra field makes this invalid.
        invalid_topics = '[{"name":"Time blocking","unexpected":true}]'
        with patch("app.main.generate_analysis") as generate:
            with self.assertRaises(HTTPException) as error:
                await analyze(upload(), "time blocking", invalid_topics)
            self.assertEqual(error.exception.status_code, 400)
            generate.assert_not_called()

    async def test_discovered_topics_are_sent_to_generation(self):
        """Topics returned by discovery should reach the generation function."""
        discovered = TopicsResult(topics=[Topic(name="Time blocking")])
        generated = AnalysisResult(
            summary_points=[
                {"text": "Time blocking helps focus.", "passage_ids": ["P1"]}
            ],
            action_items=[],
            quiz=[],
            quiz_insufficient_reason="Limited material.",
            focus_status="applied",
            focus_sentence="The materials emphasize time blocking.",
        )
        # Replace both model calls with prepared answers for this test.
        with (
            patch("app.main.discover_topics", return_value=(discovered, None)),
            patch(
                "app.main.generate_analysis", return_value=(generated, None)
            ) as generate,
        ):
            first_response = await topics(upload())
            await analyze(
                upload(), "time blocking", json.dumps(first_response["topics"])
            )

        # Inspect the three arguments passed to generate_analysis.
        passages, focus, received_topics = generate.call_args.args
        self.assertEqual([passage.id for passage in passages], ["P1"])
        self.assertEqual(focus, "time blocking")
        self.assertEqual(received_topics, [Topic(name="Time blocking")])

    def test_final_citation_must_exist_in_transcript(self):
        """A summary citing P99 must fail when the transcript contains only P1."""
        passages = prepare_passages("Time blocking helps focus.")
        generated = AnalysisResult(
            summary_points=[
                {"text": "Time blocking helps focus.", "passage_ids": ["P99"]}
            ],
            action_items=[],
            quiz=[],
            quiz_insufficient_reason="Limited material.",
            focus_status="not_requested",
            focus_sentence=None,
        )
        with self.assertRaisesRegex(ValueError, "Unknown passage reference"):
            validate_analysis_citations(generated, passages)
