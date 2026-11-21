"""Automatic delimiter pairing logic for Klause."""

from dataclasses import dataclass

OPEN_TO_CLOSE: dict[str, str] = {
    "(": ")",
    "[": "]",
    "{": "}",
    '"': '"',
    "'": "'",
}

CLOSING_CHARS: set[str] = {")", "]", "}"}
QUOTE_CHARS: set[str] = {'"', "'"}


@dataclass(frozen=True)
class PairEditAction:
    """Represents the result of evaluating a character or backspace against auto-pair rules."""

    text_to_insert: str = ""
    cursor_offset: int = 0
    delete_before: int = 0
    delete_after: int = 0
    handled: bool = False


def evaluate_char_input(
    char: str,
    text_before_cursor: str,
    text_after_cursor: str,
) -> PairEditAction:
    """Determine how a typed character should be inserted or skipped."""
    next_char = text_after_cursor[0] if text_after_cursor else ""
    prev_char = text_before_cursor[-1] if text_before_cursor else ""

    # 1. Handle quotes (' and ")
    if char in QUOTE_CHARS:
        # Skip over existing matching closing quote
        if next_char == char and prev_char != "\\":
            return PairEditAction(cursor_offset=1, handled=True)

        # Do not auto-pair escaped quotes or quotes attached right after a word/another quote
        if prev_char == "\\" or prev_char.isalnum() or prev_char == char:
            return PairEditAction(handled=False)

        # Do not auto-pair if immediately followed by an alphanumeric character
        if next_char.isalnum():
            return PairEditAction(handled=False)

        return PairEditAction(
            text_to_insert=f"{char}{char}",
            cursor_offset=-1,
            handled=True,
        )

    # 2. Handle explicit closing brackets: ), ], }
    if char in CLOSING_CHARS:
        if next_char == char:
            return PairEditAction(cursor_offset=1, handled=True)
        return PairEditAction(handled=False)

    # 3. Handle opening brackets: (, [, {
    if char in OPEN_TO_CLOSE:
        # Avoid auto-closing if directly followed by an identifier character
        if next_char.isalnum() or next_char == "_":
            return PairEditAction(handled=False)

        closing = OPEN_TO_CLOSE[char]
        return PairEditAction(
            text_to_insert=f"{char}{closing}",
            cursor_offset=-1,
            handled=True,
        )

    return PairEditAction(handled=False)


def evaluate_backspace(
    text_before_cursor: str,
    text_after_cursor: str,
) -> PairEditAction:
    """Delete both delimiters simultaneously when backspacing inside an empty pair."""
    if not text_before_cursor or not text_after_cursor:
        return PairEditAction(handled=False)

    prev_char = text_before_cursor[-1]
    next_char = text_after_cursor[0]

    if OPEN_TO_CLOSE.get(prev_char) == next_char:
        return PairEditAction(
            delete_before=1,
            delete_after=1,
            handled=True,
        )

    return PairEditAction(handled=False)