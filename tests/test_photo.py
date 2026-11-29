"""Measurement from a photo: synthetic photos of a board on graph paper."""
import numpy as np
import pytest

from enclosure_gen.photo import PhotoError, measure, synthetic_photo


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
