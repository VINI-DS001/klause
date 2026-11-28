"""Tests for loading configuration, syntax detection, and editor integration."""

from pathlib import Path

from klause.buffer import EditorBuffer
from klause.config import EditorConfig, load_config
from klause.editor import KlauseEditor
from klause.syntax import build_lexer, detect_language


def test_load_default_config_when_missing(tmp_path: Path) -> None:
    cfg = load_config(tmp_path / "nonexistent.toml")
    assert cfg == EditorConfig()
    assert cfg.use_spaces is True
    assert cfg.tab_width == 4
    assert cfg.show_line_numbers is True


def test_load_custom_toml_config(tmp_path: Path) -> None:
    config_file = tmp_path / "config.toml"
    config_file.write_text(
        '[editor]\nuse_spaces = false\ntab_width = 2\nshow_line_numbers = false\nsyntax_theme = "dracula"\n',
        encoding="utf-8",
    )

    cfg = load_config(config_file)
    assert cfg.use_spaces is False
    assert cfg.tab_width == 2
    assert cfg.show_line_numbers is False
    assert cfg.syntax_theme == "dracula"


def test_language_and_lexer_detection() -> None:
    assert detect_language(Path("app.py")) == "Python"
    assert detect_language(None) == "Python"
    assert detect_language(Path("notes.txt")) == "Plain Text"

    assert build_lexer(Path("app.py")) is not None
    assert build_lexer(Path("notes.txt")) is None


def test_editor_controller_initializes_with_buffer_and_config(tmp_path: Path) -> None:
    script = tmp_path / "sample.py"
    script.write_text("def greet():\n    return 'hi'\n", encoding="utf-8")

    buf = EditorBuffer(script)
    editor = KlauseEditor(buf, config=EditorConfig())

    assert editor.pt_buffer.text == "def greet():\n    return 'hi'\n"
    assert editor.editor_buffer.is_modified is False