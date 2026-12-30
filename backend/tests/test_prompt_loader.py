import unittest
from pathlib import Path
from unittest.mock import patch

from app.prompts.loader import (
    PROMPTS_DIR,
    PromptConfigurationError,
    assemble_analysis_prompt,
    load_prompt,
)


class PromptLoaderTests(unittest.TestCase):
    def test_versions_compose_in_expected_order(self):
        base = load_prompt("analysis.txt")
        examples = load_prompt("v3_examples.txt")
        review = load_prompt("v4_review.txt")
        focus = load_prompt("focus.txt")

        self.assertEqual(assemble_analysis_prompt("v2"), base + focus)
        self.assertEqual(assemble_analysis_prompt("v3"), base + examples + focus)
        self.assertEqual(assemble_analysis_prompt("v4"), base + examples + review + focus)

    def test_v2_excludes_experiment_instructions(self):
        prompt = assemble_analysis_prompt("v2")
        self.assertNotIn("Example of evidence use", prompt)
        self.assertNotIn("First identify the central ideas", prompt)

    def test_missing_prompt_file_names_the_file(self):
        with patch("app.prompts.loader.PROMPTS_DIR", Path("missing-prompts")):
            with self.assertRaisesRegex(PromptConfigurationError, "missing-prompts"):
                load_prompt("focus.txt")

    def test_unknown_version_is_rejected(self):
        with self.assertRaisesRegex(PromptConfigurationError, "Unsupported prompt version"):
            assemble_analysis_prompt("v5")
