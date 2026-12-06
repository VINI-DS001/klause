"""Terminal user interface (TUI) for Klause using prompt_toolkit."""

from prompt_toolkit.application import Application
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.filters import Condition
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout.containers import ConditionalContainer, HSplit, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.layout import Layout
from prompt_toolkit.layout.margins import NumberedMargin
from prompt_toolkit.lexers import DynamicLexer

from klause.auto_pairs import (
    CLOSING_CHARS,
    OPEN_TO_CLOSE,
    evaluate_backspace,
    evaluate_char_input,
)
from klause.buffer import BufferError, EditorBuffer
from klause.config import EditorConfig
from klause.indentation import (
    compute_backspace_dedent,
    compute_newline_indentation,
)
from klause.syntax import build_editor_style, build_lexer, detect_language

PAIR_TRIGGER_CHARS = tuple(set(OPEN_TO_CLOSE.keys()) | CLOSING_CHARS)
SHORTCUT_HINTS = "Ctrl+S: Save | Ctrl+O: Open | Ctrl+Z: Undo | Ctrl+Q: Quit"


class KlauseEditor:
    """Main TUI editor controller."""

    def __init__(
        self,
        editor_buffer: EditorBuffer,
        config: EditorConfig | None = None,
    ) -> None:
        self.editor_buffer = editor_buffer
        self.config = config or EditorConfig()
        self.indent_config = self.config.to_indent_config()

        self.status_message: str = ""
        self._prompt_mode: str | None = None  # None | "save_as" | "open" | "confirm_quit"

        self.pt_buffer = Buffer(
            on_text_changed=self._on_text_changed,
        )
        self.pt_buffer.text = self.editor_buffer.content

        self.prompt_buffer = Buffer(multiline=False)

        self.layout = self._build_layout()
        self.key_bindings = self._build_key_bindings()
        self.app = Application(
            layout=self.layout,
            key_bindings=self.key_bindings,
            style=build_editor_style(self.config.syntax_theme),
            full_screen=True,
        )

    def _on_text_changed(self, buf: Buffer) -> None:
        """Synchronize UI text changes back into EditorBuffer."""
        self.editor_buffer.content = buf.text
        if self.status_message:
            self.status_message = ""

    def _get_header_text(self) -> list[tuple[str, str]]:
        """Render the top title bar."""
        return [
            ("class:header", " Klause "),
        ]

    def _get_status_bar_text(self) -> list[tuple[str, str]]:
        """Render the bottom status bar with file, state, language, and cursor info."""
        doc = self.pt_buffer.document
        line = doc.cursor_position_row + 1
        col = doc.cursor_position_col + 1
        lang = detect_language(self.editor_buffer.file_path)

        if self.editor_buffer.is_modified:
            state_fragment = ("class:status.modified", " [Modified] ")
        else:
            state_fragment = ("class:status.saved", " [Saved] ")

        fragments: list[tuple[str, str]] = [
            ("class:status.file", f" {self.editor_buffer.display_name}"), state_fragment,
            ("class:status", " | "),
            ("class:status.lang", f"{lang}"),
            ("class:status", " | "),
            ("class:status.cursor", f"Ln {line}, Col {col}"),
            ("class:status", " | "),
            ("class:status.msg", f"{SHORTCUT_HINTS}"),
        ]

        if self.status_message:
            fragments.extend(
                [
                    ("class:status", "  —  "),
                    ("class:status.saved", f"{self.status_message}"),
                ]
            )
        
        return fragments

    def _get_prompt_label(self) -> list[tuple[str, str]]:
        """Render the label for inline footer prompts."""
        labels = {
            "save_as": " Save as (Enter to confirm, Esc to cancel): ",
            "open": " Open file (Enter to confirm, Esc to cancel): ",
            "confirm_quit": " Unsaved changes! Quit without saving? [y/N]: ",
        }
        return [("class:status.modified", labels.get(self._prompt_mode or "", ""))]

    def _build_layout(self) -> Layout:
        """Construct the full-screen terminal layout with line numbers and status bar."""
        header = Window(
            content=FormattedTextControl(self._get_header_text),
            height=1,
            style="class:header",
        )

        margins = [NumberedMargin()] if self.config.show_line_numbers else []
        self.editor_window = Window(
            content=BufferControl(
                buffer=self.pt_buffer,
                lexer=DynamicLexer(lambda: build_lexer(self.editor_buffer.file_path)),
            ),
            left_margins=margins,
        )

        status_bar = Window(
            content=FormattedTextControl(self._get_status_bar_text),
            height=1,
            style="class:status",
        )

        is_prompt_active = Condition(lambda: self._prompt_mode is not None)
        prompt_bar = ConditionalContainer(
            content=HSplit(
                [
                    Window(
                        content=FormattedTextControl(self._get_prompt_label),
                        height=1,
                        style="class:status",
                    ),
                    Window(
                        content=BufferControl(buffer=self.prompt_buffer),
                        height=1,
                        style="class:status",
                    ),
                ]
            ),
            filter=is_prompt_active,
        )

        root_container = HSplit([header, self.editor_window, status_bar, prompt_bar])
        return Layout(root_container, focused_element=self.editor_window)

    def _enter_prompt(self, mode: str, initial_text: str = "") -> None:
        """Activate an inline footer prompt and focus it."""
        self._prompt_mode = mode
        self.prompt_buffer.text = initial_text
        self.prompt_buffer.cursor_position = len(initial_text)
        self.app.layout.focus(self.prompt_buffer)

    def _exit_prompt(self) -> None:
        """Close the inline footer prompt and restore focus to the main editor."""
        self._prompt_mode = None
        self.prompt_buffer.text = ""
        self.app.layout.focus(self.editor_window)

    def _perform_save(self, target_path: str | None = None) -> None:
        """Save the active buffer to disk and update status feedback."""
        try:
            self.editor_buffer.save(target_path)
            self.status_message = f"Saved '{self.editor_buffer.display_name}'"
        except BufferError as exc:
            self.status_message = f"Error: {exc}"

    def _perform_open(self, target_path: str) -> None:
        """Load a new file into the editor buffer."""
        try:
            new_buffer = EditorBuffer(target_path)
        except BufferError as exc:
            self.status_message = f"Error: {exc}"
            return

        self.editor_buffer = new_buffer
        self.pt_buffer.text = new_buffer.content
        self.pt_buffer.cursor_position = 0
        self.status_message = f"Opened '{new_buffer.display_name}'"

    def _build_key_bindings(self) -> KeyBindings:
        """Configure editor keyboard shortcuts and smart editing handlers."""
        kb = KeyBindings()
        in_editor = Condition(lambda: self._prompt_mode is None)
        in_prompt = Condition(lambda: self._prompt_mode is not None)
        has_no_selection = Condition(
            lambda: self._prompt_mode is None and self.pt_buffer.selection_state is None
        )

        # --- Global / File Management Shortcuts ---
        @kb.add("c-s", filter=in_editor)
        def _save_file(event) -> None:
            if self.editor_buffer.file_path is None:
                self._enter_prompt("save_as")
            else:
                self._perform_save()

        @kb.add("c-o", filter=in_editor)
        def _open_file(event) -> None:
            self._enter_prompt("open")

        @kb.add("c-q", filter=in_editor)
        def _quit_editor(event) -> None:
            if self.editor_buffer.is_modified:
                self._enter_prompt("confirm_quit")
            else:
                event.app.exit()

        @kb.add("c-z", filter=in_editor)
        def _undo(event) -> None:
            self.pt_buffer.undo()

        @kb.add("c-y", filter=in_editor)
        def _redo(event) -> None:
            self.pt_buffer.redo()

        # --- Inline Footer Prompt Handlers ---
        @kb.add(Keys.Escape, filter=in_prompt)
        def _cancel_prompt(event) -> None:
            self.status_message = "Action cancelled"
            self._exit_prompt()

        @kb.add(Keys.Enter, filter=in_prompt)
        def _confirm_prompt(event) -> None:
            mode = self._prompt_mode
            value = self.prompt_buffer.text.strip()
            self._exit_prompt()

            if mode == "save_as":
                if value:
                    self._perform_save(value)
                else:
                    self.status_message = "Save cancelled (empty filename)"
            elif mode == "open":
                if value:
                    self._perform_open(value)
                else:
                    self.status_message = "Open cancelled (empty path)"
            elif mode == "confirm_quit":
                if value.lower() in ("y", "yes", "s", "sim"):
                    event.app.exit()
                else:
                    self.status_message = "Quit cancelled"

        # --- Smart Editing Handlers (Auto-Pairs & Auto-Indentation) ---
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
            pair_action = evaluate_backspace(
                doc.text_before_cursor,
                doc.text_after_cursor,
            )
            if pair_action.handled:
                self.pt_buffer.delete_before_cursor(count=pair_action.delete_before)
                self.pt_buffer.delete(count=pair_action.delete_after)
                return

            dedent_count = compute_backspace_dedent(
                doc.text_before_cursor,
                self.indent_config,
            )
            if dedent_count > 0:
                self.pt_buffer.delete_before_cursor(count=dedent_count)
                return

            self.pt_buffer.delete_before_cursor(count=1)

        @kb.add(Keys.Enter, filter=has_no_selection)
        def _handle_enter(event) -> None:
            doc = self.pt_buffer.document
            is_python = detect_language(self.editor_buffer.file_path) == "Python"
            primary_indent, trailing_indent = compute_newline_indentation(
                doc.text_before_cursor,
                doc.text_after_cursor,
                self.indent_config,
                is_python=is_python
            )
            if trailing_indent:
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