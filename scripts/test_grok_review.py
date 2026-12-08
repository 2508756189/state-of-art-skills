import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import grok_review


def completed_response(review: dict) -> dict:
    return {
        "id": "resp_test",
        "status": "completed",
        "output": [
            {
                "type": "message",
                "content": [{"type": "output_text", "text": json.dumps(review)}],
            }
        ],
    }


SAMPLE_REVIEW = {
    "riskLevel": "low",
    "riskReasons": ["Documentation only."],
    "externalNetwork": False,
    "commandExecution": False,
    "fileWrite": False,
    "licenseIssues": [],
    "attributionMissing": False,
    "summaryEn": "Shows how to call the Responses API.",
    "summaryZh": "说明如何调用 Responses API。",
    "useCases": ["Call Grok from code"],
    "capabilities": ["Structured JSON output"],
}


class GrokReviewTests(unittest.TestCase):
    def test_missing_api_key_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "skills" / "demo"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: demo\ndescription: Demo.\n---\n\n# Demo\n", encoding="utf-8")
            output = root / "market" / "grok-review"
            with mock.patch.dict(os.environ, {}, clear=True):
                code = grok_review.main(["--root", str(root), "--output", str(output)])
            self.assertEqual(code, 2)
            self.assertFalse(output.exists())

    def test_parses_output_array_and_writes_bilingual_report(self):
        seen = {}

        def fake_post(api_key, payload):
            seen["api_key"] = api_key
            seen["payload"] = payload
            return completed_response(SAMPLE_REVIEW)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "skills" / "demo"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(
                "---\nname: demo\ndescription: Demo skill.\nlicense: MIT\n---\n\n# Demo\n",
                encoding="utf-8",
            )
            (root / "market").mkdir()
            (root / "market" / "index.json").write_text(
                json.dumps({"skills": [{"id": "demo", "license": "MIT", "source": "https://example.invalid/demo"}]}),
                encoding="utf-8",
            )
            output = root / "out"
            with mock.patch.dict(os.environ, {"XAI_API_KEY": "test-key"}):
                code = grok_review.main(["--root", str(root), "--output", str(output), "--skill", "demo"], post=fake_post)
            self.assertEqual(code, 0)
            self.assertEqual(seen["api_key"], "test-key")
            self.assertEqual(seen["payload"]["model"], "grok-4.7")
            self.assertFalse(seen["payload"]["store"])
            self.assertEqual(seen["payload"]["text"]["format"]["type"], "json_schema")
            self.assertNotIn("test-key", json.dumps(seen["payload"]))
            report = json.loads((output / "demo.json").read_text(encoding="utf-8"))
            self.assertFalse(report["example"])
            self.assertEqual(report["source"], "xai-responses-api")
            self.assertEqual(report["responseId"], "resp_test")
            self.assertEqual(report["review"]["summaryZh"], SAMPLE_REVIEW["summaryZh"])
            self.assertEqual(report["review"]["summaryEn"], SAMPLE_REVIEW["summaryEn"])
            self.assertIn("xAI Responses API", (output / "SUMMARY.md").read_text(encoding="utf-8"))
            self.assertFalse((output / "EXAMPLE.json").exists())

    def test_accepts_sdk_output_text_field(self):
        text = grok_review.extract_output_text({"status": "completed", "output_text": json.dumps(SAMPLE_REVIEW)})
        parsed = grok_review.parse_review(text)
        self.assertEqual(parsed["riskLevel"], "low")

    def test_rejects_incomplete_and_non_json(self):
        with self.assertRaises(grok_review.ReviewError):
            grok_review.extract_output_text({"status": "incomplete", "output": []})
        with self.assertRaises(grok_review.ReviewError):
            grok_review.parse_review("not-json")
        bad = dict(SAMPLE_REVIEW)
        bad["riskLevel"] = "severe"
        with self.assertRaises(grok_review.ReviewError):
            grok_review.parse_review(json.dumps(bad))

    def test_http_error_does_not_write_report(self):
        def fake_post(api_key, payload):
            raise grok_review.ReviewError("xAI API HTTP 401: unauthorized")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "skills" / "demo"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: demo\ndescription: Demo.\n---\n\n# Demo\n", encoding="utf-8")
            output = root / "out"
            with mock.patch.dict(os.environ, {"XAI_API_KEY": "test-key"}):
                code = grok_review.main(["--root", str(root), "--output", str(output)], post=fake_post)
            self.assertEqual(code, 1)
            self.assertFalse((output / "demo.json").exists())
            self.assertFalse((output / "SUMMARY.md").exists())

    def test_example_file_is_labeled(self):
        example = json.loads(
            (Path(__file__).parents[1] / "market" / "grok-review" / "EXAMPLE.json").read_text(encoding="utf-8")
        )
        self.assertTrue(example["example"])
        self.assertNotEqual(example.get("source"), "xai-responses-api")
        self.assertIn("not", example["notice"].lower())


if __name__ == "__main__":
    unittest.main()
