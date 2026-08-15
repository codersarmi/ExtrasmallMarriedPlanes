import json
import tempfile
import unittest
from pathlib import Path

from learning_bot import LearningBot


class LearningBotTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.progress_file = Path(self.temp_dir.name) / "progress.json"
        self.bot = LearningBot(progress_file=self.progress_file)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_lists_sample_topics(self) -> None:
        self.assertEqual(
            [lesson.topic for lesson in self.bot.list_topics()],
            ["python", "study-skills"],
        )

    def test_quiz_records_progress(self) -> None:
        answers = iter(["2", "3"])
        output: list[str] = []

        score = self.bot.quiz(
            "python",
            question_count=2,
            output=output.append,
            ask=lambda _: next(answers),
            rng=FixedRandomizer(),
        )

        self.assertEqual(score, (2, 2))
        self.assertEqual(self.bot.progress["total_answered"], 2)
        self.assertEqual(self.bot.progress["total_correct"], 2)
        saved = json.loads(self.progress_file.read_text(encoding="utf-8"))
        self.assertEqual(saved["topics"]["python"]["correct"], 2)

    def test_unknown_topic_has_actionable_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "Available topics"):
            self.bot.get_lesson("math")


class FixedRandomizer:
    """Keep quiz order stable without making production randomness predictable."""

    @staticmethod
    def shuffle(items: list[dict]) -> None:
        return None


if __name__ == "__main__":
    unittest.main()