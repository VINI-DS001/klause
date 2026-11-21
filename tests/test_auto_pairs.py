"""Unit tests for automatic delimiter closing and deletion."""

import pytest

from klause.auto_pairs import evaluate_backspace, evaluate_char_input


@pytest.mark.parametrize(
    ("opening", "expected_pair"),
    [
        ("(", "()"),
        ("[", "[]"),
        ("{", "{}"),
        ('"', '""'),
        ("'", "''"),
    ],
)
def test_auto_close_all_supported_delimiters(opening: str, expected_pair: str) -> None:
    action = evaluate_char_input(opening, "", "")

    assert action.handled is True
    assert action.text_to_insert == expected_pair
    assert action.cursor_offset == -1


@pytest.mark.parametrize("closing", [")", "]", "}", '"', "'"])
def test_skip_existing_closing_delimiter(closing: str) -> None:
    action = evaluate_char_input(closing, "x", closing)

    assert action.handled is True
    assert action.text_to_insert == ""
    assert action.cursor_offset == 1


@pytest.mark.parametrize(
    ("opening", "closing"),
    [
        ("(", ")"),
        ("[", "]"),
        ("{", "}"),
        ('"', '"'),
        ("'", "'"),
    ],
)
def test_backspace_deletes_empty_pair(opening: str, closing: str) -> None:
    action = evaluate_backspace(opening, closing)

    assert action.handled is True
    assert action.delete_before == 1
    assert action.delete_after == 1


def test_backspace_ignores_non_matching_pair() -> None:
    action = evaluate_backspace("(", "]")
    assert action.handled is False


def test_quote_not_auto_closed_after_word_or_escape() -> None:
    # Contraction like don't
    action_word = evaluate_char_input("'", "don", "")
    assert action_word.handled is False

    # Escaped quote like \"
    action_escaped = evaluate_char_input('"', 'text \\', "")
    assert action_escaped.handled is False


def test_bracket_not_auto_closed_before_identifier() -> None:
    action = evaluate_char_input("(", "", "variable")
    assert action.handled is False