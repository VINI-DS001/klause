"""File and text state management for Klause."""

from pathlib import Path


class BufferError(Exception):
    """Raised when a file operation in the editor buffer fails."""


class EditorBuffer:
    """Manages file loading, saving, and modification state independently of the UI."""

    def __init__(self, file_path: str | Path | None = None) -> None:
        self.file_path: Path | None = Path(file_path) if file_path else None
        self._saved_content: str = ""
        self._content: str = ""
        self.is_new_file: bool = False

        if self.file_path is not None:
            self.load()

    @property
    def content(self) -> str:
        """Return the current text content of the buffer."""
        return self._content

    @content.setter
    def content(self, value: str) -> None:
        """Update the current text content of the buffer."""
        self._content = value

    @property
    def is_modified(self) -> bool:
        """Return True if the current content differs from the last saved state."""
        return self._content != self._saved_content

    @property
    def display_name(self) -> str:
        """Return the filename for display, or '[Untitled]' if no path is set."""
        return self.file_path.name if self.file_path else "[Untitled]"

    def load(self) -> None:
        """Load file content from disk, or initialize a new buffer if the file does not exist."""
        if self.file_path is None:
            return

        if not self.file_path.exists():
            self._saved_content = ""
            self._content = ""
            self.is_new_file = True
            return

        if self.file_path.is_dir():
            raise BufferError(f"Cannot open '{self.file_path}': Is a directory.")

        try:
            text = self.file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise BufferError(
                f"Cannot open '{self.file_path}': File is not valid UTF-8 text."
            ) from exc
        except OSError as exc:
            raise BufferError(
                f"Failed to read '{self.file_path}': {exc.strerror or exc}"
            ) from exc

        self._saved_content = text
        self._content = text
        self.is_new_file = False

    def save(self, target_path: str | Path | None = None) -> None:
        """Write current buffer content to disk."""
        if target_path is not None:
            self.file_path = Path(target_path)

        if self.file_path is None:
            raise BufferError("No file path specified for saving.")

        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            self.file_path.write_text(self._content, encoding="utf-8")
        except OSError as exc:
            raise BufferError(
                f"Failed to save '{self.file_path}': {exc.strerror or exc}"
            ) from exc

        self._saved_content = self._content
        self.is_new_file = False