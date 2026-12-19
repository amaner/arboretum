import pytest

from arboretum.palette import contrast_ratio, hex_to_rgb, is_hex_color


def test_hex_parsing():
    assert hex_to_rgb("#C17B50") == (193, 123, 80)
    assert is_hex_color("#abcdef")
    for bad in ("C17B50", "#C17B5", "#C17B5G", "#C17B500", 0xC17B50, None):
        assert not is_hex_color(bad)
    with pytest.raises(ValueError):
        hex_to_rgb("#nope00")


def test_contrast_extremes_and_symmetry():
    assert contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert contrast_ratio("#777777", "#777777") == pytest.approx(1.0)
    assert contrast_ratio("#202925", "#F4F2EB") == contrast_ratio("#F4F2EB", "#202925")


def test_known_contrast_value():
    # WCAG reference: #767676 on white is the classic 4.54:1 grey.
    assert contrast_ratio("#767676", "#FFFFFF") == pytest.approx(4.54, abs=0.01)
