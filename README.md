# Print Code Markdown

Bundle a project into one Markdown file for code reviews, documentation, or an AI chat. The file starts with a directory tree, then shows each file's path and source in a language-tagged code block.

**[Download ZIP](https://github.com/LucasCrok/Print-Code-Markdown/archive/refs/heads/main.zip)** · [Example output](#example-output) · [Command line](#command-line)

## Quick start on Windows

1. Install [Python](https://www.python.org/downloads/) 3.9 or newer if you need it. No extra Python packages are required.
2. Extract the ZIP. Keep `Print.bat` and `Print_code.py` together in a folder you can write to.
3. **Drag your project folder onto `Print.bat`** or double-click the launcher and paste the folder path.
4. Type the extensions you want, such as `py md`, or press **Enter** for all eligible text files. If Git is available, press **Enter** again to respect `.gitignore`.
5. Open **`output.txt`** beside `Print.bat`. Copy the contents into a Markdown editor or chat, or save a copy with a `.md` extension to preview it.

Each successful run replaces `output.txt`. If a run fails or finds no matching files, your previous export stays in place. File counts, source lines, and the rough token estimate appear only in the terminal.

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

Run these commands from the extracted folder. On macOS or Linux, use `python3` if needed.

```sh
# Walk through the prompts
python Print_code.py

# Export a project with the default filters
python Print_code.py "../My Project"

# Include only Python and Markdown files
python Print_code.py "../My Project" -e py md
```

The Python command writes `output.txt` in the **current working directory**. Give the folder path before the options.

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

Only included files appear in the tree. If something is missing, try clearing the extension filter and checking the [built-in exclusions](Print_code.py).

## Development

Run the test suite from the repository root.

```sh
python -m unittest -v
```
