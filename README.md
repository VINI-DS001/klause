# Klause

A lightweight, minimalist terminal-based code editor written in Python, focused on simplicity, productivity, and smart editing behavior for Python development on Debian and Ubuntu systems.

## Features

- **Modeless terminal editing**: Familiar TUI built with `prompt_toolkit`
- **Smart auto-pairing**: Automatic closing and overtyping of brackets, braces, parentheses, and quotes
- **Language-aware auto-indentation**: Context-aware indentation for Python files (`.py`, `.pyw`, `.pyi`, and untitled buffers) with smart backspace dedenting; preserves current line indentation for plain text files
- **Syntax highlighting & line numbers**: Python syntax highlighting using `Pygments` with configurable line numbering
- **Clean status bar**: Displays filename, `[Saved]`/`[Modified]` indicator, cursor position (`Ln X, Col Y`), persistent keyboard shortcut hints, and action feedback
- **Optional configuration**: Customize indentation, line numbers, and syntax theme via `~/.config/klause/config.toml`
- **Native Debian/Ubuntu packaging**: Builds a standard `.deb` package (`klause_1.0.0_all.deb`) with an included manual page (`man klause`)

## Installation

### From `.deb` package (Debian / Ubuntu)

If you have downloaded or built the `.deb` package:

```bash
sudo apt install ./klause_1.0.0_all.deb
```

### From source (Development Setup)

```bash
git clone https://github.com/VINI-DS001/klause.git
cd klause
python3 -m venv .venv
source .venv/bin/activate
make install
```

## Usage

Open an existing file, create a new one, or start with an untitled buffer:

```bash
klause path/to/file.py
klause
```

View version information or the manual page:

```bash
klause --version
man klause
```

### Keyboard Shortcuts

| Shortcut | Action |
| :--- | :--- |
| `Ctrl+S` | Save file (prompts for a filename if untitled) |
| `Ctrl+O` | Open an existing file or create a new one by path |
| `Ctrl+Z` | Undo / Redo |
| `Ctrl+Q` | Quit (prompts for confirmation if there are unsaved changes) |

## Configuration (Optional)

You can customize Klause by creating `~/.config/klause/config.toml`:

```toml
[editor]
use_spaces = true
tab_width = 4
show_line_numbers = true
syntax_theme = "monokai"
```

## Building the `.deb` Package

Install the required dependencies on Ubuntu/Debian:

```bash
sudo apt install -y debhelper dh-python pybuild-plugin-pyproject python3-all \
  python3-setuptools python3-prompt-toolkit python3-pygments python3-pytest lintian
```

Build, validate, and clean temporary packaging artifacts:

```bash
dpkg-buildpackage -us -uc -b
lintian ../klause_1.0.0_all.deb
fakeroot debian/rules clean
```

## Testing

Run the automated test suite with:

```bash
make test
```

## License

This project is licensed under the GNU General Public License v3.0. See the [LICENSE](LICENSE) file for details.