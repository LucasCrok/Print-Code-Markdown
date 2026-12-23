"""Bundle a folder of source files into a single Markdown document."""

import argparse
import os
import re
import shutil
import stat
import subprocess
import tempfile
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Iterator, TextIO


SKIP_DIRS = {
    ".git", ".hg", ".svn", ".venv", "venv", "__pycache__", "node_modules",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".next", "build",
    "dist", "coverage", ".ssh", ".aws", ".gnupg", ".kube", ".azure",
}
SENSITIVE_NAMES = (
    ".env", ".env.*", ".envrc", "*.env", "*.env.*", ".netrc", "_netrc", ".npmrc",
    ".pypirc", ".git-credentials", "credentials", "credentials.*", "*credentials.json",
    "secrets", "secrets.*", ".secrets", ".secrets.*", "*.secrets.*", "*service*account*.json",
    "client_secret*.json", "token.json", "auth.json", ".htpasswd",
    "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*", "*.pem", "*.key", "*.p12",
    "*.pfx", "*.ppk", "*.jks", "*.keystore", "*.kdbx",
)
BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".pdf", ".zip",
    ".gz", ".tar", ".7z", ".rar", ".jar", ".exe", ".dll", ".so", ".class", ".pyc",
    ".woff", ".woff2", ".ttf", ".mp3", ".mp4", ".wav", ".mov", ".db", ".sqlite",
}
LANGUAGES = {
    ".py": "python", ".pyw": "python", ".js": "javascript", ".mjs": "javascript",
    ".cjs": "javascript", ".ts": "typescript", ".md": "markdown", ".sh": "bash",
    ".ps1": "powershell", ".bat": "bat", ".cmd": "bat", ".cs": "csharp",
    ".h": "c", ".hpp": "cpp", ".rs": "rust", ".rb": "ruby", ".yml": "yaml",
    ".kt": "kotlin", ".txt": "text", ".htm": "html", ".vue": "vue",
}
PRIVATE_KEY = re.compile(r"-----BEGIN (?:[\w-]+ )*PRIVATE KEY(?: BLOCK)?-----")
BINARY_CONTROL = re.compile(rb"[\x00-\x08\x0e-\x1f]")


@dataclass
class Summary:
    included: int = 0
    skipped: int = 0
    excluded_dirs: int = 0
    lines: int = 0
    characters: int = 0


def parse_extensions(raw: str) -> set[str]:
    parts = raw.replace(",", " ").lower().split()
    if "*" in parts or "*.*" in parts:
        return set()
    return {"." + part.removeprefix("*.").lstrip(".") for part in parts}


def candidates(root: Path, output: Path, extensions: set[str], stats: Summary) -> Iterator[Path]:
    """Visit each subfolder completely before the current folder's files."""
    folders, files = [], []
    for path in sorted(root.iterdir(), key=lambda p: (p.name.casefold(), p.name)):
        info = path.lstat()
        name = path.name.lower()
        # Avoid following links or Windows junctions outside the requested tree.
        junction = (
            os.name == "nt" and info.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT
        )
        if stat.S_ISLNK(info.st_mode) or junction:
            stats.skipped += 1
        elif stat.S_ISDIR(info.st_mode):
            if name in SKIP_DIRS:
                stats.excluded_dirs += 1
            else:
                folders.append(path)
        elif (
            not stat.S_ISREG(info.st_mode)
            or path == output
            or (extensions and not name.endswith(tuple(extensions)))
            or path.suffix.lower() in BINARY_EXTENSIONS
            or any(fnmatchcase(name, pattern) for pattern in SENSITIVE_NAMES)
        ):
            stats.skipped += 1
        else:
            files.append(path)

    for folder in folders:
        yield from candidates(folder, output, extensions, stats)
    yield from files


def ignored_files(root: Path, paths: list[Path]) -> set[Path]:
    """Use Git's own pattern matching, including nested rules and negations."""
    if not paths:
        return set()
    # An empty index lets us apply just this tree's rules, even outside a repo.
    with tempfile.TemporaryDirectory() as git_dir:
        subprocess.run(["git", "init", "--bare", "--quiet", "--template=", git_dir], check=True)
        names = b"".join(os.fsencode(p.relative_to(root).as_posix()) + b"\0" for p in paths)
        result = subprocess.run(
            ["git", "-c", f"core.excludesFile={os.devnull}", "--git-dir", git_dir,
             "--work-tree", str(root), "check-ignore", "--no-index", "--stdin", "-z"],
            cwd=root, input=names, stdout=subprocess.PIPE,
        )
        # Git returns 1 when no paths matched.
        if result.returncode not in (0, 1):
            result.check_returncode()
        return {root / os.fsdecode(name) for name in result.stdout.split(b"\0") if name}


def read_source(path: Path) -> str:
    """Skip binary or non-UTF-8 data without silently stripping invalid bytes."""
    with path.open("rb") as source:
        sample = source.read(8192)
        if BINARY_CONTROL.search(sample):
            return ""
        data = sample + source.read()
    if BINARY_CONTROL.search(data, len(sample)):
        return ""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ""
    return "" if PRIVATE_KEY.search(text) else text


def fence(text: str) -> str:
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    return "`" * max(3, longest + 1)


def language(path: Path) -> str:
    if path.name.lower() in {"dockerfile", "makefile"}:
        return path.name.lower()
    ext = path.suffix.lower()
    return LANGUAGES.get(ext, ext[1:] if ext[1:].isalnum() else "text")


def tree_lines(tree: dict, prefix: str = "") -> Iterator[str]:
    for index, (name, children) in enumerate(tree.items(), 1):
        last = index == len(tree)
        branch = "└── " if last else "├── "
        yield prefix + branch + name + ("/" if children else "")
        if children:
            yield from tree_lines(children, prefix + ("    " if last else "│   "))


def write_sources(root: Path, paths: list[Path], body: TextIO, stats: Summary) -> dict:
    tree = {}
    for path in paths:
        text = read_source(path)
        if not text:
            stats.skipped += 1
            continue

        relative = path.relative_to(root)
        node = tree
        for part in relative.parts:
            node = node.setdefault(part, {})

        marker = fence(text)
        # Inline code keeps Markdown from treating names like __init__.py as bold.
        name = relative.as_posix()
        title = f"`{name}`" if "`" not in name else f"{fence(name)} {name} {fence(name)}"
        stats.characters += body.write(f"\n\n## {title}\n\n{marker}{language(path)}\n")
        stats.characters += body.write(text)
        if not text.endswith("\n"):
            stats.characters += body.write("\n")
        stats.characters += body.write(marker)
        stats.included += 1
        stats.lines += len(text.splitlines())
    return tree


def export(root: Path, output: Path, extensions: set[str], respect_gitignore: bool) -> Summary:
    root = root.resolve(strict=True)
    output = output.parent.resolve() / output.name
    stats = Summary()
    paths = list(candidates(root, output, extensions, stats))
    if respect_gitignore:
        ignored = ignored_files(root, paths)
        stats.skipped += len(ignored)
        paths = [p for p in paths if p not in ignored]

    # Spool the body once so the tree lists exactly the files we could include.
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8", newline="") as body:
        tree = write_sources(root, paths, body, stats)
        if not tree:
            return stats
        structure = "\n".join(tree_lines(tree))
        marker = fence(structure)
        header = f"# Project Structure\n\n{marker}text\n{structure}\n{marker}\n\n# Source Code"
        body.seek(0)
        # Keep the replacement on the same filesystem for an atomic rename.
        temp = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", dir=output.parent, delete=False,
        )
        try:
            with temp:
                stats.characters += temp.write(header)
                shutil.copyfileobj(body, temp)
            Path(temp.name).replace(output)
        finally:
            Path(temp.name).unlink(missing_ok=True)
    return stats


def get_options() -> tuple[Path, set[str], bool]:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", help="project folder (omit for prompts)")
    parser.add_argument("-e", "--extensions", nargs="+", metavar="EXT",
                        help="include only these extensions, e.g. -e py md")
    parser.add_argument("--no-gitignore", action="store_true", help="ignore .gitignore rules")
    parser.add_argument("-i", "--interactive", action="store_true",
                        help="ask about filters even when a folder is supplied")
    args = parser.parse_args()
    interactive = args.interactive or not args.folder
    folder = args.folder
    if interactive:
        print("Print Code Markdown  |  Ctrl+C to cancel")
    while True:
        if not folder:
            folder = input("Project folder (paste a path or enter . for this folder): ").strip().strip('"')
        if folder and Path(folder).expanduser().is_dir():
            break
        if not interactive:
            parser.error(f"Folder not found: {folder}")
        print("Folder not found. Check the path and try again.")
        folder = None

    raw = " ".join(args.extensions or [])
    if interactive and not args.extensions:
        raw = input("Extensions (e.g. py md, Enter for all text files): ")
    respect_gitignore = not args.no_gitignore
    if respect_gitignore and not shutil.which("git"):
        print("Git unavailable. Only built-in exclusions will apply.")
        respect_gitignore = False
    elif respect_gitignore and interactive:
        while True:
            answer = input("Respect .gitignore files? [Y/n] ").strip().lower()
            if answer in {"", "y", "yes", "n", "no"}:
                respect_gitignore = answer not in {"n", "no"}
                break
            print("Enter Y for yes or N for no.")
    return Path(folder).expanduser(), parse_extensions(raw), respect_gitignore


def main() -> int:
    output = Path("output.txt")
    try:
        root, extensions, respect_gitignore = get_options()
        print(f"Exporting {root.absolute()} ...", flush=True)
        stats = export(root, output, extensions, respect_gitignore)
    except (OSError, subprocess.CalledProcessError, UnicodeError) as error:
        print(f"Export failed: {error}")
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nExport cancelled.")
        return 1

    print(f"\nFiles included: {stats.included:,} | Skipped: {stats.skipped:,} | "
          f"Excluded folders: {stats.excluded_dirs:,}")
    print(f"Source lines: {stats.lines:,} | Estimated tokens: {(stats.characters + 3) // 4:,} "
          "(~4 characters per token)")
    if not stats.included:
        print("No matching text files. Check the extensions and ignore rules. Output left unchanged.")
        return 1
    print(f"Saved to {output.absolute()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
