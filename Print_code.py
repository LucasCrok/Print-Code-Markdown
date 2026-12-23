"""Bundle a folder of source files into a single Markdown document."""

import argparse
import shutil
import subprocess
from pathlib import Path

from app.exporter import estimate_tokens, export, parse_extensions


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
    print(f"Source lines: {stats.lines:,} | Estimated tokens: {estimate_tokens(stats.characters):,} "
          "(~4 characters per token)")
    if not stats.included:
        print("No matching text files. Check the extensions and ignore rules. Output left unchanged.")
        return 1
    print(f"Saved to {output.absolute()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
