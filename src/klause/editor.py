"""Terminal user interface (TUI) for Klause using prompt_toolkit."""

from prompt_toolkit.application import Application
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.filters import Condition
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout.containers import HSplit, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.layout import Layout

from klause.auto_pairs import (
    CLOSING_CHARS,
    OPEN_TO_CLOSE,
    evaluate_backspace,
    evaluate_char_input,
)
from klause.buffer import BufferError, EditorBuffer
from klause.indentation import (
    IndentConfig, 
    compute_newline_indentation,
    compute_backspace_dedent
)

PAIR_TRIGGER_CHARS = tuple(set(OPEN_TO_CLOSE.keys()) | CLOSING_CHARS)


class KlauseEditor:
    """Main TUI editor controller."""

    def __init__(
        self,
        editor_buffer: EditorBuffer,
        indent_config: IndentConfig | None = None,
    ) -> None:
        self.editor_buffer = editor_buffer
        self.indent_config = indent_config or IndentConfig()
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
        """Configure editor keyboard shortcuts and smart editing handlers."""
        kb = KeyBindings()
        has_no_selection = Condition(lambda: self.pt_buffer.selection_state is None)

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

        for char in PAIR_TRIGGER_CHARS:

            @kb.add(char, filter=has_no_selection)
            def _handle_pair_char(event, typed_char: str = char) -> None:
                doc = self.pt_buffer.document
                action = evaluate_char_input(
                    typed_char,
                    doc.text_before_cursor,
                    doc.text_after_cursor,
                )
                if not action.handled:
                    self.pt_buffer.insert_text(typed_char)
                    return

                if action.text_to_insert:
                    self.pt_buffer.insert_text(action.text_to_insert)
                if action.cursor_offset:
                    self.pt_buffer.cursor_position += action.cursor_offset

        @kb.add(Keys.Backspace, filter=has_no_selection)
        def _handle_backspace(event) -> None:
            doc = self.pt_buffer.document
            action = evaluate_backspace(
                doc.text_before_cursor,
                doc.text_after_cursor,
            )
            if action.handled:
                self.pt_buffer.delete_before_cursor(count=action.delete_before)
                self.pt_buffer.delete(count=action.delete_after)
                return
            
            dedent_count = compute_backspace_dedent(
                doc.text_before_cursor,
                self.indent_config
            )
            if dedent_count > 0:
                self.pt_buffer.delete_before_cursor(count=dedent_count)
                return
            
            self.pt_buffer.delete_before_cursor(count=1)

        @kb.add(Keys.Enter, filter=has_no_selection)
        def _handle_enter(event) -> None:
            doc = self.pt_buffer.document
            primary_indent, trailing_indent = compute_newline_indentation(
                doc.text_before_cursor,
                doc.text_after_cursor,
                self.indent_config,
            )
            if trailing_indent or (
                doc.text_before_cursor.rstrip()[-1:],
                doc.text_after_cursor.lstrip()[:1],
            ) in {("(", ")"), ("[", "]"), ("{", "}")}:
                self.pt_buffer.insert_text(f"\n{primary_indent}\n{trailing_indent}")
                self.pt_buffer.cursor_position -= len(trailing_indent) + 1
            else:
                self.pt_buffer.insert_text(f"\n{primary_indent}")

        @kb.add(Keys.Tab, filter=has_no_selection)
        def _handle_tab(event) -> None:
            self.pt_buffer.insert_text(self.indent_config.unit)

        return kb

    def run(self) -> None:
        """Start the interactive terminal application."""
        self.app.run()