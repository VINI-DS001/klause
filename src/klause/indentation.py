"""Context-aware Python auto-indentation logic for Klause."""

import ast
import io
import tokenize
from dataclasses import dataclass

BLOCK_START_KEYWORDS: frozenset[str] = frozenset(
    {
        "if",
        "elif",
        "else",
        "for",
        "while",
        "def",
        "class",
        "try",
        "except",
        "finally",
        "with",
        "match",
        "case",
    }
)

DEDENT_AFTER_KEYWORDS: frozenset[str] = frozenset(
    {
        "return",
        "pass",
        "break",
        "continue",
        "raise",
    }
)


@dataclass(frozen=True)
class IndentConfig:
    """Indentation style settings."""

    use_spaces: bool = True
    tab_width: int = 4

    @property
    def unit(self) -> str:
        """Return a single level of indentation."""
        return " " * self.tab_width if self.use_spaces else "\t"


def get_line_indent(line: str) -> str:
    """Extract the leading whitespace from a line."""
    return line[: len(line) - len(line.lstrip(" \t"))]


def _dedent_once(indent: str, config: IndentConfig) -> str:
    """Remove one level of indentation from the given leading whitespace."""
    if not indent:
        return ""
    if not config.use_spaces and indent.endswith("\t"):
        return indent[:-1]
    if indent.endswith(config.unit):
        return indent[: -len(config.unit)]
    # Fallback for mixed or partial spaces
    stripped = indent.rstrip(" ")
    removed_spaces = len(indent) - len(stripped)
    if removed_spaces > 0:
        keep = max(0, removed_spaces - config.tab_width)
        return stripped + (" " * keep)
    return indent[:-1]


def _analyze_line_tokens(line: str) -> tuple[list[tokenize.TokenInfo], int]:
    """Tokenize a single line to inspect syntactic tokens and unclosed brackets."""
    tokens: list[tokenize.TokenInfo] = []
    bracket_depth = 0
    reader = io.StringIO(line).readline

    try:
        for tok in tokenize.generate_tokens(reader):
            if tok.type in (
                tokenize.ENCODING,
                tokenize.NL,
                tokenize.NEWLINE,
                tokenize.ENDMARKER,
                tokenize.COMMENT,
                tokenize.INDENT,
                tokenize.DEDENT,
            ):
                continue
            tokens.append(tok)
            if tok.type == tokenize.OP:
                if tok.string in ("(", "[", "{"):
                    bracket_depth += 1
                elif tok.string in (")", "]", "}"):
                    bracket_depth -= 1
    except (tokenize.TokenError, IndentationError):
        # Incomplete multi-line constructs or unterminated strings are expected while typing
        pass

    return tokens, bracket_depth


def has_enclosing_control_scope(code_prefix: str) -> bool:
    """Use AST inspection on valid prefix statements to check if code is inside a block."""
    lines = code_prefix.splitlines()
    while lines:
        candidate = "\n".join(lines) + "\n    pass\n"
        try:
            tree = ast.parse(candidate)
            for node in ast.walk(tree):
                if isinstance(
                    node,
                    (
                        ast.FunctionDef,
                        ast.AsyncFunctionDef,
                        ast.ClassDef,
                        ast.If,
                        ast.For,
                        ast.AsyncFor,
                        ast.While,
                        ast.With,
                        ast.AsyncWith,
                        ast.Try,
                    ),
                ):
                    return True
            return False
        except SyntaxError:
            lines.pop()
    return False


def compute_newline_indentation(
    text_before_cursor: str,
    text_after_cursor: str = "",
    config: IndentConfig | None = None,
    is_python: bool = True,
) -> tuple[str, str]:
    """Compute the indentation to insert when pressing Enter.

    Returns a tuple of (primary_indent, trailing_indent):
    - primary_indent: inserted immediately after the newline where the cursor lands.
    - trailing_indent: non-empty only when splitting an empty bracket/brace pair across lines,
      placing the closing bracket properly aligned below.
    """
    cfg = config or IndentConfig()
    lines = text_before_cursor.split("\n")
    current_line = lines[-1] if lines else ""
    base_indent = get_line_indent(current_line)

    if not is_python:
        return base_indent, ""

    # Check if Enter is pressed directly between an opening and closing bracket: e.g. `func(|)` or `{\n}`
    prev_non_space = current_line.rstrip()[-1:] if current_line.rstrip() else ""
    next_non_space = text_after_cursor.lstrip()[:1] if text_after_cursor.lstrip() else ""
    if (prev_non_space, next_non_space) in {("(", ")"), ("[", "]"), ("{", "}")}:
        return base_indent + cfg.unit, base_indent

    tokens, bracket_depth = _analyze_line_tokens(current_line)

    # Blank or comment-only line preserves current indentation
    if not tokens:
        return base_indent, ""

    first_tok = tokens[0]
    last_tok = tokens[-1]

    # Skip leading 'async' keyword when checking block headers (async def, async for, async with)
    effective_first = (
        tokens[1]
        if first_tok.type == tokenize.NAME and first_tok.string == "async" and len(tokens) > 1
        else first_tok
    )

    # 1. Line starts a Python compound statement and ends with a syntactic colon ':'
    if (
        effective_first.type == tokenize.NAME
        and effective_first.string in BLOCK_START_KEYWORDS
        and last_tok.type == tokenize.OP
        and last_tok.string == ":"
    ):
        return base_indent + cfg.unit, ""

    # 2. Line leaves an unclosed (, [, or { open for multiline continuation
    if bracket_depth > 0:
        return base_indent + cfg.unit, ""

    # 3. Line ends a block via return, pass, break, continue, or raise
    if (
        base_indent
        and first_tok.type == tokenize.NAME
        and first_tok.string in DEDENT_AFTER_KEYWORDS
    ):
        return _dedent_once(base_indent, cfg), ""

    return base_indent, ""

def compute_backspace_dedent(
    text_before_cursor: str,
    config: IndentConfig | None = None,
) -> int:
    """Return number of leading whitespace characters to delete when backspacing indentation.

    If the cursor is positioned within leading whitespace of the current line,
    returns the count needed to step back one indentation level. Returns 0 otherwise.
    """
    cfg = config or IndentConfig()
    current_line_before = text_before_cursor.split("\n")[-1]

    if not current_line_before or current_line_before.strip(" \t"):
        return 0

    if not cfg.use_spaces and current_line_before.endswith("\t"):
        return 1

    remainder = len(current_line_before) % cfg.tab_width
    return remainder if remainder > 0 else cfg.tab_width