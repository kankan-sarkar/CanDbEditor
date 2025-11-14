import os

import pytest

from canmatrix_gui import build_export_command, get_theme_palette


def test_get_theme_palette_returns_copy():
    palette = get_theme_palette("dark")
    assert palette["background"].startswith("#")
    palette["background"] = "#000000"
    # ensure original palette is unchanged
    assert get_theme_palette("dark")["background"] != "#000000"


def test_get_theme_palette_invalid():
    with pytest.raises(ValueError):
        get_theme_palette("unknown-theme")


def test_build_export_command_happy_path():
    cmd = build_export_command("python", os.path.abspath("input.dbc"), os.path.abspath("output.json"))
    assert cmd[0] == "python"
    assert cmd[-2:] == [os.path.abspath("input.dbc"), os.path.abspath("output.json")]


def test_build_export_command_missing_args():
    with pytest.raises(ValueError):
        build_export_command("python", "", "output.dbc")
