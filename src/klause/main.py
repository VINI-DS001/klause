"""CLI entry point for Klause."""

import argparse
import sys

from klause import __version__
from klause.buffer import BufferError, EditorBuffer
from klause.editor import KlauseEditor
from klause.config import load_config


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="klause",
        description="Klause — A lightweight terminal-based code editor for Python.",
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="Path to the Python file to open or create.",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Initialize configuration, buffer, and launch the Klause TUI."""
    args = parse_args(argv)
    config = load_config()

    try:
        editor_buffer = EditorBuffer(args.file)
    except BufferError as exc:
        print(f"klause: {exc}", file=sys.stderr)
        return 1

    editor = KlauseEditor(editor_buffer, config=config)
    editor.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())