"""Desktop interface. Run with python -m app.gui [folder]."""

import shutil
import sys
from pathlib import Path

from PySide6.QtCore import QIODevice, QSaveFile, QSettings, QSize, Qt, QThread, QTimer
from PySide6.QtGui import QColor, QKeySequence, QShortcut, QTextOption
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QCheckBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QMessageBox, QProgressBar, QPushButton, QSplitter,
    QStackedWidget, QTextBrowser, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from . import document
from .art import Controls, icon, illustration
from .exporter import estimate_tokens, parse_extensions
from .theme import palette, stylesheet


CHECKED = Qt.CheckState.Checked
UNCHECKED = Qt.CheckState.Unchecked
CENTER = Qt.AlignmentFlag.AlignCenter


def box(parent=None, *, vertical=False, padding=0, gap=10):
    layout = QVBoxLayout(parent) if vertical else QHBoxLayout(parent)
    layout.setContentsMargins(*((padding,) * 4 if isinstance(padding, int) else padding))
    layout.setSpacing(gap)
    return layout


def frame(name):
    item = QFrame()
    item.setObjectName(name)
    return item


def label(text="", name="", centered=False):
    item = QLabel(text)
    item.setTextFormat(Qt.TextFormat.PlainText)
    item.setObjectName(name)
    if centered:
        item.setAlignment(CENTER)
    return item


def divider():
    line = frame("divider")
    line.setFixedHeight(1)
    return line


class SelectAll(QCheckBox):
    def nextCheckState(self):
        self.setCheckState(UNCHECKED if self.checkState() == CHECKED else CHECKED)


class Scan(QThread):
    def __init__(self, path, use_git):
        super().__init__()
        self.path = path
        self.use_git = use_git
        self.project = None
        self.error = ""

    def run(self):
        try:
            self.project = document.Project(self.path)
            self.project.scan(self.use_git)
        except Exception as exc:
            if self.project:
                self.project.close()
            self.error = str(exc)


class Window(QWidget):
    def __init__(self, settings=None):
        super().__init__()
        self.setObjectName("window")
        self.setWindowTitle("Print Code Markdown")
        self.setWindowIcon(icon("logo", size=64))
        self.setAcceptDrops(True)
        self.resize(1120, 758)
        self.setMinimumSize(820, 560)
        self.settings = settings
        self.dark = settings.value("dark", False, type=bool) if settings else False
        self.project = self.scan = self.document = None
        self.buttons = []
        self.rows = []
        self.git = bool(shutil.which("git"))
        self.update_timer = QTimer(self, singleShot=True, interval=70)
        self.update_timer.timeout.connect(self.update_document)
        self.message_timer = QTimer(self, singleShot=True, interval=3000)
        self.message_timer.timeout.connect(self.clear_message)
        layout = box(self, vertical=True, gap=0)
        layout.addWidget(self.header())
        self.pages = QStackedWidget()
        layout.addWidget(self.pages, 1)
        self.welcome = self.start_page()
        self.workspace = self.project_page()
        self.busy = self.busy_page()
        for page in (self.welcome, self.workspace, self.busy):
            self.pages.addWidget(page)
        self.set_theme()
        for sequence, action in (("Ctrl+O", self.browse), ("Ctrl+S", self.save),
                                 ("Ctrl+Shift+C", self.copy), ("F5", self.reload),
                                 ("Ctrl+F", self.search.setFocus)):
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(action)

    def button(self, text, glyph, action, kind="", tip="", height=38):
        widget = QPushButton(text)
        widget.setObjectName(kind)
        widget.setCursor(Qt.CursorShape.PointingHandCursor)
        widget.setFixedHeight(height)
        widget.setIconSize(QSize(18, 18))
        if not text:
            widget.setFixedWidth(height)
            widget.setAccessibleName(tip)
        if tip:
            widget.setToolTip(tip)
        widget.clicked.connect(action)
        self.buttons.append((widget, glyph))
        return widget

    def header(self):
        bar = frame("top")
        row = box(bar, padding=(26, 15, 24, 15), gap=12)
        logo = label()
        logo.setPixmap(icon("logo", size=36).pixmap(36))
        row.addWidget(logo)
        row.addWidget(label("Print Code Markdown", "brand"))
        self.project_name = label("", "hint")
        self.project_name.setMinimumWidth(0)
        row.addWidget(self.project_name, 1)
        self.open_button = self.button(" Open folder", "open", self.browse, tip="Open folder (Ctrl+O)")
        self.open_button.hide()
        row.addWidget(self.open_button)
        self.mode = self.button("", "moon", self.toggle_theme, "tool", "Switch theme")
        row.addWidget(self.mode)
        return bar

    def start_page(self):
        page = QWidget()
        layout = box(page, vertical=True, padding=(34, 30, 34, 20), gap=18)
        self.drop = frame("drop")
        layout.addWidget(self.drop, 1)
        items = box(self.drop, vertical=True, gap=0)
        items.addStretch(4)
        self.art = label(centered=True)
        items.addWidget(self.art)
        items.addSpacing(18)
        items.addWidget(label("Drop a project folder here", "hero", True))
        items.addSpacing(10)
        items.addWidget(label("Choose files, preview the Markdown, then copy or save it.", "subtitle", True))
        items.addSpacing(28)
        start = self.button(" Open folder", "open", self.browse, "primary", "Open folder (Ctrl+O)", 46)
        start.setFixedWidth(174)
        items.addWidget(start, 0, CENTER)
        items.addSpacing(13)
        items.addWidget(label("or press Ctrl + O", "hint", True))
        items.addStretch(5)
        footer = box(gap=7)
        footer.addStretch()
        self.shield = label()
        footer.addWidget(self.shield)
        footer.addWidget(label("Your files stay on this computer", "hint"))
        footer.addStretch()
        layout.addLayout(footer)
        return page

    def busy_page(self):
        page = QWidget()
        layout = box(page, vertical=True, gap=20)
        layout.addStretch()
        layout.addWidget(label("Reading project files…", "title", True))
        progress = QProgressBar()
        progress.setRange(0, 0)
        progress.setFixedSize(220, 4)
        layout.addWidget(progress, 0, CENTER)
        layout.addStretch()
        return page

    def project_page(self):
        page = QWidget()
        layout = box(page, vertical=True, gap=0)
        main = box(padding=(22, 20, 22, 18))
        split = QSplitter()
        split.setHandleWidth(16)
        split.setChildrenCollapsible(False)
        split.addWidget(self.file_panel())
        split.addWidget(self.preview_panel())
        split.setSizes([335, 730])
        split.setStretchFactor(1, 1)
        main.addWidget(split)
        layout.addLayout(main, 1)
        layout.addWidget(self.footer())
        return page

    def file_panel(self):
        panel = frame("panel")
        panel.setMinimumWidth(265)
        layout = box(panel, vertical=True, gap=0)
        top = box(vertical=True, padding=(16, 12, 16, 12), gap=10)
        title = box()
        title.addWidget(label("Project files", "title"))
        self.count = label("", "count")
        title.addWidget(self.count)
        title.addStretch()
        title.addWidget(self.button("", "refresh", self.reload, "tool", "Reload from disk (F5)", 32))
        top.addLayout(title)
        self.search = QLineEdit(placeholderText="Filter by name or path")
        self.ext = QLineEdit(placeholderText="Extensions (py, md, …)")
        for field in (self.search, self.ext):
            field.setFixedHeight(36)
            field.setAcceptDrops(False)
            field.setClearButtonEnabled(True)
            field.textChanged.connect(self.filter_files)
            top.addWidget(field)
        self.search.setToolTip("Only matching paths are included in the export (Ctrl+F)")
        self.ext.setToolTip("Only include these extensions. Leave blank for all file types.")
        self.all = SelectAll("Select all")
        self.all.clicked.connect(self.toggle_all)
        top.addSpacing(4)
        columns = box()
        columns.addWidget(self.all)
        columns.addStretch()
        tokens = label("Tokens", "hint")
        tokens.setToolTip("About one token per four characters, including each file’s Markdown heading and fences")
        columns.addWidget(tokens)
        top.addLayout(columns)
        layout.addLayout(top)
        layout.addWidget(divider())
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["File", "Estimated tokens"])
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(18)
        self.tree.setIconSize(QSize(16, 16))
        self.tree.setUniformRowHeights(True)
        self.tree.setHorizontalScrollMode(QTreeWidget.ScrollMode.ScrollPerPixel)
        header = self.tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.tree.itemChanged.connect(self.selection_changed)
        tree_layout = box(padding=(7, 6, 8, 6))
        tree_layout.addWidget(self.tree)
        layout.addLayout(tree_layout, 1)
        layout.addWidget(divider())
        options = box(padding=(16, 14, 16, 14))
        self.ignore = QCheckBox("Respect .gitignore" if self.git else "Git unavailable")
        self.ignore.setEnabled(self.git)
        self.ignore.setChecked(self.git)
        self.ignore.clicked.connect(self.reload)
        options.addWidget(self.ignore)
        layout.addLayout(options)
        return panel

    def preview_panel(self):
        panel = frame("panel")
        layout = box(panel, vertical=True, gap=0)
        top = box(padding=(20, 12, 16, 12))
        top.addWidget(label("Markdown", "title"))
        top.addStretch()
        switch = frame("tabs")
        tabs = box(switch, padding=3, gap=2)
        group = QButtonGroup(self)
        self.rendered = self.button(" Preview", "preview", self.show_preview, "tab", height=30)
        raw = self.button(" Raw", "code", self.show_preview, "tab", height=30)
        for tab in (self.rendered, raw):
            tab.setCheckable(True)
            group.addButton(tab)
            tabs.addWidget(tab)
        self.rendered.setChecked(True)
        top.addWidget(switch)
        layout.addLayout(top)
        layout.addWidget(divider())
        self.preview = QTextBrowser()
        self.preview.setAcceptDrops(False)
        self.preview.setOpenLinks(False)
        self.preview.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.preview.document().setDocumentMargin(0)
        content = box(vertical=True, padding=(22, 12, 12, 14))
        content.addWidget(self.preview)
        self.note = label("", "hint")
        self.note.setWordWrap(True)
        content.addWidget(self.note)
        layout.addLayout(content, 1)
        return panel

    def footer(self):
        footer = frame("bottom")
        row = box(footer, padding=(26, 15, 24, 15), gap=10)
        self.stats = []
        for glyph in ("file", "lines", "tokens"):
            symbol, value = label(), label("", "stat")
            self.stats.append((glyph, symbol, value))
            row.addWidget(symbol)
            row.addWidget(value)
            row.addSpacing(8)
        row.addStretch()
        self.quick_save = self.button(" output.txt", "disk", self.save_output, "quick",
                                      f"Quick save · Replaces {document.QUICK_SAVE_PATH}", 42)
        self.save_as = self.button(" Save as…", "save", self.save, tip="Save as (Ctrl+S)", height=42)
        self.copy_md = self.button(" Copy Markdown", "copy", self.copy, "primary",
                                   "Copy Markdown (Ctrl+Shift+C)", 42)
        row.addWidget(self.quick_save)
        row.addWidget(self.save_as)
        row.addWidget(self.copy_md)
        return footer

    def toggle_theme(self):
        self.dark = not self.dark
        if self.settings:
            self.settings.setValue("dark", self.dark)
        self.set_theme()

    def set_theme(self):
        self.colors = p = palette(self.dark)
        QApplication.style().dark = self.dark
        self.setStyleSheet(stylesheet(p))
        self.art.setPixmap(illustration(self.dark))
        self.shield.setPixmap(icon("shield", p.green, 17).pixmap(17))
        for button, glyph in self.buttons:
            color = "#ffffff" if button.objectName() == "primary" else p.text
            if button is self.mode:
                glyph = "sun" if self.dark else "moon"
                button.setToolTip("Use light theme" if self.dark else "Use dark theme")
            button.setIcon(icon(glyph, color))
        for glyph, symbol, _ in self.stats:
            symbol.setPixmap(icon(glyph, p.muted).pixmap(18))
        self.tree.blockSignals(True)
        for _, item in self.rows:
            item.setForeground(1, QColor(p.muted))
        self.tree.blockSignals(False)
        for field, glyph in ((self.search, "search"), (self.ext, "code")):
            if not hasattr(field, "symbol"):
                field.symbol = field.addAction(icon(glyph), QLineEdit.ActionPosition.LeadingPosition)
            field.symbol.setIcon(icon(glyph, p.muted, 16))
            pal = field.palette()
            pal.setColor(pal.ColorRole.PlaceholderText, QColor(p.muted))
            field.setPalette(pal)
        self.show_preview()

    def browse(self):
        if self.scan:
            return
        start = str(self.project.root.parent) if self.project else str(Path.home())
        path = QFileDialog.getExistingDirectory(self, "Open project folder", start)
        if path:
            self.open_project(Path(path))

    def reload(self):
        if self.project and not self.scan:
            self.open_project(self.project.root)

    def open_project(self, path):
        if self.scan:
            return
        self.pages.setCurrentWidget(self.busy)
        self.open_button.setEnabled(False)
        self.scan = Scan(path, self.ignore.isChecked())
        self.scan.finished.connect(self.finish_scan)
        self.scan.start()

    def finish_scan(self):
        scan = self.scan
        self.scan = None
        self.open_button.setEnabled(True)
        if scan.error:
            self.pages.setCurrentWidget(self.workspace if self.project else self.welcome)
            self.ignore.setChecked(self.project.use_git if self.project else self.git)
            QMessageBox.warning(self, "Could not read the folder", scan.error)
            return
        previous = {}
        if self.project:
            if self.project.root == scan.project.root:
                previous = {entry.path: item.checkState(0) for entry, item in self.rows}
            self.project.close()
        self.project = scan.project
        self.project_name.setText("   /    " + (self.project.root.name or str(self.project.root)))
        self.project_name.setToolTip(str(self.project.root))
        self.open_button.show()
        self.pages.setCurrentWidget(self.workspace)
        self.tree.blockSignals(True)
        self.tree.clear()
        self.rows.clear()
        if not previous:
            self.ext.clear()
            self.search.clear()
        parents = {Path(): self.tree.invisibleRootItem()}
        token_width = 56
        metrics = self.tree.fontMetrics()
        for entry in self.project.entries:
            path = entry.path
            parent = Path()
            for part in path.parts[:-1]:
                child = parent / part
                if child not in parents:
                    folder = QTreeWidgetItem(parents[parent], [part])
                    folder.setFlags(folder.flags() | Qt.ItemFlag.ItemIsAutoTristate)
                    folder.setIcon(0, icon("folder", "#9074fa", 16))
                    folder.setCheckState(0, CHECKED)
                    parents[child] = folder
                parent = child
            tokens = f"~{estimate_tokens(entry.characters):,}"
            token_width = max(token_width, metrics.horizontalAdvance(tokens) + 18)
            item = QTreeWidgetItem(parents[parent], [path.name, tokens])
            item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            item.setForeground(1, QColor(self.colors.muted))
            item.setToolTip(1, f"{tokens} tokens including the file heading and code fences")
            is_code = path.suffix.lower() in {".js", ".css", ".py", ".ts", ".jsx", ".tsx", ".html", ".rs", ".cs"}
            item.setIcon(0, icon("code", "#289e99", 16) if is_code else icon("file", "#8891ad", 16))
            item.setCheckState(0, previous.get(path, CHECKED))
            item.setToolTip(0, path.as_posix())
            self.rows.append((entry, item))
        self.tree.setColumnWidth(1, token_width)
        self.tree.expandToDepth(0)
        self.tree.blockSignals(False)
        self.filter_files()
        self.update_document()

    def filter_files(self):
        query = self.search.text().strip().casefold()
        suffixes = tuple(parse_extensions(self.ext.text()))
        self.tree.setUpdatesEnabled(False)
        for entry, item in self.rows:
            matches = query in entry.path.as_posix().casefold()
            item.setHidden(not (matches and (not suffixes or entry.path.name.lower().endswith(suffixes))))
        def filter_folders(parent):
            for i in range(parent.childCount()):
                child = parent.child(i)
                if child.childCount():
                    filter_folders(child)
                    child.setHidden(all(child.child(j).isHidden() for j in range(child.childCount())))
                    if query and not child.isHidden():
                        child.setExpanded(True)
        filter_folders(self.tree.invisibleRootItem())
        self.tree.setUpdatesEnabled(True)
        self.selection_changed()

    def toggle_all(self, checked):
        self.tree.blockSignals(True)
        for _, item in self.rows:
            if not item.isHidden():
                item.setCheckState(0, CHECKED if checked else UNCHECKED)
        self.tree.blockSignals(False)
        self.selection_changed()

    def selection_changed(self):
        self.quick_save.setEnabled(False)
        self.save_as.setEnabled(False)
        self.copy_md.setEnabled(False)
        self.update_timer.start()

    def update_document(self):
        self.update_timer.stop()
        if not self.project:
            return
        visible = [(e, item) for e, item in self.rows if not item.isHidden()]
        selected = [e for e, item in visible if item.checkState(0) == CHECKED]
        self.count.setText(f"{len(selected):,} / {len(visible):,}")
        self.all.setEnabled(bool(visible))
        self.all.setText("Select all" if len(visible) == len(self.rows) else "Select all matches")
        self.all.setCheckState(UNCHECKED if not selected else CHECKED if len(selected) == len(visible)
                               else Qt.CheckState.PartiallyChecked)
        self.document = doc = document.Document(self.project, selected)
        tokens = estimate_tokens(doc.characters)
        for (_, _, value), text in zip(self.stats, (
            f"{len(selected):,} file{'s' if len(selected) != 1 else ''}",
            f"{doc.lines:,} line{'s' if doc.lines != 1 else ''}", f"~{tokens:,} tokens",
        )):
            value.setText(text)
        self.quick_save.setEnabled(bool(selected))
        self.save_as.setEnabled(bool(selected))
        self.copy_md.setEnabled(bool(selected))
        self.show_preview()

    def show_preview(self):
        if not self.document:
            return
        doc = self.document
        self.clear_message()
        if not doc.entries:
            title = "Select files to preview"
            if not self.rows:
                title = "No eligible text files in this folder"
            elif not self.all.isEnabled():
                title = "No files match your filters"
            self.preview.setPlainText(title)
            self.note.hide()
            return
        text, truncated = doc.preview(self.rendered.isChecked(), self.colors)
        self.preview.setHtml(text)
        self.note.setText("Preview shortened. Copy and save include the full selection." if truncated
                          else "Review the selected files for private information before sharing.")
        self.note.show()

    def clear_message(self):
        self.message_timer.stop()
        self.copy_md.setText(" Copy Markdown")
        self.copy_md.setIcon(icon("copy"))
        self.quick_save.setIcon(icon("disk", self.colors.text))
        self.save_as.setText(" Save as…")

    def ready(self):
        if self.update_timer.isActive():
            self.update_document()
        return not self.scan and self.document and self.document.entries

    def copy(self):
        if self.ready():
            QApplication.clipboard().setText("".join(self.document.chunks()))
            self.copy_md.setText(" Copied")
            self.copy_md.setIcon(icon("check"))
            self.message_timer.start()

    def save(self):
        if not self.ready():
            return
        destination, _ = QFileDialog.getSaveFileName(
            self, "Save Markdown", "output.md", "Markdown (*.md);;Text (*.txt);;All files (*)")
        if destination and self.write_document(destination):
            self.save_as.setText(" Saved")
            self.message_timer.start()

    def save_output(self):
        if self.ready() and self.write_document(document.QUICK_SAVE_PATH):
            self.quick_save.setIcon(icon("check", self.colors.green))
            self.message_timer.start()

    def write_document(self, destination):
        target = QSaveFile(str(destination))
        if target.open(QIODevice.OpenModeFlag.WriteOnly):
            for chunk in self.document.chunks():
                data = chunk.encode("utf-8")
                if target.write(data) != len(data):
                    target.cancelWriting()
                    break
            else:
                if target.commit():
                    return True
        QMessageBox.warning(self, "Could not save file", target.errorString())
        return False

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if not self.scan and len(urls) == 1 and urls[0].isLocalFile() and Path(urls[0].toLocalFile()).is_dir():
            event.acceptProposedAction()
            self.highlight(True)

    def highlight(self, active):
        self.drop.setProperty("over", active)
        self.drop.style().polish(self.drop)

    def dragLeaveEvent(self, event):
        self.highlight(False)

    def dropEvent(self, event):
        self.highlight(False)
        self.open_project(Path(event.mimeData().urls()[0].toLocalFile()))
        event.acceptProposedAction()

    def closeEvent(self, event):
        if self.scan:
            self.scan.wait()
            if self.scan.project:
                self.scan.project.close()
        if self.project:
            self.project.close()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setStyle(Controls("Fusion"))
    window = Window(QSettings("PrintCodeMarkdown", "Studio"))
    window.show()
    if len(sys.argv) > 1 and sys.argv[1]:
        window.open_project(Path(sys.argv[1]))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
