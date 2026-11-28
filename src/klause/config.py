"""Configuration management"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from klause.indentation import IndentConfig

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "klause" / "config.toml"


@dataclass(frozen=True)
class EditorConfig:
    """User-configurable settings for Klause."""

    use_spaces: bool = True
    tab_width: int = 4
    show_line_numbers: bool = True
    syntax_theme: str = "monokai"

    def to_indent_config(self) -> IndentConfig:
        """Convert indentation settings into an IndentConfig instance."""
        return IndentConfig(
            use_spaces=self.use_spaces,
            tab_width=self.tab_width,
        )


def load_config(config_path: Path | None = None) -> EditorConfig:
    """Load editor settings from a TOML file, falling back to safe defaults."""
    path = config_path or DEFAULT_CONFIG_PATH
    if not path.is_file():
        return EditorConfig()

    try:
        raw_data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return EditorConfig()

    editor_section = raw_data.get("editor", {})
    if not isinstance(editor_section, dict):
        return EditorConfig()

    use_spaces = editor_section.get("use_spaces", True)
    tab_width = editor_section.get("tab_width", 4)
    show_line_numbers = editor_section.get("show_line_numbers", True)
    syntax_theme = editor_section.get("syntax_theme", "monokai")

    return EditorConfig(
        use_spaces=bool(use_spaces),
        tab_width=tab_width if isinstance(tab_width, int) and 1 <= tab_width <= 16 else 4,
        show_line_numbers=bool(show_line_numbers),
        syntax_theme=syntax_theme if isinstance(syntax_theme, str) else "monokai",
    )