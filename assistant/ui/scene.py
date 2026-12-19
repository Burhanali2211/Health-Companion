"""Chillai Kalan at dawn on the Dal: snow mountains, deodars, the frozen lake, houseboats, a shikara and chinars.

Everything is painted once per window size and then only copied to the screen, so detail costs the Pi nothing
while the app runs. The same seed gives the same picture every time.
"""

import math
import random

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF,
                         QRadialGradient)
from PyQt6.QtWidgets import QWidget

HORIZON = .67  # the far shore, as a share of the height


def _gradient(y0, y1, *stops) -> QLinearGradient:
    g = QLinearGradient(0, y0, 0, y1)
    for at, colour in stops:
        g.setColorAt(at, QColor(colour))
    return g


def _polygon(p, fill, points):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(fill if isinstance(fill, (QLinearGradient, QColor)) else QColor(fill))
    p.drawPolygon(QPolygonF([QPointF(*point) for point in points]))


def _ridge(rng, points, rough, depth=6):
    """A jagged skyline through the summits: split every stretch and nudge the middle, again and again."""
    for _ in range(depth):
        finer = [points[0]]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            finer += [((x0 + x1) / 2, (y0 + y1) / 2 + rng.uniform(-rough, rough)), (x1, y1)]
        points, rough = finer, rough * .55
    return points


def _range(p, rng, w, base, summits, height, rock, snow, shade, gullies):
    line = _ridge(rng, [(x * w, base - up * height) for x, up in summits], height * .1)
    path = QPainterPath(QPointF(line[0][0], base))
    for point in line:
        path.lineTo(*point)
    path.lineTo(line[-1][0], base)
    path.closeSubpath()
    top = min(y for _, y in line)
    p.save()
    p.setClipPath(path)
    p.fillRect(QRectF(0, top, w, base - top), _gradient(top, base, (0, snow), (.55, snow), (1, rock)))
    for x, up in summits[1:-1]:  # the side of each summit that the dawn does not reach
        px, py = x * w, base - up * height
        if up < .45:
            continue
        flank = [(px, py)]
        for i in range(1, 9):
            flank.append((px + rng.uniform(-9, 9) + i * 2, py + i * (base - py) / 8))
        flank += [(px + up * height * .9, base), (px + up * height * .55, py + (base - py) * .45)]
        _polygon(p, QColor(shade), flank)
    for i in range(3, len(line) - 3, 3):  # rock showing in the gullies
        x, y = line[i]
        if rng.random() > gullies:
            continue
        length = rng.uniform(.18, .55) * (base - y)
        drift = rng.uniform(-.45, .45)
        colour = QColor(rock)
        colour.setAlpha(rng.randint(90, 180))
        _polygon(p, colour, [(x, y + 3), (x + drift * length + rng.uniform(1, 5), y + length * .55),
                             (x + drift * length * 1.6, y + length), (x + drift * length - 3, y + length * .5)])
    p.restore()
    p.setPen(QPen(QColor(255, 228, 224, 190), 1.4))  # first light along the crest
    p.setBrush(Qt.BrushStyle.NoBrush)
    for a, b in zip(line, line[1:]):
        if b[1] < a[1]:
            p.drawLine(QPointF(*a), QPointF(*b))


def _deodar(p, x, foot, tall, dark, snow=True):
    tiers = 6
    for i in range(tiers):
        y = foot - tall * .1 - i * tall * .9 / tiers
        half = tall * .26 * (1 - i / (tiers + .6))
        rise = tall * .3
        _polygon(p, dark, [(x - half, y), (x, y - rise), (x + half, y), (x, y - rise * .25)])
        if snow:
            _polygon(p, QColor(240, 246, 252, 210),
                     [(x - half * .8, y - rise * .18), (x, y - rise), (x + half * .5, y - rise * .42),
                      (x, y - rise * .62)])


def _houseboat(p, x, y, s):
    """A carved doonga-style houseboat: hull, balcony, lit windows and snow on the roof."""
    _polygon(p, "#4A3428", [(x, y), (x + 12 * s, y + 15 * s), (x + 118 * s, y + 15 * s), (x + 134 * s, y - 3 * s)])
    p.fillRect(QRectF(x + 8 * s, y - 3 * s, 118 * s, 5 * s), QColor("#8A6246"))
    p.fillRect(QRectF(x + 18 * s, y - 31 * s, 96 * s, 28 * s), _gradient(y - 31 * s, y, (0, "#6E4A34"), (1, "#93664A")))
    for i in range(7):
        wx = x + (22 + i * 13) * s
        glow = QRadialGradient(wx + 4 * s, y - 16 * s, 13 * s)
        glow.setColorAt(0, QColor(255, 190, 90, 150))
        glow.setColorAt(1, QColor(255, 190, 90, 0))
        p.setBrush(glow)
        p.drawEllipse(QPointF(wx + 4 * s, y - 16 * s), 13 * s, 13 * s)
        window = QPainterPath()
        window.addRoundedRect(QRectF(wx, y - 24 * s, 8 * s, 16 * s), 4 * s, 4 * s)
        p.fillPath(window, _gradient(y - 24 * s, y - 8 * s, (0, "#FFE3A3"), (1, "#F2A14E")))
    p.setPen(QPen(QColor("#4A3428"), max(1.0, s)))
    for i in range(20):  # the balcony rail
        p.drawLine(QPointF(x + (14 + i * 5.4) * s, y - 3 * s), QPointF(x + (14 + i * 5.4) * s, y - 9 * s))
    p.drawLine(QPointF(x + 13 * s, y - 9 * s), QPointF(x + 118 * s, y - 9 * s))
    _polygon(p, "#5B3B2B", [(x + 10 * s, y - 29 * s), (x + 28 * s, y - 45 * s), (x + 104 * s, y - 45 * s),
                            (x + 122 * s, y - 29 * s)])
    roof = QPainterPath(QPointF(x + 9 * s, y - 31 * s))
    roof.quadTo(x + 22 * s, y - 50 * s, x + 34 * s, y - 49 * s)
    roof.lineTo(x + 100 * s, y - 49 * s)
    roof.quadTo(x + 112 * s, y - 50 * s, x + 123 * s, y - 31 * s)
    roof.quadTo(x + 66 * s, y - 39 * s, x + 9 * s, y - 31 * s)
    p.fillPath(roof, QColor("#FBFDFF"))
    p.fillRect(QRectF(x + 88 * s, y - 58 * s, 6 * s, 10 * s), QColor("#4A3428"))
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(7):  # kangri warmth inside: smoke from the chimney
        p.setBrush(QColor(255, 255, 255, 110 - i * 14))
        p.drawEllipse(QPointF(x + (91 + i * 6) * s, y - (62 + i * 8) * s), (3.5 + i * 1.6) * s, (3 + i * 1.2) * s)


def _shikara(p, x, y, s):
    """A slim boat with a red-curtained canopy and a boatman in a pheran."""
    hull = QPainterPath(QPointF(x, y - 7 * s))
    hull.quadTo(x + 18 * s, y + 6 * s, x + 55 * s, y + 6 * s)
    hull.quadTo(x + 96 * s, y + 6 * s, x + 116 * s, y - 9 * s)
    hull.quadTo(x + 82 * s, y - 1 * s, x + 55 * s, y - 1 * s)
    hull.quadTo(x + 26 * s, y - 1 * s, x, y - 7 * s)
    p.fillPath(hull, QColor("#3B2A26"))
    for px in (38, 76):
        p.fillRect(QRectF(x + px * s, y - 25 * s, 2 * s, 25 * s), QColor("#3B2A26"))
    _polygon(p, "#A9423F", [(x + 39 * s, y - 24 * s), (x + 47 * s, y - 24 * s), (x + 42 * s, y - 3 * s),
                            (x + 39 * s, y - 3 * s)])
    _polygon(p, "#A9423F", [(x + 76 * s, y - 24 * s), (x + 68 * s, y - 24 * s), (x + 73 * s, y - 3 * s),
                            (x + 76 * s, y - 3 * s)])
    _polygon(p, "#C25A4E", [(x + 32 * s, y - 23 * s), (x + 43 * s, y - 31 * s), (x + 71 * s, y - 31 * s),
                            (x + 83 * s, y - 23 * s)])
    _polygon(p, "#FBFDFF", [(x + 40 * s, y - 29 * s), (x + 45 * s, y - 34 * s), (x + 69 * s, y - 34 * s),
                            (x + 74 * s, y - 29 * s)])
    _polygon(p, "#4F5A78", [(x + 90 * s, y - 2 * s), (x + 95 * s, y - 20 * s), (x + 101 * s, y - 20 * s),
                            (x + 107 * s, y - 4 * s)])
    p.setBrush(QColor("#D9A27F"))
    p.drawEllipse(QPointF(x + 98 * s, y - 24 * s), 3.6 * s, 3.6 * s)
    p.fillRect(QRectF(x + 94 * s, y - 29 * s, 8 * s, 3 * s), QColor("#7D2F36"))
    p.setPen(QPen(QColor("#3B2A26"), 1.6 * s))
    p.drawLine(QPointF(x + 93 * s, y - 16 * s), QPointF(x + 120 * s, y + 8 * s))
    p.setPen(Qt.PenStyle.NoPen)


def _chinar(p, rng, x, y, length, angle, width):
    """A bare winter chinar with snow lying along its branches."""
    end = (x + math.cos(angle) * length, y + math.sin(angle) * length)
    bend = ((x + end[0]) / 2 + rng.uniform(-.12, .12) * length, (y + end[1]) / 2 + rng.uniform(-.08, .08) * length)
    limb = QPainterPath(QPointF(x, y))
    limb.quadTo(QPointF(*bend), QPointF(*end))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor("#4A3F45"), width, cap=Qt.PenCapStyle.RoundCap))
    p.drawPath(limb)
    if width > 1.8 and abs(math.cos(angle)) > .25:
        p.setPen(QPen(QColor(248, 251, 255, 230), max(1.0, width * .34), cap=Qt.PenCapStyle.RoundCap))
        p.drawPath(limb.translated(0, -width * .42))
    if length < 9:
        return
    for turn, shrink, thin in ((rng.uniform(-.75, -.3), .74, .66), (rng.uniform(.25, .7), .68, .58)):
        _chinar(p, rng, *end, length * shrink, angle + turn, max(.7, width * thin))


def _land(p, rng, w, h):
    """Sky, mountains and the far shore: everything the lake can mirror."""
    horizon = h * HORIZON
    p.fillRect(QRectF(0, 0, w, horizon), _gradient(0, horizon, (0, "#C3D6EC"), (.45, "#DFE8F4"), (.75, "#F6E3E2"),
                                                   (1, "#F8D9C9")))
    sun = QRadialGradient(w * .72, horizon * .52, h * .36)
    sun.setColorAt(0, QColor(255, 236, 205, 210))
    sun.setColorAt(1, QColor(255, 236, 205, 0))
    p.fillRect(QRectF(0, 0, w, horizon), sun)
    _range(p, rng, w, horizon, ((0, .42), (.1, .74), (.2, .46), (.31, .96), (.42, .55), (.5, .7), (.6, .44),
                                (.72, .9), (.83, .52), (.92, .78), (1, .5)), h * .36,
           "#9FB1CF", "#F7F9FF", QColor(122, 142, 184, 120), .5)
    p.fillRect(QRectF(0, horizon - h * .13, w, h * .13), _gradient(horizon - h * .13, horizon,
                                                                  (0, QColor(248, 232, 232, 0)),
                                                                  (1, QColor(248, 232, 232, 190))))
    _range(p, rng, w, horizon, ((0, .7), (.12, .42), (.24, .62), (.36, .26), (.5, .34), (.64, .24), (.76, .55),
                                (.88, .36), (1, .72)), h * .22,
           "#56688C", "#D9E3F2", QColor(58, 74, 112, 110), .85)
    for i in range(int(w / 7)):  # a deodar wood along the shore
        x = i * 7 + rng.uniform(-4, 4)
        thick = .55 + .45 * abs(math.sin(x / w * 7.3))
        _deodar(p, x, horizon + rng.uniform(-1, 3), h * rng.uniform(.028, .062) * thick,
                QColor(rng.choice(("#33475F", "#3C5270", "#2B3D54"))), snow=rng.random() < .7)
    p.fillRect(QRectF(0, horizon - 2, w, 7), QColor("#EEF3FA"))


def paint(p: QPainter, w: int, h: int):
    rng = random.Random(40)  # forty days of Chillai Kalan
    horizon = int(h * HORIZON)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    land = QPixmap(w, horizon + 5)
    q = QPainter(land)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.setPen(Qt.PenStyle.NoPen)
    _land(q, rng, w, h)
    q.end()
    p.drawPixmap(0, 0, land)

    top = horizon + 5  # the lake, a still mirror with a skin of ice
    p.fillRect(QRectF(0, top, w, h - top), _gradient(top, h, (0, "#B7C9E2"), (1, "#8FA9CB")))
    p.save()
    p.setOpacity(.42)
    p.translate(0, top * 2)
    p.scale(1, -1)
    p.drawPixmap(0, 0, land)
    p.restore()
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(140):
        x, y = rng.uniform(-40, w), top + rng.random() ** 1.3 * (h - top)
        p.fillRect(QRectF(x, y, rng.uniform(14, 80), rng.uniform(.8, 1.8)),
                   QColor(255, 255, 255, rng.randint(40, 140)))
    for i in range(26):  # floes near the near bank
        x, y = rng.uniform(0, w), top + (h - top) * rng.uniform(.5, .98)
        p.setBrush(QColor(236, 244, 252, rng.randint(90, 170)))
        p.drawEllipse(QPointF(x, y), rng.uniform(12, 38), rng.uniform(2, 5))

    scale = max(.75, min(1.5, w / 960))
    for x, dy, s, alpha in ((.45, .03, .62, .3), (.6, .052, .92, .34), (.76, .035, .72, .3)):
        bx, by = x * w, top + h * dy
        p.save()  # its warm reflection first
        p.setOpacity(alpha)
        p.translate(0, (by + 15 * s * scale) * 2)
        p.scale(1, -1)
        _houseboat(p, bx, by, s * scale)
        p.restore()
        p.setPen(Qt.PenStyle.NoPen)
        _houseboat(p, bx, by, s * scale)
    _shikara(p, w * .2, top + h * .1, scale)
    p.setBrush(QColor(72, 88, 120, 70))
    p.drawEllipse(QPointF(w * .2 + 60 * scale, top + h * .1 + 11 * scale), 55 * scale, 3 * scale)

    for side, x in ((1, -w * .01), (-1, w * 1.01)):  # a chinar leaning in from each bank
        _chinar(p, rng, x, h * .93, h * .17, -math.pi / 2 + side * .16, h * .022)
        _chinar(p, rng, x, h * .66, h * .11, -math.pi / 2 + side * .8, h * .011)
    p.setPen(Qt.PenStyle.NoPen)
    for side in (0, 1):  # snow banks
        bank = QPainterPath(QPointF(side * w, h * .87))
        bank.cubicTo(w * abs(side - .07), h * .86, w * abs(side - .11), h * .97, w * abs(side - .24), h)
        bank.lineTo(side * w, h)
        bank.closeSubpath()
        p.fillPath(bank, _gradient(h * .86, h, (0, "#FFFFFF"), (1, "#DCE7F4")))
    for i in range(240):  # falling snow, a few flakes close to the eye
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.choice((1, 1, 1.4, 1.8, 2.4))
        p.setBrush(QColor(255, 255, 255, rng.randint(130, 230)))
        p.drawEllipse(QPointF(x, y), r, r)
    for i in range(16):
        x, y, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(3, 5.5)
        soft = QRadialGradient(x, y, r)
        soft.setColorAt(0, QColor(255, 255, 255, 220))
        soft.setColorAt(1, QColor(255, 255, 255, 0))
        p.setBrush(soft)
        p.drawEllipse(QPointF(x, y), r, r)


_pictures: dict[tuple[int, int], QPixmap] = {}


def picture(width: int, height: int) -> QPixmap:
    """The painted scene for this size, made once and kept."""
    key = (max(1, width), max(1, height))
    if key not in _pictures:
        if len(_pictures) > 2:
            _pictures.clear()
        made = QPixmap(*key)
        q = QPainter(made)
        paint(q, *key)
        q.end()
        _pictures[key] = made
    return _pictures[key]


class Scene(QWidget):
    """The background of the whole window."""

    def paintEvent(self, _):
        p = QPainter(self)
        p.drawPixmap(0, 0, picture(self.width(), self.height()))
