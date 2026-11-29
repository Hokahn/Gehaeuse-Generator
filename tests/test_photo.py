"""Measurement from a photo: synthetic photos of a board on graph paper."""
import math

import cv2
import numpy as np
import pytest

from enclosure_gen.photo import PhotoError, measure

PX = 8           # pixels per mm on the "printed" sheet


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


@pytest.mark.parametrize("seed,angle", [(1, 12.0), (2, -25.0), (3, 0.0)])
def test_measures_outline_and_holes(seed, angle):
    res = measure(synthetic_photo(angle=angle, seed=seed))
    assert res.grid_mm == 1.0
    assert res.length == pytest.approx(65.0, abs=1.0)
    assert res.width == pytest.approx(30.0, abs=1.0)
    assert len(res.holes) == 4
    assert res.hole_d == pytest.approx(2.7, abs=0.6)
    # hole pattern (independent of which corner became the origin): spacing 58 x 23 mm
    xs = sorted(x for x, _ in res.holes)
    ys = sorted(y for _, y in res.holes)
    assert xs[-1] - xs[0] == pytest.approx(58.0, abs=1.0)
    assert ys[-1] - ys[0] == pytest.approx(23.0, abs=1.0)
    assert res.overlay_png[:4] == b"\x89PNG"


def test_given_grid_spacing_is_used():
    res = measure(synthetic_photo(), grid_mm=1.0)
    assert res.length == pytest.approx(65.0, abs=1.0)


def test_photo_without_paper_is_rejected():
    with pytest.raises(PhotoError):
        measure(np.full((600, 800, 3), 60, np.uint8))
