"""The exercise demonstrator: a figure drawn live, so there is no video to load or stutter."""

import math

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPainterPathStroker, QPen, \
    QPixmap, QPolygonF
from PyQt6.QtWidgets import QSizePolicy, QWidget

from .widgets import PAPER

SKIN, SKIN_SHADE, HAIR, FEATURE = "#F6C09C", "#E29E7C", "#3B2320", "#33201E"
IRIS, LIP, NAIL = "#4A2A1E", "#B8455A", "#FFDCCD"
SHIRT, SLEEVE, SHIRT_DARK, TRIM = "#17857F", "#1F9C93", "#126C68", "#FFD166"
TROUSERS, TROUSERS_FAR, SHOE, SOLE = "#3D5A80", "#2F4766", "#8A4B38", "#F3E9DC"
CHAIR, CHAIR_EDGE, CAP = "#E7B989", "#C99562", "#E4576B"
HEAD_SIZE = 1.12  # a big head reads as a friendly character and shows the neck moves
NECK = 27.0  # the head is always this far from the neck, whatever the pose says

# Resting poses on a 200 x 210 canvas.
_REST = {
    "front": {"head": (100, 35), "tilt": 0, "look": 0, "neck": (100, 62), "ls": (76, 70), "rs": (124, 70),
              "le": (62, 104), "lh": (76, 134), "re": (138, 104), "rh": (124, 134), "hip": (100, 134),
              "lk": (74, 152), "lf": (74, 200), "rk": (126, 152), "rf": (126, 200)},
    "side": {"head": (104, 36), "neck": (100, 62), "mid": (95, 98), "hip": (92, 136), "elbow": (102, 102),
             "hand": (128, 130), "knee": (146, 140), "foot": (148, 200), "toe": (166, 202)},
    "face": {"pupil": (0, 0), "lids": 0, "palms": 0},
    "hand": {"curl": 0, "turn": 0},
}
# (joint, the joint it swings from), parents first
LIMBS = {"front": (("ls", "le"), ("le", "lh"), ("rs", "re"), ("re", "rh"),
                   ("hip", "lk"), ("lk", "lf"), ("hip", "rk"), ("rk", "rf")),
         "side": (("neck", "elbow"), ("elbow", "hand"), ("hip", "knee"), ("knee", "foot"), ("foot", "toe")),
         "face": (), "hand": ()}
# circling movements run on without stopping; all others arrive, hold a moment, then return
FLOWING = {"Shoulder rolls", "Ankle circles", "Wrist circles", "Arm raises"}
HOLD_POSE, FLOW_POSE = 2.4, 1.3  # seconds from one position to the next
MOVING = .72  # the part of HOLD_POSE spent moving; the rest is the hold


def _angle(value, near):
    """The same direction, written as the number closest to `near`, so a limb takes the short way."""
    return near + (value - near + math.pi) % math.tau - math.pi


def pose(move, seconds: float) -> dict:
    """The position at this moment. Limbs turn about their joints, so they never stretch."""
    frames = [{**_REST[move.figure], **frame} for frame in move.frames]
    limbs = LIMBS[move.figure]
    flowing = move.name in FLOWING
    index, part = divmod(seconds / (FLOW_POSE if flowing else HOLD_POSE), 1)
    near = [frames[(int(index) + step) % len(frames)] for step in (-1, 0, 1, 2)]
    t = min(part / MOVING, 1.0)
    ease = t * t * t * (t * (t * 6 - 15) + 10)  # starts and stops gently

    def mix(values):
        if isinstance(values[0], tuple):
            return tuple(mix([v[i] for v in values]) for i in (0, 1))
        a, b, c, d = values
        if not flowing:
            return b + (c - b) * ease
        t, t2, t3 = part, part * part, part * part * part  # a smooth curve through every position
        return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (3 * b - a - 3 * c + d) * t3)

    at = {key: mix([f[key] for f in near]) for key in near[0]}
    for parent, child in limbs:
        offsets = [(f[child][0] - f[parent][0], f[child][1] - f[parent][1]) for f in near]
        angles = [math.atan2(y, x) for x, y in offsets]
        angles[0] = _angle(angles[0], angles[1])
        angles[2] = _angle(angles[2], angles[1])
        angles[3] = _angle(angles[3], angles[2])
        angle, length = mix(angles), mix([math.hypot(*o) for o in offsets])
        at[child] = (at[parent][0] + math.cos(angle) * length, at[parent][1] + math.sin(angle) * length)
    return at


def head_position(neck, head) -> tuple[float, float]:
    """Keep the head on the neck: same direction as the pose, fixed distance."""
    dx, dy = head[0] - neck[0], head[1] - neck[1]
    length = math.hypot(dx, dy) or 1.0
    return neck[0] + dx / length * NECK, neck[1] + dy / length * NECK



def scenery(p: QPainter, box: QRectF):
    """Snow hills under a pale winter sky."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    clip = QPainterPath()
    clip.addRoundedRect(box, 16, 16)
    p.setClipPath(clip)
    sky = QLinearGradient(box.topLeft(), box.bottomLeft())
    sky.setColorAt(0, QColor("#CFEAF4"))
    sky.setColorAt(1, QColor("#F1F9FC"))
    p.fillRect(box, sky)
    x, y, w, h = box.x(), box.y(), box.width(), box.height()
    p.setPen(Qt.PenStyle.NoPen)
    for colour, peaks in (("#BBDCEA", ((0, .66), (.18, .42), (.34, .6), (.56, .34), (.78, .58), (.9, .46), (1, .56))),
                          ("#FFFFFF", ((0, .84), (.25, .76), (.5, .86), (.76, .77), (1, .85)))):
        p.setBrush(QColor(colour))
        p.drawPolygon(QPolygonF([QPointF(x, y + h)] + [QPointF(x + a * w, y + b * h) for a, b in peaks]
                                + [QPointF(x + w, y + h)]))
    for i in range(1, 15):
        p.setBrush(QColor(66, 130, 164, 60))
        p.drawEllipse(QPointF(x + (i * .618 % 1) * w, y + (i * .755 % 1) * h * .7), 2.2, 2.2)
    p.restore()


WHOLE = QRectF(-12, -7, 224, 224)  # the canvas with the figure from cap to boots
_VIEWS: dict[str, QRectF] = {}


def view(move) -> QRectF:
    """The part of the picture worth showing: close on the head or the upper body when the legs
    have nothing to do, the whole figure when they do."""
    if move.name in _VIEWS:
        return _VIEWS[move.name]
    if move.figure not in ("front", "side"):
        return WHOLE
    step = FLOW_POSE if move.name in FLOWING else HOLD_POSE
    ways = [pose(move, step * len(move.frames) * i / 80) for i in range(80)]

    def travel(name):
        return max(math.dist(ways[0][name], w[name]) for w in ways)

    legs = ("lk", "lf", "rk", "rf") if move.figure == "front" else ("hip", "knee", "foot", "toe")
    hands = ("lh", "rh") if move.figure == "front" else ("hand",)
    if max(map(travel, legs)) > 4:
        _VIEWS[move.name] = WHOLE
        return WHOLE
    arms = max(map(travel, hands)) > 14
    heads = [head_position(w["neck"], w["head"]) for w in ways]
    top = min(y for _, y in heads) - 42  # the cap, and an arrow over it
    xs = [x + edge for x, _ in heads for edge in (-40, 40)]
    xs += [w["neck"][0] + edge for w in ways for edge in (-48, 48)]
    bottom = 132.0  # head and chest
    if arms:
        points = [w[name] for w in ways for name in hands]
        top = min(top, min(y for _, y in points) - 16)
        bottom = min(200.0, max(152.0, max(y for _, y in points) + 16))
        xs += [x + edge for x, _ in points for edge in (-24, 24)]
    top = max(top, -10.0)
    left, right = min(xs), max(xs)
    if move.figure == "front":  # centred, so that changing sides does not shift the picture
        half = max(100 - left, right - 100)
        left, right = 100 - half, 100 + half
    _VIEWS[move.name] = QRectF(left, top, right - left, bottom - top)
    return _VIEWS[move.name]


def draw(p: QPainter, box: QRectF, move, seconds: float, mirrored: bool = False, close: bool = True):
    """Paint the figure for this moment, centred in the box."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    shown = view(move) if close else WHOLE
    scale = min(box.width() / shown.width(), box.height() / shown.height())
    frame = QPainterPath()
    frame.addRoundedRect(box, 16, 16)
    p.setClipPath(frame, Qt.ClipOperation.IntersectClip)  # a close view runs off the edges
    p.translate(box.center())
    p.scale(-scale if mirrored and move.figure == "front" else scale, scale)
    p.translate(-shown.center().x(), -shown.center().y())
    at = pose(move, seconds)
    at["blink"] = seconds % 3.4 > 3.22  # a blink now and then keeps the figure alive
    if move.figure in ("front", "side"):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(21, 66, 91, 34))
        p.drawEllipse(QPointF(100, 206), 68, 7)  # shadow on the floor
    {"front": _front, "side": _side, "face": _face, "hand": _hand}[move.figure](p, at)
    if move.figure in ("front", "side"):
        _show_way(p, move, seconds, at, max(.6, min(1.0, shown.height() / 215)))
    p.restore()


ARROW = "#E8860C"


def _guides(move, seconds: float):
    """For the movement under way: the route of the body parts that travel furthest, as
    [(name, [points])], and which way the head is turning. Empty while a position is held."""
    flowing = move.name in FLOWING
    step = FLOW_POSE if flowing else HOLD_POSE
    index, part = divmod(seconds / step, 1)
    if not flowing and part >= MOVING:
        return [], 0
    start = seconds if flowing else index * step
    span = step * (.8 if flowing else MOVING)
    way = [pose(move, start + span * i / 10) for i in range(11)]
    if move.figure == "front":
        groups = (("head",), ("ls", "lh", "lk", "lf"), ("rs", "rh", "rk", "rf"))
    else:
        groups = (("head",), ("hand", "knee", "foot", "toe"))
    routes = []
    for group in groups:
        def travel(name):
            return sum(math.dist(a[name], b[name]) for a, b in zip(way, way[1:]))
        name = max(group, key=travel)
        if travel(name) >= 9:
            routes.append((name, [at[name] for at in way]))
    look = way[-1].get("look", 0) - way[0].get("look", 0)
    return routes, (1 if look > 4 else -1 if look < -4 else 0)


def _arrow(p, points, thin: float = 1.0):
    path = QPainterPath(QPointF(*points[0]))
    for point in points[1:]:
        path.lineTo(QPointF(*point))
    tip = points[-1]
    back = next((q for q in reversed(points[:-1]) if math.dist(q, tip) > 3), points[0])
    angle = math.atan2(tip[1] - back[1], tip[0] - back[0])
    head = QPolygonF([QPointF(tip[0] + math.cos(angle) * 6, tip[1] + math.sin(angle) * 6)]
                     + [QPointF(tip[0] + math.cos(angle + turn) * 7, tip[1] + math.sin(angle + turn) * 7)
                        for turn in (2.3, -2.3)])
    for colour, width in (("#FFFFFF", 7 * thin), (ARROW, 3.4 * thin)):  # a white rim keeps it clear on any colour
        p.setPen(QPen(_rgb(colour), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                      Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.setBrush(_rgb(colour))
        p.drawPolygon(head)


def _inside(x: float, y: float) -> tuple[float, float]:
    """Arrows stay on the picture."""
    return max(-4.0, min(204.0, x)), max(1.0, min(208.0, y))


def _show_way(p, move, seconds: float, at, thin: float = 1.0):
    """Arrows beside the body, so it is plain what moves and where to."""
    routes, look = _guides(move, seconds)
    for name, points in routes:
        if move.figure == "front":  # drawn just outside the body, not over it
            side = -1 if points[0][0] < 100 else 1
            shift = (0, -36) if name == "head" else (side * (25 if name[1] in "kf" else 17), 0)
        else:
            shift = (6, -34) if name == "head" else (6, -15) if name in ("foot", "toe") else (15, -13)
        _arrow(p, [_inside(x + shift[0], y + shift[1]) for x, y in points], thin)
    if look:
        x, y = head_position(at["neck"], at["head"])
        _arrow(p, [_inside(x + look * (i * 4 - 16), y - 34 - math.sin(i / 8 * math.pi) * 5) for i in range(9)], thin)


class Figure(QWidget):
    def __init__(self):
        super().__init__()
        self.move_shown, self.seconds, self.mirrored = None, 0.0, False
        self.close = True  # zoom in when only the upper body is working
        self.scenery, self._backdrop = True, None  # the hills are painted once per size
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(200, 200)

    def show_move(self, move, seconds: float, mirrored: bool = False):
        self.move_shown, self.seconds, self.mirrored = move, seconds, mirrored
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(PAPER))
        p.drawRoundedRect(QRectF(self.rect()), 18, 18)
        if self.scenery:
            if self._backdrop is None or self._backdrop.size() != self.size():
                self._backdrop = QPixmap(self.size())
                self._backdrop.fill(Qt.GlobalColor.transparent)
                q = QPainter(self._backdrop)
                scenery(q, QRectF(self.rect()))
                q.end()
            p.drawPixmap(0, 0, self._backdrop)
        if self.move_shown is not None:
            draw(p, QRectF(self.rect()), self.move_shown, self.seconds, self.mirrored, self.close)


# ── drawing helpers ──
# The person is built from shaded, outlined shapes: tapered limbs, a face with features,
# a pheran with embroidery, mittened hands and winter boots.
def _rgb(colour) -> QColor:
    return QColor(colour)


def _shape(p, path, fill, edge=None, width=.8):
    """Fill a path with a darker rim. Painting the fill over the rim hides any inner lines."""
    path.setFillRule(Qt.FillRule.WindingFill)
    if width:
        p.setPen(QPen(_rgb(edge) if edge else _rgb(fill).darker(122), width * 2, cap=Qt.PenCapStyle.RoundCap,
                      join=Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
    p.fillPath(path, _rgb(fill))


def _capsule(a, b, ra, rb) -> QPainterPath:
    """A limb: round at both ends, wider at one than the other."""
    path = QPainterPath()
    path.addEllipse(QPointF(*a), ra, ra)
    path.addEllipse(QPointF(*b), rb, rb)
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length > .1:
        nx, ny = -dy / length, dx / length
        path.addPolygon(QPolygonF([QPointF(a[0] + nx * ra, a[1] + ny * ra), QPointF(a[0] - nx * ra, a[1] - ny * ra),
                                   QPointF(b[0] - nx * rb, b[1] - ny * rb), QPointF(b[0] + nx * rb, b[1] + ny * rb)]))
        path.closeSubpath()
    return path


def _line(p, colour, *points, width):
    p.setPen(QPen(_rgb(colour), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                  Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    path = QPainterPath(QPointF(*points[0]))
    for point in points[1:]:
        path.lineTo(QPointF(*point))
    p.drawPath(path)


def _curve(p, colour, a, control, b, width):
    p.setPen(QPen(_rgb(colour), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    path = QPainterPath(QPointF(*a))
    path.quadTo(QPointF(*control), QPointF(*b))
    p.drawPath(path)


def _blob(p, colour, centre, rx, ry):
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(_rgb(colour))
    p.drawEllipse(QPointF(*centre), rx, ry)


def _smooth(*points) -> QPainterPath:
    """A closed path: a start, then (control, end) pairs."""
    path = QPainterPath(QPointF(*points[0]))
    for control, end in zip(points[1::2], points[2::2]):
        path.quadTo(QPointF(*control), QPointF(*end))
    path.closeSubpath()
    return path


def _mitten(p, elbow, wrist, side=1):
    """A hand with a thumb, pointing the way the forearm points."""
    p.save()
    p.translate(*wrist)
    p.rotate(math.degrees(math.atan2(wrist[1] - elbow[1], wrist[0] - elbow[0])))
    p.scale(1.15, 1.15)
    _shape(p, _capsule((2, -4.5 * side), (7, -8 * side), 2.8, 2.4), SKIN, width=1)
    _shape(p, _smooth((-1, -5), (7, -8), (12, -4), (15, 0), (12, 4), (7, 7), (-1, 5)), SKIN, width=1)
    _line(p, SKIN_SHADE, (8, 1), (12, 1.5), width=1)
    p.restore()


def _union(*paths) -> QPainterPath:
    """One outline round several shapes, so a joint has no seam across it."""
    whole = QPainterPath()
    whole.setFillRule(Qt.FillRule.WindingFill)
    for path in paths:
        whole.addPath(path)
    return whole


def _along(a, b, distance):
    """The point this far from a towards b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy) or 1.0
    return a[0] + dx / length * distance, a[1] + dy / length * distance


def _band(p, colour, centre, towards, half, width):
    """A trim across a limb: a cuff, a collar or a hem."""
    dx, dy = towards[0] - centre[0], towards[1] - centre[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * half, dx / length * half
    _line(p, colour, (centre[0] + nx, centre[1] + ny), (centre[0] - nx, centre[1] - ny), width=width)


def _arm(p, shoulder, elbow, hand, side=1, far=False, torso=None):
    """A long pheran sleeve with an embroidered cuff, growing out of the shoulder."""
    cloth = SHIRT_DARK if far else SHIRT
    sleeve = _union(_capsule(shoulder, elbow, 9.2, 6.8), _capsule(elbow, hand, 6.8, 5))
    _mitten(p, elbow, _along(hand, elbow, 2), side)
    _shape(p, sleeve, cloth, QColor(cloth).darker(150), 1)
    if torso is not None:  # no line where the sleeve meets the body: the two are one garment
        top = _capsule(shoulder, _along(shoulder, elbow, 14), 11.5, 7)
        p.fillPath(top.simplified().intersected(torso.simplified()), _rgb(cloth))
    _band(p, TRIM, _along(hand, elbow, 6), elbow, 5, 2.8)


def _boot_side(p, knee, ankle, toe):
    """A winter boot that goes up round the ankle, so foot and leg are one."""
    top = _along(ankle, knee, 10)
    _shape(p, _union(_capsule(top, ankle, 7.6, 8), _capsule(ankle, toe, 8.2, 6)), SHOE, width=1)
    dx, dy = toe[0] - ankle[0], toe[1] - ankle[1]
    length = math.hypot(dx, dy) or 1.0
    down = (-dy / length, dx / length) if dx >= 0 else (dy / length, -dx / length)
    _line(p, SOLE, (ankle[0] + down[0] * 6.6, ankle[1] + down[1] * 6.6), (toe[0] + down[0] * 4.8, toe[1] + down[1] * 4.8),
          width=2.6)
    _band(p, SOLE, top, knee, 7, 4)  # the warm collar


def _boot_front(p, knee, ankle, side):
    top = _along(ankle, knee, 9)
    toes = QPainterPath()
    toes.addEllipse(QPointF(ankle[0] + side * 3.5, ankle[1] + 3), 10.5, 6.8)
    _shape(p, _union(_capsule(top, ankle, 7.4, 8), toes), SHOE, width=1)
    _curve(p, SOLE, (ankle[0] + side * 3.5 - 8, ankle[1] + 6), (ankle[0] + side * 3.5, ankle[1] + 10.5),
           (ankle[0] + side * 3.5 + 8, ankle[1] + 6), 2.4)
    _band(p, SOLE, top, knee, 7, 4)


def _leg(p, hip, knee, ankle, far=False):
    """Thigh and shin as one outline, rounded at the knee."""
    cloth = TROUSERS_FAR if far else TROUSERS
    cap = QPainterPath()
    cap.addEllipse(QPointF(*knee), 9.8, 9.8)
    _shape(p, _union(_capsule(hip, knee, 12.5, 9.4), cap, _capsule(knee, _along(ankle, knee, 7), 9.4, 6.6)),
           cloth, QColor(cloth).darker(140), 1)


def _eye(p, x, y, size, pupil=(0, 0), closed=False):
    if closed:
        _curve(p, FEATURE, (x - 3.6 * size, y), (x, y + 3.2 * size), (x + 3.6 * size, y), 1.7 * size)
        return
    _blob(p, "white", (x, y), 4.3 * size, 4.6 * size)
    iris = (x + pupil[0], y + pupil[1] + .5 * size)
    _blob(p, IRIS, iris, 2.9 * size, 3.3 * size)
    _blob(p, "white", (iris[0] + 1.1 * size, iris[1] - 1.3 * size), 1.15 * size, 1.15 * size)
    _curve(p, FEATURE, (x - 4.6 * size, y - 1.8 * size), (x, y - 7 * size), (x + 4.6 * size, y - 1.8 * size),
           1.3 * size)


def _cap(p, side=False):
    """A knitted winter cap with a band and a bobble."""
    top = _smooth((-20, -9), (-19, -31), (0, -31), (19, -31), (20, -9), (0, -15), (-20, -9))
    _shape(p, top, CAP)
    band = QPainterPath()
    band.addPath(_smooth((-20.5, -11), (0, -18), (20.5, -11), (21, -8), (20, -6), (0, -12.5), (-20, -6), (-21, -8),
                         (-20.5, -11)))
    _shape(p, band, TRIM, width=1)
    bobble = QPainterPath()
    bobble.addEllipse(QPointF(-3 if side else 0, -29), 5.2, 5.2)
    _shape(p, bobble, TRIM, width=1)


def _head(p, centre, tilt=0, look=0, side=False, pupil=(0, 0), closed=False, cap=True):
    p.save()
    p.translate(*centre)
    p.rotate(tilt)
    p.scale(HEAD_SIZE, HEAD_SIZE)
    if side:  # facing right
        _shape(p, _smooth((-4, -20), (-23, -16), (-19, 4), (-17, 17), (-7, 16), (6, 4), (-4, -20)), HAIR)
        profile = _smooth((-9, -16), (16, -22), (16, -4), (17, 0), (21.5, 4), (21, 7), (16, 7), (16.5, 11),
                          (14, 12.5), (16, 15), (11, 20), (-3, 20), (-10, 8), (-14, -8), (-9, -16))
        _shape(p, profile, SKIN, width=1.2)
        _shape(p, _smooth((-12, -15), (12, -22), (15, -9), (4, -10), (-1, -2), (-6, 3), (-12, -15)), HAIR, width=0)
        _blob(p, SKIN_SHADE, (-4, 3), 3.6, 4.8)
        _blob(p, SKIN, (-3.4, 3.4), 1.7, 2.6)
        _eye(p, 9, 0, .82, (.8, 0), closed)
        _curve(p, HAIR, (5, -7), (10, -9), (14.5, -6), 2)
        _curve(p, LIP, (10, 13), (12.5, 14), (15.5, 12.5), 1.6)
    else:  # the features slide sideways when the head turns, so a turn can be seen
        shift = look * .8
        _shape(p, _smooth((0, -23), (23, -22), (20, 2), (20, 10), (13, 12), (0, 0), (-13, 12), (-20, 10), (-20, 2),
                          (-23, -22), (0, -23)), HAIR)
        for x in (-16.5, 16.5):
            ear = QPainterPath()
            ear.addEllipse(QPointF(x - look * .12, 2), 3.8, 5.6)
            _shape(p, ear, SKIN, width=1)
        face = _smooth((0, -19), (17, -18), (16.5, 0), (16, 13), (7, 18.5), (0, 22), (-7, 18.5), (-16, 13),
                       (-16.5, 0), (-17, -18), (0, -19))
        _shape(p, face, SKIN, width=1.2)
        _shape(p, _smooth((-17, -4), (-18, -22), (2, -20), (18, -21), (17, -5), (11, -13), (1, -12),
                          (-10, -9), (-17, -4)), HAIR, width=0)
        for x in (-7.2, 7.2):
            _eye(p, x + shift, 1, .9, pupil, closed)
            _curve(p, HAIR, (x + shift - 3.8, -7), (x + shift, -9), (x + shift + 3.8, -7), 1.7)
        nose = shift * 1.35
        _curve(p, SKIN_SHADE, (nose - 1.6, 7), (nose, 9), (nose + 1.6, 7), 1.6)
        mouth = _smooth((shift - 5.5, 12.5), (shift, 13.6), (shift + 5.5, 12.5), (shift, 21), (shift - 5.5, 12.5))
        p.fillPath(mouth, _rgb(LIP))
    if cap:
        _cap(p, side)
    p.restore()


def _neck(p, neck, head):
    _shape(p, _capsule(neck, head, 7.2, 6.6), SKIN_SHADE, width=1)


def _chair_piece(p, a, b, width):
    _shape(p, _capsule(a, b, width / 2, width / 2), CHAIR, CHAIR_EDGE, .8)


def _seat(p, left, right):
    cushion = QPainterPath()
    cushion.addRoundedRect(QRectF(left, 139, right - left, 13), 6.5, 6.5)
    _shape(p, cushion, CHAIR, CHAIR_EDGE, .8)


def _front(p, at):
    back = QPainterPath()
    back.addRoundedRect(QRectF(58, 66, 84, 80), 26, 26)
    _shape(p, back, "#F6DDBE", CHAIR_EDGE, .8)
    for x in (62, 138):
        _chair_piece(p, (x, 148), (x, 202), 8)
    _seat(p, 50, 150)
    hx, hy = at["hip"]
    legs = [(side, at[knee], (at[foot][0], at[foot][1] - 2), (hx + side * 12, hy + 4))
            for side, knee, foot in ((-1, "lk", "lf"), (1, "rk", "rf"))]
    dark = QColor(TROUSERS).darker(140)
    for side, knee, ankle, _ in legs:
        _shape(p, _capsule(knee, _along(ankle, knee, 6), 9.6, 6.8), TROUSERS, dark, 1)
        _boot_front(p, knee, ankle, side)
    # hips and thighs are one shape; the thighs come towards us, so they are short and end in the knees
    pelvis = _capsule((hx - 12, hy + 2), (hx + 12, hy + 2), 12.5, 12.5)
    _shape(p, _union(pelvis, *[_capsule(hip, knee, 12, 11) for _, knee, _, hip in legs]), TROUSERS, dark, 1)

    ls, rs, neck = at["ls"], at["rs"], at["neck"]
    waist = (ls[1] + rs[1]) / 4 + hy / 2
    body = _smooth((neck[0] - 9, neck[1] - 1), (ls[0] + 3, ls[1] - 11), (ls[0] - 5, ls[1] + 3),
                   (ls[0] - 1, waist - 8), (hx - 20, waist + 6), (hx - 24, hy - 2), (hx - 23, hy + 5),
                   (hx - 17, hy + 6), (hx, hy + 9), (hx + 17, hy + 6), (hx + 23, hy + 5), (hx + 24, hy - 2),
                   (hx + 20, waist + 6), (rs[0] + 1, waist - 8), (rs[0] + 5, rs[1] + 3),
                   (rs[0] - 3, rs[1] - 11), (neck[0] + 9, neck[1] - 1), (neck[0], neck[1] + 4),
                   (neck[0] - 9, neck[1] - 1))
    shoulders = QPainterPath()
    shoulders.setFillRule(Qt.FillRule.WindingFill)
    for joint in (ls, rs):
        shoulders.addEllipse(QPointF(*joint), 9.6, 9.6)
    pheran = body.united(shoulders.simplified())
    _shape(p, pheran, SHIRT, width=1)
    middle = (neck[0] + hx) / 2
    _curve(p, TRIM, (neck[0] - 9, neck[1] + 1), (neck[0], neck[1] + 11), (neck[0] + 9, neck[1] + 1), 3)
    _line(p, TRIM, (neck[0], neck[1] + 7), (middle, waist - 6), width=2.2)
    for drop in (0, 8):
        _blob(p, TRIM, (middle, waist + drop), 2.1, 2.1)
    _curve(p, TRIM, (hx - 19, hy + 3), (hx, hy + 9), (hx + 19, hy + 3), 2.4)  # the hem, over the lap

    for side, knee, ankle, hip in legs:  # the knees come out towards us, past the hem
        if knee[1] < 146:  # a lifted knee: the whole thigh shows in front of the pheran
            _shape(p, _capsule(hip, knee, 9.5, 12), TROUSERS, dark, 1)
        cap = QPainterPath()
        cap.addEllipse(QPointF(*knee), 11.6, 11)
        _shape(p, cap, TROUSERS, dark, 1)
        _curve(p, "#5C7BA5", (knee[0] - 6, knee[1] - 2), (knee[0], knee[1] - 8), (knee[0] + 6, knee[1] - 2), 2.2)
    head = head_position(neck, at["head"])
    _neck(p, neck, head)
    _head(p, head, at["tilt"], at["look"], closed=at.get("blink", False))
    for side, (shoulder, elbow, hand) in zip((1, -1), (("ls", "le", "lh"), ("rs", "re", "rh"))):
        _arm(p, at[shoulder], at[elbow], at[hand], side, torso=pheran)


def _side(p, at):
    _chair_piece(p, (58, 84), (66, 146), 11)
    _chair_piece(p, (68, 150), (66, 202), 8)
    _chair_piece(p, (116, 150), (118, 202), 8)
    _seat(p, 58, 130)
    hip, mid, neck = at["hip"], at["mid"], at["neck"]
    knee, foot, toe = at["knee"], at["foot"], at["toe"]
    foot, toe = (foot[0], min(foot[1], 201)), (toe[0], min(toe[1], 203))  # never through the floor
    other_knee, other_foot = (knee[0] - 8, knee[1]), (knee[0] - 6, 198)  # the other leg
    _leg(p, (hip[0] - 4, hip[1]), other_knee, other_foot, far=True)
    _boot_side(p, other_knee, other_foot, (knee[0] + 9, 201))
    _leg(p, hip, knee, foot)
    _boot_side(p, knee, foot, toe)
    spine = QPainterPath(QPointF(*hip))  # a curved spine shows rounding and arching
    spine.quadTo(QPointF(*mid), QPointF(*neck))
    stroker = QPainterPathStroker()
    stroker.setWidth(30)
    stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
    hem = _along(hip, knee, 17)  # the pheran falls over the top of the thigh, whichever way that points
    body = stroker.createStroke(spine).simplified().united(_capsule(hip, hem, 15, 13.6).simplified())
    _shape(p, body, SHIRT, width=1)
    _band(p, TRIM, _along(hip, knee, 25), knee, 9, 2.6)
    head = head_position(neck, at["head"])
    _neck(p, neck, head)
    _head(p, head, side=True, closed=at.get("blink", False))
    shoulder = (neck[0] + (mid[0] - neck[0]) * .22, neck[1] + (mid[1] - neck[1]) * .22 + 4)
    _arm(p, shoulder, at["elbow"], at["hand"], side=1, torso=body)


def _face(p, at):
    _blob(p, "#E1F2F8", (100, 105), 100, 100)
    p.save()
    p.translate(100, 116)
    p.scale(2.6, 2.6)
    _shape(p, _smooth((-9, 15), (-20, 20), (-21, 25), (0, 30), (21, 25), (20, 20), (9, 15)), SHIRT, width=.5)
    _neck(p, (0, 21), (0, 8))
    px, py = at["pupil"]
    _head(p, (0, 0), pupil=(px * .22, py * .2), closed=at["lids"] > .5 or at.get("blink", False))
    p.restore()
    if at["palms"] > 0.5:
        for x, side in ((76, 1), (124, -1)):
            p.save()
            p.translate(x, 142)
            p.rotate(side * 12)
            p.scale(side * .74, .74)
            _open_hand(p, 0)
            p.restore()
            _shape(p, _capsule((x - side * 5, 152), (x - side * 30, 198), 11, 14), SLEEVE)


def _open_hand(p, curl):
    """A right hand seen from the palm side, wrist at the origin, fingers upwards."""
    palm = _smooth((-19, 6), (-30, -18), (-28, -40), (-24, -48), (0, -50), (24, -48), (27, -38), (27, -14),
                   (18, 6), (0, 12), (-19, 6))
    fingers = ((-20, -44, 30, -14), (-6.5, -48, 38, -4), (7.5, -48, 36, 5), (20.5, -43, 27, 15))
    outline = QColor(SKIN).darker(145)
    if curl < .5:
        for x, y, length, lean in fingers:
            reach = length * (1 - curl)
            tip = (x + lean * .5 * (1 - curl * 2), y - reach)
            _shape(p, _capsule((x, y), tip, 7.2, 6), SKIN, outline, 1.1)
            _curve(p, SKIN_SHADE, (x - 4 + lean * .2, y - reach * .5), (x + lean * .25, y - reach * .5 + 2.5),
                   (x + 4 + lean * .2, y - reach * .5), 1.2)
    _shape(p, palm, SKIN, outline, 1.2)
    _curve(p, SKIN_SHADE, (-14, -4), (-10, -28), (14, -33), 1.6)  # palm creases
    _curve(p, SKIN_SHADE, (-22, -34), (0, -30), (22, -38), 1.6)
    if curl >= .5:  # folded fingers lie over the palm
        for x, y, length, lean in fingers:
            end = y + length * .72 * curl
            _shape(p, _capsule((x * 1.02, y - 6), (x * .92, end), 7.4, 6.6), SKIN, outline, 1.1)
            _blob(p, NAIL, (x * .92, end + 1), 3.2, 2.6)
    start, tip = (-23, -14), (-46 + 56 * curl, -36 + 6 * curl)
    _shape(p, _capsule(start, tip, 10, 7), SKIN, outline, 1.1)


def _hand(p, at):
    _blob(p, "#E1F2F8", (100, 105), 100, 100)
    p.translate(100, 170)
    p.rotate(at["turn"])
    _shape(p, _capsule((0, 2), (0, 34), 19, 23), SLEEVE)
    _shape(p, _capsule((0, 4), (0, -8), 17, 19), SKIN, width=1.1)
    p.save()
    p.scale(1.28, 1.28)
    _open_hand(p, at["curl"])
    p.restore()
    _line(p, TRIM, (-20, 12), (20, 12), width=5)  # cuff
