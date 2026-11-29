"""Measure a module from a photo on graph paper (millimetre paper).

Steps:
1. Find the sheet of paper (largest bright quadrilateral) and correct the perspective.
2. Find the grid period in both directions (Fourier transform of the grid lines) -> pixels per mm.
   The grid spacing (1, 2, 5 or 10 mm) is chosen automatically from the sheet size, or given.
3. Separate the module from the paper, measure its outline (smallest rotated rectangle).
4. Find the mounting holes (paper showing through round openings inside the module).

The result is only a suggestion: the user checks and corrects it before it is used.
The whole sheet must be visible in the photo, taken roughly from above.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cv2
import numpy as np

WORK_PX_PER_MM = 10.0                       # resolution of the corrected image
PAPER_SIZES = (148.0, 210.0, 216.0, 279.0, 297.0, 420.0)   # A5/A4/Letter/A3 edge lengths


@dataclass
class PhotoResult:
    length: float
    width: float
    holes: list[tuple[float, float]]
    hole_d: float
    grid_mm: float
    px_per_mm: tuple[float, float]
    overlay_png: bytes
    warnings: list[str] = field(default_factory=list)


class PhotoError(ValueError):
    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


# ---------------------------------------------------------------------- paper
def _order_quad(pts: np.ndarray) -> np.ndarray:
    pts = pts.reshape(4, 2).astype(np.float32)
    s, d = pts.sum(1), np.diff(pts, axis=1).ravel()
    return np.array([pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]], np.float32)


def find_paper(img: np.ndarray) -> np.ndarray:
    """Corners (tl, tr, br, bl) of the largest bright quadrilateral."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (7, 7), 0)
    _, th = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    th = cv2.morphologyEx(th, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    cnts, _ = cv2.findContours(th, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        raise PhotoError("photo_no_paper")
    c = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(c) < 0.15 * img.shape[0] * img.shape[1]:
        raise PhotoError("photo_no_paper")
    quad = cv2.approxPolyDP(cv2.convexHull(c), 0.02 * cv2.arcLength(c, True), True)
    if len(quad) != 4:
        rect = cv2.minAreaRect(c)
        quad = cv2.boxPoints(rect)
    return _order_quad(np.asarray(quad))


def rectify(img: np.ndarray, quad: np.ndarray) -> np.ndarray:
    tl, tr, br, bl = quad
    w = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
    h = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))
    dst = np.array([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]], np.float32)
    m = cv2.getPerspectiveTransform(quad, dst)
    return cv2.warpPerspective(img, m, (w, h))


# ---------------------------------------------------------------------- grid
def _line_mask(img: np.ndarray) -> np.ndarray:
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 15, 4)


def _periods(profile: np.ndarray, min_p: float = 3.0) -> list[tuple[float, float]]:
    """(period in px, strength) of the strongest peaks of a 1D signal."""
    sig = profile - profile.mean()
    n = len(sig)
    spec = np.abs(np.fft.rfft(sig * np.hanning(n)))
    freqs = np.fft.rfftfreq(n)
    valid = (freqs > 0) & (freqs <= 1.0 / min_p) & (freqs >= 1.0 / (n / 4))
    idx = np.where(valid)[0]
    if len(idx) == 0:
        return []
    peaks = []
    for i in idx[1:-1]:
        if spec[i] >= spec[i - 1] and spec[i] >= spec[i + 1]:
            # parabolic interpolation for sub-bin accuracy
            a, b, c = spec[i - 1], spec[i], spec[i + 1]
            off = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
            peaks.append((1.0 / ((i + off) / n), float(b)))
    peaks.sort(key=lambda p: -p[1])
    return peaks


def grid_period(img: np.ndarray, axis: int, min_p: float = 3.0) -> float:
    """Finest grid period (px) along one axis (0 = x, 1 = y).

    The autocorrelation gives the fundamental period (harmonics do not create peaks at shorter
    lags); the Fourier peak next to it refines the value to a fraction of a pixel.
    """
    mask = _line_mask(img).astype(np.float32)
    prof = mask.mean(axis=0 if axis == 0 else 1)
    sig = prof - prof.mean()
    n = len(sig)
    spec = np.fft.rfft(sig, 2 * n)
    ac = np.fft.irfft(np.abs(spec) ** 2)[:n]
    if ac[0] <= 0:
        raise PhotoError("photo_no_grid")
    ac /= ac[0]
    lag = None
    for i in range(int(min_p), n // 4):
        if ac[i] > 0.2 and ac[i] >= ac[i - 1] and ac[i] >= ac[i + 1]:
            lag = i
            break
    if lag is None:
        raise PhotoError("photo_no_grid")
    near = [(p, s) for p, s in _periods(prof, min_p) if abs(p - lag) < 0.2 * lag]
    return max(near, key=lambda q: q[1])[0] if near else float(lag)


def choose_grid_mm(period_x: float, period_y: float, w_px: int, h_px: int) -> float:
    """Grid spacing that makes the sheet a plausible paper size."""
    best, best_err = 1.0, 1e9
    for mm in (1.0, 2.0, 5.0, 10.0):
        wx, hy = w_px / period_x * mm, h_px / period_y * mm
        err = min(abs(wx - s) / s for s in PAPER_SIZES) + min(abs(hy - s) / s for s in PAPER_SIZES)
        if err < best_err:
            best, best_err = mm, err
    return best


# ---------------------------------------------------------------------- module
def _board_mask(img: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    v = hsv[..., 2].astype(np.float32)
    s = hsv[..., 1].astype(np.float32)
    paper_v = np.percentile(v, 90)
    mask = ((v < 0.55 * paper_v) | (s > 110)).astype(np.uint8) * 255
    k = int(WORK_PX_PER_MM * 0.8) | 1                      # removes grid lines (< 0.8 mm wide)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    return mask


def measure(img: np.ndarray, grid_mm: float | None = None) -> PhotoResult:
    """Measure the module in a BGR photo. ``grid_mm`` None = detect automatically."""
    warnings: list[str] = []
    quad = find_paper(img)
    flat = rectify(img, quad)
    px, py = grid_period(flat, 0), grid_period(flat, 1)
    if grid_mm is None:
        grid_mm = choose_grid_mm(px, py, flat.shape[1], flat.shape[0])
    sx, sy = px / grid_mm, py / grid_mm                    # pixels per mm in x and y
    if abs(sx - sy) / max(sx, sy) > 0.15:
        warnings.append("photo_warn_skew")
    if min(px, py) < 4:
        warnings.append("photo_warn_resolution")
    size = (int(flat.shape[1] / sx * WORK_PX_PER_MM), int(flat.shape[0] / sy * WORK_PX_PER_MM))
    work = cv2.resize(flat, size, interpolation=cv2.INTER_AREA)

    mask = _board_mask(work)
    cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        raise PhotoError("photo_no_module")
    board = max(cnts, key=cv2.contourArea)
    if cv2.contourArea(board) < (5 * WORK_PX_PER_MM) ** 2:
        raise PhotoError("photo_no_module")
    (cx, cy), (bw, bh), ang = cv2.minAreaRect(board)
    if bw < bh:                                            # length along the long side
        bw, bh, ang = bh, bw, ang + 90.0
    length, width = bw / WORK_PX_PER_MM, bh / WORK_PX_PER_MM

    # holes: paper visible inside the board outline
    filled = np.zeros_like(mask)
    cv2.drawContours(filled, [board], -1, 255, -1)
    inside = cv2.subtract(filled, mask)
    inside = cv2.erode(inside, np.ones((3, 3), np.uint8))
    hcnts, _ = cv2.findContours(inside, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    a = np.radians(ang)
    holes, diams = [], []
    for hc in hcnts:
        area = cv2.contourArea(hc)
        if area < 3:
            continue
        (hx, hy), r = cv2.minEnclosingCircle(hc)
        d = 2 * (r + 1.0) / WORK_PX_PER_MM                   # +1 px for the erosion
        circ = 4 * np.pi * area / max(cv2.arcLength(hc, True) ** 2, 1e-6)
        if not (1.2 <= d <= 5.0) or circ < 0.6:
            continue
        # into board coordinates: rotate back, origin at the lower left corner, y up
        dx, dy = hx - cx, hy - cy
        u = dx * np.cos(a) + dy * np.sin(a)
        v = -dx * np.sin(a) + dy * np.cos(a)
        holes.append((round(float(u / WORK_PX_PER_MM + length / 2), 1),
                      round(float(width / 2 - v / WORK_PX_PER_MM), 1)))
        diams.append(d)
    hole_d = round(float(np.median(diams)), 1) if diams else 0.0
    if not holes:
        warnings.append("photo_warn_no_holes")

    over = work.copy()
    box = cv2.boxPoints(((cx, cy), (bw, bh), ang)).astype(np.int32)
    cv2.polylines(over, [box], True, (0, 0, 255), 3)
    for hc in hcnts:
        (hx, hy), r = cv2.minEnclosingCircle(hc)
        if 1.2 <= 2 * (r + 1) / WORK_PX_PER_MM <= 5.0:
            cv2.circle(over, (int(hx), int(hy)), int(r + 3), (255, 0, 0), 2)
    cv2.putText(over, f"{length:.1f} x {width:.1f} mm", (int(cx - bw / 2), max(int(cy - bh / 2) - 12, 30)),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
    scale = min(1.0, 1400 / max(over.shape[:2]))
    over = cv2.resize(over, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    ok, png = cv2.imencode(".png", over)
    return PhotoResult(round(length, 1), round(width, 1), sorted(holes), hole_d, grid_mm, (sx, sy),
                       png.tobytes() if ok else b"", warnings)


def measure_file(path: str, grid_mm: float | None = None) -> PhotoResult:
    data = np.fromfile(path, dtype=np.uint8)               # works with umlauts in the path
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise PhotoError("photo_unreadable")
    return measure(img, grid_mm)


# ---------------------------------------------------------------------- test image
PX = 8           # pixels per mm on the "printed" sheet (synthetic test photo)


def synthetic_photo(board=(65.0, 30.0), holes=((3.5, 3.5), (61.5, 3.5), (3.5, 26.5), (61.5, 26.5)),
                    hole_d=2.7, angle=12.0, paper=(210, 297), perspective=0.08, seed=1):
    """A4 graph paper with a green board, photographed slightly from the side on a grey table."""
    w, h = paper[0] * PX, paper[1] * PX
    sheet = np.full((h, w, 3), 250, np.uint8)
    for mm in range(0, max(paper) + 1):
        col = (120, 170, 235) if mm % 10 else (60, 120, 220)
        th = 1 if mm % 5 else 2
        if mm <= paper[0]:
            cv2.line(sheet, (mm * PX, 0), (mm * PX, h), col, th)
        if mm <= paper[1]:
            cv2.line(sheet, (0, mm * PX), (w, mm * PX), col, th)
    # board: rotated rectangle with holes (paper shows through)
    L, W = board
    cx, cy = 95 * PX, 140 * PX
    a = math.radians(angle)

    def to_px(u, v):           # board coords (origin lower left, y up) -> sheet pixels
        du, dv = u - L / 2, -(v - W / 2)
        return (cx + (du * math.cos(a) - dv * math.sin(a)) * PX, cy + (du * math.sin(a) + dv * math.cos(a)) * PX)
    corners = np.array([to_px(0, 0), to_px(L, 0), to_px(L, W), to_px(0, W)], np.int32)
    cv2.fillPoly(sheet, [corners], (40, 110, 30))
    for u, v in holes:
        x, y = to_px(u, v)
        cv2.circle(sheet, (int(round(x)), int(round(y))), int(round(hole_d / 2 * PX)), (250, 250, 250), -1)
    # camera: perspective onto a larger grey background
    rng = np.random.default_rng(seed)
    out_w, out_h = 2600, 3400
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    jit = lambda: rng.uniform(-perspective, perspective) * w
    dst = np.float32([[200 + jit(), 200 + jit()], [out_w - 200 + jit(), 150 + jit()],
                      [out_w - 150 + jit(), out_h - 200 + jit()], [180 + jit(), out_h - 150 + jit()]])
    m = cv2.getPerspectiveTransform(src, dst)
    bg = np.full((out_h, out_w, 3), 90, np.uint8)
    warped = cv2.warpPerspective(sheet, m, (out_w, out_h), dst=bg, borderMode=cv2.BORDER_TRANSPARENT)
    return cv2.GaussianBlur(warped, (3, 3), 0)
