from studylock.challenge import check_line, evaluate
from studylock.config import PASSAGE_LINES

FULL = "\n".join(PASSAGE_LINES)


def test_exact_passage_passes():
    result = evaluate(FULL)
    assert result.passed
    assert result.completed_lines == 10
    assert result.remaining_lines == 0


def test_trailing_newline_is_allowed():
    assert evaluate(FULL + "\n").passed


def test_windows_line_endings_are_allowed():
    assert evaluate(FULL.replace("\n", "\r\n")).passed


def test_empty_submission_fails():
    result = evaluate("   ")
    assert not result.passed
    assert result.completed_lines == 0


def test_missing_last_line_fails():
    result = evaluate("\n".join(PASSAGE_LINES[:9]))
    assert not result.passed
    assert result.completed_lines == 9
    assert result.error_line == 10


def test_blank_line_in_middle_fails():
    lines = PASSAGE_LINES.copy()
    lines.insert(3, "")
    result = evaluate("\n".join(lines))
    assert not result.passed
    assert result.error_line == 4


def test_extra_word_detected():
    lines = PASSAGE_LINES.copy()
    lines[1] = "Every minute I waste takes me away from my goals now."
    result = evaluate("\n".join(lines))
    assert not result.passed
    assert result.error_line == 2
    assert "Extra word" in result.error


def test_missing_word_detected():
    lines = PASSAGE_LINES.copy()
    lines[0] = "I am responsible for own future."
    result = evaluate("\n".join(lines))
    assert not result.passed
    assert "Missing word" in result.error


def test_punctuation_detected():
    assert "Punctuation" in check_line(PASSAGE_LINES[0], "I am responsible for my own future")


def test_capitalisation_rejected_in_strict_mode():
    assert "Capitalisation" in check_line(PASSAGE_LINES[0], "i am responsible for my own future.")


def test_capitalisation_allowed_when_not_strict():
    assert check_line(PASSAGE_LINES[0], "i am responsible for my own future.", strict=False) == ""


def test_wrong_order_fails():
    lines = PASSAGE_LINES.copy()
    lines[0], lines[1] = lines[1], lines[0]
    result = evaluate("\n".join(lines))
    assert not result.passed
    assert result.error_line == 1


def test_extra_line_at_end_fails():
    result = evaluate(FULL + "\nOne more line.")
    assert not result.passed
