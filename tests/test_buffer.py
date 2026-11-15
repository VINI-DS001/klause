"""Tests for EditorBuffer."""

from pathlib import Path
import pytest

from klause.buffer import BufferError, EditorBuffer


def test_open_existing_file(tmp_path: Path) -> None:
    sample = tmp_path / "hello.py"
    sample.write_text("print('hello')\n", encoding="utf-8")

    buf = EditorBuffer(sample)

    assert buf.content == "print('hello')\n"
    assert buf.is_modified is False
    assert buf.is_new_file is False
    assert buf.display_name == "hello.py"


def test_open_nonexistent_file_marks_new(tmp_path: Path) -> None:
    target = tmp_path / "new_script.py"

    buf = EditorBuffer(target)

    assert buf.content == ""
    assert buf.is_modified is False
    assert buf.is_new_file is True


def test_modification_and_save_workflow(tmp_path: Path) -> None:
    target = tmp_path / "app.py"
    buf = EditorBuffer(target)

    buf.content = "x = 42\n"
    assert buf.is_modified is True

    buf.save()
    assert buf.is_modified is False
    assert buf.is_new_file is False
    assert target.read_text(encoding="utf-8") == "x = 42\n"


def test_open_directory_raises_buffer_error(tmp_path: Path) -> None:
    with pytest.raises(BufferError, match="Is a directory"):
        EditorBuffer(tmp_path)


def test_open_invalid_utf8_raises_buffer_error(tmp_path: Path) -> None:
    binary_file = tmp_path / "data.bin"
    binary_file.write_bytes(b"\xff\xfe\x00\x01")

    with pytest.raises(BufferError, match="not valid UTF-8"):
        EditorBuffer(binary_file)


def test_save_without_path_raises_buffer_error() -> None:
    buf = EditorBuffer()
    buf.content = "orphan text"

    with pytest.raises(BufferError, match="No file path"):
        buf.save()