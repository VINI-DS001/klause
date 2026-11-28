"""Syntax highlighting for python integration using pygments and prompt_toolkit"""

from pathlib import Path

from prompt_toolkit.lexers import Lexer, PygmentsLexer
from prompt_toolkit.styles import Style
from prompt_toolkit.styles.pygments import style_from_pygments_cls
from pygments.lexers.python import PythonLexer
from pygments.styles import get_style_by_name
from pygments.util import ClassNotFound

PYTHON_EXTENSIONS: frozenset[str] = frozenset({".py", ".pyw", ".pyi"})


def detect_language(file_path: Path | None) -> str:
    """Return the display language name for the status bar."""
    if file_path is None:
        return "Python"
    if file_path.suffix.lower() in PYTHON_EXTENSIONS or file_path.suffix == "":
        return "Python"
    return "Plain Text"


def build_lexer(file_path: Path | None) -> Lexer | None:
    """Return a Pygments-backed Python lexer when editing Python or untitled files."""
    if detect_language(file_path) == "Python":
        return PygmentsLexer(PythonLexer)
    return None


def build_editor_style(theme_name: str = "monokai") -> Style:
    """Build a prompt_toolkit Style combining a Pygments theme with Klause UI chrome."""
    try:
        pygments_style_cls = get_style_by_name(theme_name)
    except ClassNotFound:
        pygments_style_cls = get_style_by_name("monokai")

    base_style = style_from_pygments_cls(pygments_style_cls)
    ui_style = Style.from_dict(
        {
            "header": "bg:#1e1e2e #cdd6f4 bold",
            "status": "bg:#1e1e2e #cdd6f4",
            "status.file": "bg:#1e1e2e #89b4fa bold",
            "status.modified": "bg:#1e1e2e #f38ba8 bold",
            "status.saved": "bg:#1e1e2e #a6e3a1",
            "status.lang": "bg:#1e1e2e #f9e2af",
            "status.cursor": "bg:#1e1e2e #cba6f7",
            "status.msg": "bg:#1e1e2e #94e2d5 italic",
            "line-number": "#6c7086",
            "line-number.current": "#cdd6f4 bold",
        }
    )
    return Style([*base_style.style_rules, *ui_style.style_rules])