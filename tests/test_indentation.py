"""Unit tests for context-aware Python auto-indentation."""

import pytest

from klause.indentation import (
    IndentConfig, 
    compute_newline_indentation,
    compute_backspace_dedent
)


@pytest.mark.parametrize(
    "header",
    [
        "if condition:",
        "elif other_condition:",
        "else:",
        "for item in items:",
        "while running:",
        "def authenticate(user):",
        "async def fetch_data():",
        "class UserSession:",
        "try:",
        "except ValueError:",
        "finally:",
        "with open('file.py') as f:",
    ],
)
def test_indent_after_python_block_headers(header: str) -> None:
    indent, trailing = compute_newline_indentation(header)

    assert indent == "    "
    assert trailing == ""


def test_preserves_nested_indentation() -> None:
    code = "def outer():\n    if True:"
    indent, _ = compute_newline_indentation(code)

    assert indent == "        "


def test_ignores_colon_inside_comment_or_string() -> None:
    comment_code = "x = 1  # note:"
    assert compute_newline_indentation(comment_code) == ("", "")

    string_code = 'label = "status:"'
    assert compute_newline_indentation(string_code) == ("", "")


@pytest.mark.parametrize("keyword", ["return True", "pass", "break", "continue", "raise ValueError()"])
def test_dedent_after_block_exit_statements(keyword: str) -> None:
    code = f"def check():\n    {keyword}"
    indent, _ = compute_newline_indentation(code)

    assert indent == ""


def test_multiline_bracket_split_indentation() -> None:
    indent, trailing = compute_newline_indentation("items = [", "]")

    assert indent == "    "
    assert trailing == ""


def test_tab_configuration_support() -> None:
    cfg = IndentConfig(use_spaces=False, tab_width=4)
    indent, _ = compute_newline_indentation("if ready:", config=cfg)

    assert indent == "\t"

def test_backspace_dedent_removes_full_indent_level() -> None:
    assert compute_backspace_dedent("def f():\n    ") == 4
    assert compute_backspace_dedent("def f():\n        ") == 4
    assert compute_backspace_dedent("def f():\n      ") == 2
    assert compute_backspace_dedent("def f():\n    x = 1") == 0

def test_plain_text_preserves_existing_indent_without_python_rules() -> None:
    assert compute_newline_indentation("if example:", is_python=False) == ("", "")
    assert compute_newline_indentation("  for item:", is_python=False) == ("  ", "")