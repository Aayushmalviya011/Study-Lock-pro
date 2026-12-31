"""Checks the typed passage line by line. Pure logic with no GUI, so it is easy to test."""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from .config import PASSAGE_LINES

_NON_WORD_CHARS = re.compile(r"[^\w\s]")


@dataclass
class ChallengeResult:
    completed_lines: int
    total_lines: int
    passed: bool
    error: str = ""
    error_line: int | None = None  # 1-based line number of the first problem

    @property
    def remaining_lines(self) -> int:
        return self.total_lines - self.completed_lines


def _plain_words(text: str) -> list[str]:
    """Lowercase words with punctuation removed, used for comparing word content."""
    return _NON_WORD_CHARS.sub("", text).lower().split()


def _word_problems(expected: list[str], typed: list[str]) -> list[str]:
    problems = []
    matcher = SequenceMatcher(None, expected, typed, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        expected_part = " ".join(expected[i1:i2])
        found_part = " ".join(typed[j1:j2])
        if tag == "delete":
            problems.append(f"Missing word(s): {expected_part}")
        elif tag == "insert":
            problems.append(f"Extra word(s): {found_part}")
        else:
            problems.append(f"Incorrect word(s): expected '{expected_part}', found '{found_part}'")
    return problems


def check_line(expected: str, typed: str, strict: bool = True) -> str:
    """Return an empty string if the line is correct, otherwise the first problem found.

    Leading and trailing spaces are forgiven. Everything else must match exactly
    when strict is True. When strict is False, capital letters may differ.
    """
    typed = typed.strip()
    if not typed:
        return "This line is empty."
    if typed == expected:
        return ""
    if typed.casefold() == expected.casefold():
        if not strict:
            return ""
        return "Capitalisation is incorrect. Check the upper and lower case letters."

    expected_plain = _plain_words(expected)
    typed_plain = _plain_words(typed)
    if expected_plain == typed_plain:
        return "Punctuation is incorrect."

    problems = _word_problems(expected_plain, typed_plain)
    return "; ".join(problems) if problems else "Spelling is incorrect."


def evaluate(typed_text: str, strict: bool = True) -> ChallengeResult:
    """Check the whole typed passage. It passes only if all lines are exactly right, in order."""
    total = len(PASSAGE_LINES)

    if not typed_text or not typed_text.strip():
        return ChallengeResult(0, total, False, "Nothing was submitted. Type the passage line by line.", 1)

    typed_lines = typed_text.replace("\r\n", "\n").split("\n")
    while typed_lines and not typed_lines[-1].strip():
        typed_lines.pop()  # ignore blank lines at the end

    completed = 0
    for index, expected in enumerate(PASSAGE_LINES):
        typed = typed_lines[index] if index < len(typed_lines) else ""
        problem = check_line(expected, typed, strict)
        if problem:
            return ChallengeResult(completed, total, False, f"Line {index + 1}: {problem}", index + 1)
        completed += 1

    if len(typed_lines) > total:
        return ChallengeResult(
            completed, total, False,
            f"You typed more than {total} lines. Remove the extra text.", None,
        )

    return ChallengeResult(total, total, True)
