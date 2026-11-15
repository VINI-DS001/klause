"""Terminal user interface for Klause using prompt_toolkit."""

from prompt_toolkit.application import Application
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout.containers import HSplit, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.layout import Layout

from klause.buffer import BufferError, EditorBuffer


class KlauseEditor:
    """Main TUI editor controller."""

    def __init__(self, editor_buffer: EditorBuffer) -> None:
        self.editor_buffer = editor_buffer
        self.status_message: str = "Ctrl+S: Save | Ctrl+Q: Quit"

        self.pt_buffer = Buffer(
            on_text_changed=self._on_text_changed,
        )
        # Populate initial text without marking it as an unsaved edit
        self.pt_buffer.text = self.editor_buffer.content

        self.layout = self._build_layout()
        self.key_bindings = self._build_key_bindings()
        self.app = Application(
            layout=self.layout,
            key_bindings=self.key_bindings,
            full_screen=True,
        )

    def _on_text_changed(self, buf: Buffer) -> None:
        """Synchronize UI text changes back into EditorBuffer."""
        self.editor_buffer.content = buf.text

    def _get_header_text(self) -> str:
        """Render the top title bar."""
        mod_indicator = " [Modified]" if self.editor_buffer.is_modified else ""
        return f" Klause — {self.editor_buffer.display_name}{mod_indicator}"

    def _get_footer_text(self) -> str:
        """Render the bottom status and feedback bar."""
        doc = self.pt_buffer.document
        line = doc.cursor_position_row + 1
        col = doc.cursor_position_col + 1
        return f" {self.status_message}   |   Ln {line}, Col {col}"

    def _build_layout(self) -> Layout:
        """Construct the full-screen terminal layout."""
        header = Window(
            content=FormattedTextControl(self._get_header_text),
            height=1,
            style="reverse",
        )
        editor_area = Window(
            content=BufferControl(buffer=self.pt_buffer),
        )
        footer = Window(
            content=FormattedTextControl(self._get_footer_text),
            height=1,
            style="reverse",
        )

        root_container = HSplit([header, editor_area, footer])
        return Layout(root_container, focused_element=editor_area)

    def _build_key_bindings(self) -> KeyBindings:
        """Configure basic editor keyboard shortcuts."""
        kb = KeyBindings()

        @kb.add("c-s")
        def _save_file(event) -> None:
            try:
                self.editor_buffer.save()
                self.status_message = f"Saved '{self.editor_buffer.display_name}'"
            except BufferError as exc:
                self.status_message = f"Error: {exc}"

        @kb.add("c-q")
        def _quit_editor(event) -> None:
            event.app.exit()

        return kb

    def run(self) -> None:
        """Start the interactive terminal application."""
        self.app.run()