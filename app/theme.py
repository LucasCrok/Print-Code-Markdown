"""Light and dark palettes for the desktop window."""

from types import SimpleNamespace


def palette(dark):
    if dark:
        return SimpleNamespace(
            bg="#16171e", panel="#20212b", shade="#292b38", hover="#333547",
            border="#363846", ink="#f2f1fc", text="#d5d5e6", muted="#aaaec5",
            accent="#b0a1ff", soft="#332f50", dash="#504971", scroll="#4b4d60",
            green="#55ccb0", blue="#86bdff", button="#7156ed", code="#1a1b24",
        )
    return SimpleNamespace(
        bg="#f5f6fb", panel="#ffffff", shade="#f4f5fa", hover="#edeef6",
        border="#e1e3ed", ink="#202139", text="#42455f", muted="#6c708a",
        accent="#654cdc", soft="#f0edff", dash="#c7c1ed", scroll="#c8cbdc",
        green="#168572", blue="#2464bd", button="#654bdf", code="#f6f7fb",
    )


def stylesheet(p):
    return f"""
    QWidget {{ background:transparent; color:{p.text}; font-family:"Segoe UI", "Helvetica Neue", sans-serif; font-size:14px; }}
    QWidget#window {{ background:{p.bg}; }}
    QToolTip {{ background:{p.panel}; color:{p.ink}; padding:5px; border:1px solid {p.border}; }}
    QFrame#top {{ background:{p.panel}; border-bottom:1px solid {p.border}; }}
    QFrame#bottom {{ background:{p.panel}; border-top:1px solid {p.border}; }}
    QFrame#panel {{ background:{p.panel}; border:1px solid {p.border}; border-radius:14px; }}
    QFrame#drop {{ background:{p.panel}; border:2px dashed {p.dash}; border-radius:20px; }}
    QFrame#drop[over="true"] {{ background:{p.soft}; border-color:{p.accent}; }}
    QFrame#divider {{ background:{p.border}; }}
    QLabel#brand {{ font-size:18px; font-weight:650; color:{p.ink}; }}
    QLabel#hero {{ font-size:29px; font-weight:700; color:{p.ink}; }}
    QLabel#subtitle {{ font-size:16px; color:{p.muted}; }}
    QLabel#title {{ font-size:16px; font-weight:650; color:{p.ink}; }}
    QLabel#hint {{ color:{p.muted}; font-size:13px; }}
    QLabel#stat {{ font-size:14px; font-weight:550; }}
    QLabel#count {{ background:{p.soft}; color:{p.accent}; border-radius:9px; font-size:12px; font-weight:600; padding:2px 8px; }}
    QPushButton {{ padding:0 15px; border:1px solid {p.border}; border-radius:8px;
        background:{p.panel}; font-weight:600; color:{p.ink}; }}
    QPushButton:hover {{ background:{p.shade}; }}
    QPushButton:pressed {{ background:{p.hover}; }}
    QPushButton:focus, QLineEdit:focus {{ border:1px solid {p.accent}; }}
    QPushButton#primary {{ background:{p.button}; color:white; border:0; }}
    QPushButton#primary:hover {{ background:#7963ef; }}
    QPushButton#primary:pressed {{ background:#5741c5; }}
    QPushButton#primary:focus {{ border:2px solid #aa9dff; }}
    QPushButton#primary:disabled {{ background:{p.scroll}; color:{p.panel}; }}
    QPushButton:disabled {{ color:{p.muted}; }}
    QPushButton#quick {{ padding:0 10px; font-size:13px; }}
    QPushButton#tool {{ padding:0; border:0; background:transparent; }}
    QPushButton#tool:hover, QPushButton#tool:focus {{ background:{p.hover}; }}
    QFrame#tabs {{ background:{p.shade}; border-radius:8px; }}
    QPushButton#tab {{ font-size:13px; border:none; background:transparent; padding:0 11px; color:{p.muted}; border-radius:6px; }}
    QPushButton#tab:hover {{ color:{p.ink}; }}
    QPushButton#tab:checked {{ background:{p.panel}; color:{p.accent}; border:1px solid {p.border}; }}
    QLineEdit {{ background:{p.shade}; border:1px solid {p.border}; padding:0 8px; border-radius:7px; color:{p.ink}; }}
    QTreeWidget, QTextBrowser {{ background:transparent; outline:none; border:none; }}
    QTreeWidget::item {{ height:32px; border-radius:5px; padding:0 3px; }}
    QTreeWidget::item:hover {{ background:{p.shade}; }}
    QTreeWidget::item:selected {{ background:{p.soft}; color:{p.accent}; }}
    QCheckBox {{ spacing:8px; font-size:13px; font-weight:500; }}
    QCheckBox:disabled {{ color:{p.muted}; }}
    QCheckBox:focus {{ color:{p.accent}; }}
    QTreeWidget::indicator, QCheckBox::indicator {{ width:18px; height:18px; }}
    QScrollBar {{ background:transparent; border:none; width:10px; height:10px; }}
    QScrollBar::handle {{ background:{p.scroll}; border-radius:4px; min-height:28px; min-width:28px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width:0; height:0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background:transparent; }}
    QSplitter::handle {{ background:transparent; }}
    QProgressBar {{ border:none; border-radius:2px; background:{p.soft}; }}
    QProgressBar::chunk {{ background:{p.accent}; border-radius:2px; }}
    """
