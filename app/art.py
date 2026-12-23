"""Small vector assets, drawn at the display's scale by Qt."""

from functools import lru_cache

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QProxyStyle, QStyle


PATHS = {
    "open": "M3 17V6a2 2 0 012-2h5l2 3h7a2 2 0 012 2 M3 18l3-7h16l-3 8a2 2 0 01-2 1H5a2 2 0 01-2-2Z",
    "folder": "M3 18V6a2 2 0 012-2h5l2 3h7a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2Z",
    "file": "M5 3h9l5 5v13H5Z M14 3v6h5 M9 13h6 M9 17h4",
    "code": "M7 7l-5 5 5 5 M17 7l5 5-5 5 M14 4l-4 16",
    "search": "M10 3a7 7 0 100 14 7 7 0 100-14 M15 15l6 6",
    "refresh": "M20 5v5h-5 M4 19v-5h5 M20 10a8.3 8.3 0 00-15-3 M4 14a8.3 8.3 0 0015 3",
    "copy": "M10 9h9a2 2 0 012 2v9a2 2 0 01-2 2h-9a2 2 0 01-2-2v-9a2 2 0 012-2Z M15 5V4a2 2 0 00-2-2H4a2 2 0 00-2 2v9a2 2 0 002 2h1",
    "save": "M12 3v12 M7 10l5 5 5-5 M4 15v4a2 2 0 002 2h12a2 2 0 002-2v-4",
    "disk": "M5 3h11l5 5v11a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2Z M8 3v6h7V3 M7 21v-8h10v8",
    "check": "M4 12l5 5L20 6",
    "sun": "M12 7a5 5 0 100 10 5 5 0 100-10 M12 2v2 M12 20v2 M2 12h2 M20 12h2 M5 5l1 1 M18 18l1 1 M5 19l1-1 M18 6l1-1",
    "moon": "M21 14A9 9 0 0110 3 9.1 9.1 0 1021 14Z",
    "shield": "M12 2l8 3v6q0 7-8 11-8-4-8-11V5Z M8.5 11.5l2.5 2.5 5-5",
    "lines": "M4 5h16 M4 10h11 M4 15h16 M4 20h8",
    "tokens": "M12 2l10 5-10 5L2 7Z M2 12l10 5 10-5 M2 17l10 5 10-5",
    "preview": "M2 12q10-15 20 0-10 15-20 0Z M12 9a3 3 0 100 6 3 3 0 100-6",
}

LOGO = """<rect x="0" y="0" width="24" height="24" rx="6" fill="#6851e8"/>
<path d="M7.5 7.8L3.7 12l3.8 4.2 M16.5 7.8l3.8 4.2-3.8 4.2 M13.5 5.8l-3 12.4"
stroke="white" fill="none" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"/>"""


def render(svg: str, width: int, height: int) -> QPixmap:
    image = QPixmap(width * 2, height * 2)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    image.setDevicePixelRatio(2)
    return image


@lru_cache(maxsize=128)
def icon(name, color="#ffffff", size=18):
    body = LOGO if name == "logo" else (
        f'<path d="{PATHS[name]}" stroke="{color}" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
    )
    pixmap = render(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{body}</svg>', size, size)
    result = QIcon(pixmap)
    result.addPixmap(pixmap, QIcon.Mode.Disabled)
    return result


def illustration(dark):
    orbit = "#454060" if dark else "#d7d1fc"
    return render(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 182">
      <defs>
        <linearGradient id="back" x2="0" y2="1">
          <stop stop-color="#977ffc"/><stop offset="1" stop-color="#5942d6"/>
        </linearGradient>
        <linearGradient id="front" x1="0" y1="0" x2="0.35" y2="1">
          <stop stop-color="#ad9aff"/><stop offset="1" stop-color="#6a52e9"/>
        </linearGradient>
      </defs>
      <ellipse cx="160" cy="161" rx="101" ry="7" fill="#7356d7" opacity=".12"/>
      <ellipse cx="160" cy="98" rx="145" ry="39" transform="rotate(-13 160 98)"
        fill="none" stroke="{orbit}" stroke-width="1.5" stroke-dasharray="4 5"/>
      <circle cx="24" cy="145" r="4" fill="#9d8aff"/><circle cx="283" cy="66" r="3" fill="#9985fb"/>
      <path d="M46 47q10 0 10-11 0 11 11 11-11 0-11 11 0-11-10-11
        M254 29q7 0 7-8 0 8 8 8-8 0-8 8 0-8-7-8" fill="#9f88fc"/>
      <path d="M260 129q10 0 10-11 0 11 11 11-11 0-11 11 0-11-10-11" fill="#44c2af"/>
      <path d="M77 143L65 56Q64 45 76 45h50l16 16h79q10 0 11 10l9 76Z" fill="url(#back)"/>
      <g transform="rotate(-10 150 86)">
        <rect x="100" y="33" width="103" height="101" rx="9" fill="#e1dcff" stroke="#bcaeff"/>
        <path d="M111 48h36M111 57h22" stroke="#ac9aef" stroke-width="4" stroke-linecap="round"/>
      </g>
      <g transform="rotate(8 170 80)">
        <rect x="128" y="17" width="91" height="115" rx="9" fill="#fff" stroke="#d7d1ff" stroke-width="1.5"/>
        <path d="M141 35h43M141 46h60M141 57h51M141 68h34M141 79h56"
          stroke="#c3b9fb" stroke-width="5" stroke-linecap="round"/>
        <path d="M141 35h22M141 57h13" stroke="#7865eb" stroke-width="5" stroke-linecap="round"/>
        <path d="M169 68h22" stroke="#45c5b6" stroke-width="5" stroke-linecap="round"/>
      </g>
      <path d="M80 91Q81 80 94 80h149q11 0 8 12l-15 55q-3 11-16 11H92q-15 0-14-14Z"
        fill="url(#front)" stroke="#aa99ff" stroke-width="1.3"/>
      <path d="M151 109l-11 10 11 10M177 109l11 10-11 10M168 104l-8 30"
        fill="none" stroke="#fff" stroke-width="4.4" stroke-linecap="round" stroke-linejoin="round"/>
    </svg>""", 290, 165)


class Controls(QProxyStyle):
    """Keep native tree and checkbox behavior with matching indicators."""
    dark = False

    def drawPrimitive(self, element, opt, painter, widget=None):
        pe = QStyle.PrimitiveElement
        state = QStyle.StateFlag
        if element == pe.PE_IndicatorBranch:
            if opt.state & state.State_Children:
                center = opt.rect.center()
                painter.save()
                painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                painter.setPen(QPen(QColor("#9393aa"), 1.6))
                painter.translate(center)
                if opt.state & state.State_Open:
                    painter.rotate(90)
                painter.drawLine(-1, -4, 3, 0)
                painter.drawLine(3, 0, -1, 4)
                painter.restore()
        elif element in (pe.PE_IndicatorItemViewItemCheck, pe.PE_IndicatorCheckBox):
            checked = opt.state & (state.State_On | state.State_NoChange)
            fill = "#856dff" if self.dark else "#6952e7"
            border = "#66697c" if self.dark else "#b1b5c5"
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.translate(opt.rect.center())
            painter.setPen(QPen(QColor(fill if checked else border), 1.3))
            if checked:
                painter.setBrush(QColor(fill))
            painter.drawRoundedRect(-7, -7, 15, 15, 4, 4)
            if checked:
                painter.setPen(QPen(QColor("white"), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                if opt.state & state.State_NoChange:
                    painter.drawLine(-3, 1, 4, 1)
                else:
                    painter.drawLine(-3, 0, 0, 3)
                    painter.drawLine(0, 3, 5, -2)
            painter.restore()
        else:
            super().drawPrimitive(element, opt, painter, widget)
