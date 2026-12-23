"""A desktop export uses one snapshot for the preview, clipboard and file."""

from dataclasses import dataclass
from html import escape
from pathlib import Path
from tempfile import TemporaryFile

from pygments.lexers import get_lexer_by_name
from pygments.token import Comment, Keyword, Name, Number, String
from pygments.util import ClassNotFound

from . import exporter


QUICK_SAVE_PATH = Path(__file__).resolve().parents[1] / "output.txt"


@dataclass
class Entry:
    path: Path
    offset: int
    length: int
    characters: int
    lines: int


class Project:
    def __init__(self, root):
        self.root = root.resolve(strict=True)
        self.entries = []
        self.stats = exporter.Summary()
        self.data = TemporaryFile()

    def scan(self, use_git):
        self.use_git = use_git
        paths = exporter.project_paths(self.root, QUICK_SAVE_PATH, set(), use_git, self.stats)
        for path in paths:
            text = exporter.read_source(path)
            if not text:
                self.stats.skipped += 1
                continue
            relative = path.relative_to(self.root)
            section = exporter.source_section(relative, text)
            offset = self.data.tell()
            length = self.data.write(section.encode("utf-8"))
            self.entries.append(Entry(relative, offset, length, len(section), len(text.splitlines())))
        self.data.flush()

    def read(self, entry, limit=None):
        self.data.seek(entry.offset)
        length = min(entry.length, limit) if limit else entry.length
        # A partial preview can end in the middle of a UTF-8 character.
        return self.data.read(length).decode("utf-8", errors="ignore")

    def close(self):
        self.data.close()


class Document:
    def __init__(self, project, entries):
        self.project = project
        self.entries = entries
        self.header = exporter.project_header([e.path for e in entries]) if entries else ""
        self.lines = sum(e.lines for e in entries)
        self.characters = len(self.header) + sum(e.characters for e in entries)

    def chunks(self):
        yield self.header
        for entry in self.entries:
            yield self.project.read(entry)

    def preview(self, rendered, colors, limit=48000):
        """Format only generated headings. Never load HTML or links from a project."""
        pieces = []
        remaining = limit
        if not rendered:
            pieces.append(self.header[:limit])
        else:
            tree = self.header.split("\n", 3)[-1].rsplit("\n", 3)[0][:limit]
            pieces.append(heading("Project Structure", colors))
            pieces.append(code_block(tree, colors))
            if len(self.header) < limit:
                pieces.append(heading("Source Code", colors))
        remaining -= len(self.header)
        truncated = remaining < 0
        for index, entry in enumerate(self.entries):
            if remaining <= 0 or index >= 120:
                truncated = True
                break
            section = self.project.read(entry, remaining * 4)[:remaining]
            remaining -= entry.characters
            truncated = remaining < 0
            if rendered:
                code = section.split("\n", 5)[-1]
                if not truncated:
                    code = code.rsplit("\n", 1)[0]
                pieces.append(f'<p style="color:{colors.accent}; font-size:14px; font-weight:600; margin-bottom:8px">'
                              f'{escape(entry.path.as_posix())}</p>')
                pieces.append(code_block(code, colors, exporter.language(entry.path)))
            else:
                pieces.append(section)
        text = "".join(pieces)
        if not rendered:
            text = f"<pre style='{MONO}; color:{colors.text}'>{escape(text)}</pre>"
        return text, truncated


MONO = "font-family:Consolas,Monaco,monospace; font-size:14px; white-space:pre-wrap"


def heading(text, colors):
    return f'<h2 style="font-size:20px; color:{colors.ink}; margin-bottom:10px">{text}</h2>'


def highlight(text, lang, colors):
    try:
        lexer = get_lexer_by_name(lang, stripnl=False, ensurenl=False)
    except ClassNotFound:
        return escape(text)
    spans = []
    for kind, token in lexer.get_tokens(text):
        value = escape(token)
        if kind in Comment:
            color = colors.muted
        elif kind in String:
            color = colors.green
        elif kind in Keyword or kind in Number:
            color = colors.accent
        elif kind in Name.Function or kind in Name.Class or kind in Name.Builtin:
            color = colors.blue
        else:
            spans.append(value)
            continue
        spans.append(f'<span style="color:{color}">{value}</span>')
    return "".join(spans)


def code_block(text, colors, lang=None):
    content = highlight(text, lang, colors) if lang else escape(text)
    color = colors.text if lang else colors.accent
    return (f'<table width="100%" bgcolor="{colors.code}" cellpadding="14" cellspacing="0" style="margin-top:7px">'
            f'<tr><td><pre style="{MONO}; color:{color}; margin:0">{content}</pre>'
            '</td></tr></table>')
