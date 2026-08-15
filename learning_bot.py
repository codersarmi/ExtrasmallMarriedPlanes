#!/usr/bin/env python3
"""My Learning Bot: a small, dependency-free study companion.

Examples:
    python learning_bot.py
    python learning_bot.py list
    python learning_bot.py study python
    python learning_bot.py quiz python --questions 5
    python learning_bot.py progress
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_LESSONS_FILE = BASE_DIR / "lessons.json"
DEFAULT_PROGRESS_FILE = BASE_DIR / ".learning_progress.json"


@dataclass(frozen=True)
class Lesson:
    topic: str
    title: str
    summary: str
    cards: tuple[dict[str, Any], ...]
    questions: tuple[dict[str, Any], ...]


class LearningBot:
    """Loads lessons, runs study sessions, and persists progress locally."""

    def __init__(
        self,
        lessons_file: Path = DEFAULT_LESSONS_FILE,
        progress_file: Path = DEFAULT_PROGRESS_FILE,
    ) -> None:
        self.lessons_file = Path(lessons_file)
        self.progress_file = Path(progress_file)
        self.lessons = self._load_lessons()
        self.progress = self._load_progress()

    def _load_lessons(self) -> dict[str, Lesson]:
        try:
            raw = json.loads(self.lessons_file.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise RuntimeError(f"Lessons file not found: {self.lessons_file}") from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Lessons file is not valid JSON: {exc}") from exc

        lessons: dict[str, Lesson] = {}
        for item in raw.get("lessons", []):
            topic = str(item["topic"]).strip().lower()
            if not topic:
                continue
            lessons[topic] = Lesson(
                topic=topic,
                title=str(item["title"]),
                summary=str(item["summary"]),
                cards=tuple(item.get("cards", [])),
                questions=tuple(item.get("questions", [])),
            )
        return lessons

    def _load_progress(self) -> dict[str, Any]:
        if not self.progress_file.exists():
            return {"topics": {}, "total_answered": 0, "total_correct": 0}
        try:
            progress = json.loads(self.progress_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {"topics": {}, "total_answered": 0, "total_correct": 0}
        progress.setdefault("topics", {})
        progress.setdefault("total_answered", 0)
        progress.setdefault("total_correct", 0)
        return progress

    def _save_progress(self) -> None:
        self.progress_file.parent.mkdir(parents=True, exist_ok=True)
        self.progress_file.write_text(
            json.dumps(self.progress, indent=2) + "\n", encoding="utf-8"
        )

    def get_lesson(self, topic: str) -> Lesson:
        normalized = topic.strip().lower()
        if normalized not in self.lessons:
            available = ", ".join(sorted(self.lessons)) or "none"
            raise ValueError(f"Unknown topic '{topic}'. Available topics: {available}")
        return self.lessons[normalized]

    def list_topics(self) -> list[Lesson]:
        return [self.lessons[key] for key in sorted(self.lessons)]

    def study(self, topic: str, output: Any = print, pause: Any = input) -> None:
        lesson = self.get_lesson(topic)
        output(f"\n{lesson.title}")
        output(lesson.summary)
        output("\nFlashcards:")
        for index, card in enumerate(lesson.cards, start=1):
            output(f"\n{index}. {card['front']}")
            pause("   Press Enter to reveal the answer...")
            output(f"   Answer: {card['back']}")
        output("\nStudy session complete.")

    def quiz(
        self,
        topic: str,
        question_count: int = 5,
        output: Any = print,
        ask: Any = input,
        rng: random.Random | None = None,
    ) -> tuple[int, int]:
        lesson = self.get_lesson(topic)
        if not lesson.questions:
            output("This topic does not have any quiz questions yet.")
            return 0, 0
        if question_count < 1:
            raise ValueError("Question count must be at least 1.")

        randomizer = rng or random
        questions = list(lesson.questions)
        randomizer.shuffle(questions)
        questions = questions[: min(question_count, len(questions))]
        correct = 0

        output(f"\nQuiz: {lesson.title}")
        for number, question in enumerate(questions, start=1):
            output(f"\n{number}. {question['prompt']}")
            options = question.get("options", [])
            for option_number, option in enumerate(options, start=1):
                output(f"   {option_number}) {option}")

            answer = ask("Your answer (number): ").strip()
            try:
                selected = int(answer)
            except ValueError:
                selected = 0
            if selected == int(question["answer"]):
                output("Correct!")
                correct += 1
            else:
                correct_answer = options[int(question["answer"]) - 1]
                output(f"Not quite. The correct answer is {question['answer']}) {correct_answer}")

        answered = len(questions)
        topic_progress = self.progress["topics"].setdefault(
            lesson.topic, {"answered": 0, "correct": 0}
        )
        topic_progress["answered"] += answered
        topic_progress["correct"] += correct
        self.progress["total_answered"] += answered
        self.progress["total_correct"] += correct
        self._save_progress()

        percentage = round(correct / answered * 100) if answered else 0
        output(f"\nScore: {correct}/{answered} ({percentage}%)")
        return correct, answered

    def progress_report(self, output: Any = print) -> None:
        answered = self.progress["total_answered"]
        correct = self.progress["total_correct"]
        percentage = round(correct / answered * 100) if answered else 0
        output("\nProgress")
        output("--------")
        output(f"Overall: {correct}/{answered} correct ({percentage}%)")
        if not self.progress["topics"]:
            output("No quiz attempts yet. Choose a topic and start a quiz!")
            return
        for topic, stats in sorted(self.progress["topics"].items()):
            topic_answered = stats.get("answered", 0)
            topic_correct = stats.get("correct", 0)
            topic_percentage = (
                round(topic_correct / topic_answered * 100)
                if topic_answered
                else 0
            )
            output(
                f"- {topic}: {topic_correct}/{topic_answered} "
                f"correct ({topic_percentage}%)"
            )

    def interactive(self, input_fn: Any = input, output: Any = print) -> None:
        output("My Learning Bot")
        output("Type 'help' for commands, or 'quit' to exit.")
        while True:
            try:
                command = input_fn("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                output("\nGoodbye!")
                return
            if not command:
                continue
            parts = command.split()
            action = parts[0].lower()
            try:
                if action in {"quit", "exit"}:
                    output("Keep learning. Goodbye!")
                    return
                if action == "help":
                    self._print_help(output)
                elif action == "list":
                    self._print_topics(output)
                elif action == "study" and len(parts) >= 2:
                    self.study(" ".join(parts[1:]), output=output, pause=input_fn)
                elif action == "quiz" and len(parts) >= 2:
                    self.quiz(" ".join(parts[1:]), output=output, ask=input_fn)
                elif action == "progress":
                    self.progress_report(output)
                else:
                    output("I didn't understand that. Type 'help' to see commands.")
            except ValueError as exc:
                output(f"Error: {exc}")

    def _print_topics(self, output: Any = print) -> None:
        output("\nAvailable topics:")
        for lesson in self.list_topics():
            output(f"- {lesson.topic}: {lesson.title}")

    @staticmethod
    def _print_help(output: Any = print) -> None:
        output(
            "\nCommands:\n"
            "  list                 Show available topics\n"
            "  study <topic>        Review flashcards\n"
            "  quiz <topic>         Take a quiz\n"
            "  progress             Show saved quiz progress\n"
            "  help                 Show this help\n"
            "  quit                 Exit the bot"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A friendly command-line learning bot.")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("list", help="list available topics")
    study_parser = subparsers.add_parser("study", help="review flashcards")
    study_parser.add_argument("topic", help="topic to study")
    quiz_parser = subparsers.add_parser("quiz", help="take a quiz")
    quiz_parser.add_argument("topic", help="topic to quiz")
    quiz_parser.add_argument("-n", "--questions", type=int, default=5)
    subparsers.add_parser("progress", help="show saved progress")
    subparsers.add_parser("interactive", help="start the interactive bot")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        bot = LearningBot()
        if args.command == "list":
            bot._print_topics()
        elif args.command == "study":
            bot.study(args.topic)
        elif args.command == "quiz":
            bot.quiz(args.topic, question_count=args.questions)
        elif args.command == "progress":
            bot.progress_report()
        else:
            bot.interactive()
    except (RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())