# Klause

A lightweight terminal-based code editor written in python, focused on simplicity, productivity, and smart editing behavior for python development.

## Features (Planned)

* Conventional terminal editing experience (modeless)
* Automatic closing of brackets, braces, parentheses, and quotes
* Context-aware Python auto-indentation
* Line numbering and Python syntax highlighting
* Status bar with file metadata and cursor position
* Native `.deb` packaging for Debian and Ubuntu (`amd64`)

## Development Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
make install
```

## Usage & Testing

```bash
klause path/to/file.py
make test
```

## License

This project is licensed under the GNU General Public License v3.0. See the [LICENSE](LICENSE) file for details.