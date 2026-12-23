# Print Code Markdown

Bundle a project into one Markdown file for code reviews, documentation, or an AI chat. The file starts with a directory tree, then shows each file's path and source in a language-tagged code block.

**[Download ZIP](https://github.com/LucasCrok/Print-Code-Markdown/archive/refs/heads/main.zip)** · [Desktop app](#desktop-app) · [Example output](#example-output) · [Command line](#command-line)

## Desktop app

On Windows, install [Python](https://www.python.org/downloads/) 3.10 or newer and extract the entire ZIP to a writable folder. **Double-click `Studio.bat`** or drop a project folder onto it. The first launch needs an internet connection to install PySide6 Essentials and Pygments in a local `.venv`. After setup you can work offline.

![Print Code Markdown in dark mode with three files selected and a highlighted preview](docs/studio.png)

1. Choose **Open folder** or drag a folder into the window.
2. Check files or entire folders. Typing a path or extensions such as `py md` narrows the export to matching checked files. Clear the fields to restore your selection.
3. Switch between **Preview** and **Raw** to review the formatted document or Markdown source. Large previews are shortened. The file count and approximate token count cover the entire selection.
4. Choose **Copy Markdown** or **Save as** to pick a destination. For a one-click export, click **output.txt**. This replaces `output.txt` beside `Studio.bat` without asking for a filename. Hover over the button to see the full path.

The **Tokens** column estimates each file's size at about four characters per token, including its Markdown heading and code fences. The footer counts the selected files and the directory tree together.

The app reads a snapshot of your files when you open a folder. Press **F5** to pick up edits on disk. Other shortcuts include **Ctrl+O** to open, **Ctrl+F** to filter, **Ctrl+Shift+C** to copy, and **Ctrl+S** to save.

To run the desktop app manually, use a Python environment with the desktop dependencies installed. On macOS or Linux, use `python3` if needed.

```sh
python -m pip install -r requirements.txt
python -m app.gui
```

> [!IMPORTANT]
> **Review the export before sharing it.** The filters skip common credential files and files with recognized private key headers. Passwords and tokens embedded in source code can still appear.

## Example output

For a project with a helper in `src/` and a top-level `main.py`, the complete `output.txt` looks like this.

````markdown
# Project Structure

```text
├── src/
│   └── greet.py
└── main.py
```

# Source Code

## `src/greet.py`

```python
def greet(name):
    return f"Hello, {name}!"
```

## `main.py`

```python
from src.greet import greet

# Print a welcome message
print(greet("Ada"))
```
````

Folders come first. The exporter finishes each folder before moving on to its siblings, then lists files in the current folder. Both groups are sorted alphabetically. The tree and source sections follow the same order.

Imports, comments, indentation, and blank lines stay in place. When a file already contains Markdown code blocks, the exporter uses a longer outer fence.

## Command line

The terminal version runs on Python 3.9 or newer without extra packages. On Windows, double-click **`Print.bat`** or drop a project folder onto it. Enter extensions such as `py md`, or press **Enter** to include all eligible text files. The launcher writes `output.txt` beside `Print.bat`.

To run from a terminal, use these commands from the extracted folder.

```sh
# Walk through the prompts
python Print_code.py

# Export a project with the default filters
python Print_code.py "../My Project"

# Include only Python and Markdown files
python Print_code.py "../My Project" -e py md
```

The Python command writes `output.txt` in the **current working directory**. Give the folder path before the options. Each successful run replaces `output.txt`. If a run fails or finds no matching files, your previous export stays in place. The summary appears only in the terminal.

| Option | What it does |
| --- | --- |
| `-e`, `--extensions` | Select extensions. `py md`, `.py,.md`, and quoted `"*.py"` work. Matching ignores case. |
| `-i`, `--interactive` | Ask about filters even when you supply the folder path. |
| `--no-gitignore` | Skip `.gitignore` rules. The built-in exclusions still apply. |
| `-h`, `--help` | Show all options. |

## What gets skipped?

- **Generated and dependency folders** such as `.git`, `.venv`, `node_modules`, `__pycache__`, `build`, and `dist`.
- **Sensitive files** such as `.env`, `.env.local`, `credentials.json`, and `*.pem`, plus files containing recognized private key headers.
- **Other unsuitable inputs** including empty files, binary data, non-UTF-8 files, symlinks, Windows junctions, and the destination file itself.
- **Ignored paths** when [Git](https://git-scm.com/downloads) is installed and `.gitignore` support is enabled. Rules inside the selected folder and its subfolders apply, including negations such as `!keep.log`. The folder doesn't need to be a Git repository.

Only included files appear in the tree. If something is missing, try clearing the extension filter and checking the [built-in exclusions](app/exporter.py).

## Development

[`app/gui.py`](app/gui.py) builds the desktop window. [`Print_code.py`](Print_code.py) handles terminal prompts and command-line options. Both share the filters and Markdown formatting in [`app/exporter.py`](app/exporter.py).

Run the test suite from the repository root. Desktop tests run offscreen and are skipped if the desktop packages are missing.

```sh
python -m unittest -v
```
