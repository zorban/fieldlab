"""The gallery's views build, and running an example prints its results before the window opens
(first-gallery, D5 and D7)."""

from __future__ import annotations

import pytest

from fieldlab.viz.view import View
from tests.test_gallery import example_names, load

pytestmark = pytest.mark.viz

# The layers each example's view adds, in order (D5), as the view lists them.
LAYERS = {
    "zadatak_004": ["field_lines", "forces"],
    "zadatak_009": ["field_lines", "point", "field_vectors"],
    "zadatak_019": ["field_lines", "equipotentials", "point", "field_vectors"],
    "zadatak_027": ["field_lines", "equipotentials", "point", "point"],
    "zadatak_028": ["field_lines", "point", "point", "field_vectors"],
}
CROSS_SECTION = {"zadatak_019": "z=0", "zadatak_027": "x=0"}


def _view(ex):
    made = ex.make_system()
    return ex.make_view(*(made if isinstance(made, tuple) else (made,)))


def _results(ex):
    made = ex.make_system()
    return ex.results(*(made if isinstance(made, tuple) else (made,)))


def test_every_example_has_its_layers_listed_here():
    assert sorted(LAYERS) == example_names()


@pytest.mark.parametrize("name", example_names())
def test_view_has_the_layers_and_computes(name):
    view = _view(load(name))
    lines = repr(view).splitlines()
    assert [line.strip().split("(")[0] for line in lines[1:]] == LAYERS[name]
    plane = CROSS_SECTION.get(name)
    assert (f"cross-section {plane}" in lines[0]) if plane else ("in 3D" in lines[0])
    computed = view.compute()
    assert len(computed.layers) == len(LAYERS[name])
    assert all(layer is not None for layer in computed.layers)


@pytest.mark.parametrize("name", example_names())
def test_main_prints_the_results_then_opens_the_window(name, monkeypatch, capsys):
    ex = load(name)
    calls = []

    def fake_window(view, prompt=None):
        calls.append(capsys.readouterr().out)          # what was printed before the window

    monkeypatch.setattr(View, "window", fake_window)
    ex.main()
    assert len(calls) == 1
    printed = calls[0].splitlines()
    labels = list(_results(ex))
    assert [line.split(": ", 1)[0] for line in printed] == labels
    assert all(line.split(": ", 1)[1] for line in printed)
