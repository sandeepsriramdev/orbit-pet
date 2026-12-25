"""Original animated robot artwork; rendered with Qt primitives, no external assets."""
import math
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QLinearGradient, QRadialGradient, QPainterPath


def gradient(x1, y1, x2, y2, *stops):
    g = QLinearGradient(x1, y1, x2, y2)
    for position, color in stops:
        g.setColorAt(position, QColor(color))
    return g


def draw_robot(p: QPainter, width: float, height: float, phase: float, mood: str = "idle"):
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    scale = min(width / 200, height / 210)
    p.translate((width - 200*scale)/2, (height - 210*scale)/2)
    p.scale(scale, scale)
    p.setPen(Qt.PenStyle.NoPen)
    shadow = QRadialGradient(100, 189, 66)
    shadow.setColorAt(0, QColor(5, 15, 30, 120))
    shadow.setColorAt(1, QColor(5, 15, 30, 0))
    p.setBrush(shadow)
    p.drawEllipse(QRectF(34, 177, 132, 24))
    bob = math.sin(phase * 2.2) * (4 if mood != "sleep" else 1)
    p.translate(0, bob)
    accent = {"happy": "#6fffe1", "thinking": "#bd9cff", "alert": "#ffbf70",
              "sleep": "#a9b9df", "talk": "#7ef3ff", "listening": "#ffadcf"}.get(mood, "#7ce9ee")

    def rounded(x, y, w, h, r, brush, outline=None):
        p.setBrush(QColor(brush) if isinstance(brush, str) else brush)
        p.setPen(QPen(QColor(outline), 1.6) if outline else Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(x,y,w,h), r,r)

    def ellipse(x,y,w,h,color):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(color))
        p.drawEllipse(QRectF(x,y,w,h))

    # Floating side fins, body and feet
    for x, sign in [(38,-1),(143,1)]:
        p.save()
        p.translate(x+10,132)
        p.rotate(sign*(17+math.sin(phase*3)*6))
        rounded(-12,-11,24,40,12,gradient(-12,0,12,25,(0,"#eff7fc"),(1,"#899fb6")), "#56728d")
        p.restore()
    rounded(56,119,88,59,26,gradient(56,120,141,179,(0,"#f9fdff"),(.5,"#ccdce9"),(1,"#8199b2")),"#607d99")
    rounded(73,165,24,13,6,"#7891a8")
    rounded(103,165,24,13,6,"#7891a8")
    rounded(82,136,36,24,11,"#1b364a")
    ellipse(94,142,12,12,accent)
    # Antenna
    p.setPen(QPen(QColor("#acc6d5"), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(QPointF(100,36),QPointF(107,18))
    ellipse(99,9,16,16,"#345367")
    ellipse(102,12,10,10,accent)
    # Helmet & ears
    rounded(20,60,25,47,12,"#7b9aad","#476578")
    rounded(155,60,25,47,12,"#7b9aad","#476578")
    rounded(26,71,8,25,4,accent)
    rounded(166,71,8,25,4,accent)
    rounded(34,33,132,100,34,gradient(34,33,166,133,(0,"#ffffff"),(.48,"#deedf5"),(1,"#92aabd")),"#68879e")
    rounded(43,42,114,83,26,"#233b52")
    rounded(49,48,102,70,23,gradient(49,48,151,118,(0,"#0b1d30"),(1,"#163c51")))
    # Reflective visor stripe
    path = QPainterPath(QPointF(60,52))
    path.cubicTo(77,48,109,50,136,53)
    p.setPen(QPen(QColor(164,222,234,55),3,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
    p.drawPath(path)
    blink = phase % 5.3 > 5.12
    if blink or mood == "sleep":
        p.setPen(QPen(QColor(accent),4,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        for x in [78,122]:
            p.drawLine(QPointF(x-9,83),QPointF(x+9,83))
    elif mood == "happy":
        p.setPen(QPen(QColor(accent),5,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        for x in [78,122]:
            path = QPainterPath(QPointF(x-10,84))
            path.quadTo(x,67,x+10,84)
            p.drawPath(path)
    else:
        for x in [78,122]:
            glow = QRadialGradient(x,80,17)
            glow.setColorAt(0,QColor(accent))
            glow.setColorAt(1,QColor(85,220,240,0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(glow)
            p.drawEllipse(QRectF(x-17,63,34,34))
            rounded(x-6,70,12,22,6,accent)
    if mood in {"talk","listening"}:
        h = 5+abs(math.sin(phase*12))*8
        ellipse(94,99-h/2,12,h,accent)
    elif mood == "thinking":
        for i in range(3):
            ellipse(91+i*7,101,4,4,accent if int(phase*4)%3==i else "#4f748b")
    else:
        p.setPen(QPen(QColor(accent),2.4,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        path = QPainterPath(QPointF(93,98))
        path.quadTo(100,105,107,98)
        p.drawPath(path)
    p.restore()
