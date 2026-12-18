"""The web page's drawing has the same parts in the same places as the Manim scene
(fieldlab-online design D5). Neither is fitted around the title here: the page fits its own."""

import importlib.util
from pathlib import Path

import numpy as np
import pytest

pytestmark = pytest.mark.viz

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


def gallery_view(name):
    spec = importlib.util.spec_from_file_location(name, EXAMPLES / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    made = module.make_system()
    return module.make_view(*(made if isinstance(made, tuple) else (made,)))


def build(view, monkeypatch):
    from fieldlab.viz import scene

    monkeypatch.setattr(scene._Builder, "_fit", lambda *args: None)
    made = view.scene_class()()
    type(made).animate_layers = False
    made.construct()
    return made.fieldlab_parts


def box(points):
    points = np.reshape(points, (-1, 3))
    return np.array([points.min(axis=0), points.max(axis=0)])


@pytest.mark.parametrize("name", ["zadatak_004", "zadatak_009", "zadatak_019", "zadatak_027",
                                  "zadatak_028"])
def test_same_parts_in_the_same_places(name, monkeypatch, media_dir):
    from fieldlab.viz import online

    view = gallery_view(name)
    parts, page = build(view, monkeypatch), online.describe(view)

    def labels(*roles):
        return [la["at"] for la in page["labels"] if la["role"] in roles]

    def centers(mobs):
        return [m.get_center() for m in mobs]

    np.testing.assert_allclose(labels("axis"), centers(parts["axis_labels"]), atol=1e-3)
    np.testing.assert_allclose(labels("name"), centers(parts["body_labels"]), atol=1e-3)
    forces = [lab for layer, (_, labs) in zip(view.compute().layers, parts["layers"], strict=True)
              if layer.kind == "forces" for lab in labs]
    np.testing.assert_allclose(np.reshape(labels("force"), (-1, 3)),
                               np.reshape(centers(forces), (-1, 3)), atol=1e-3)
    # Manim leaves out ticks under names; every one it keeps is on the page at the same place
    ticks = np.array(labels("tick"))
    for center in centers(parts["ticks"]):
        assert np.abs(ticks - center).max(axis=1).min() < 1e-3

    def drawn(where):
        return [c for i in page["items"] if where(i)
                for path in i.get("paths", [i.get("points", [])]) for c in path]

    np.testing.assert_allclose(box(drawn(lambda i: i["part"] == "axes")),
                               box(parts["axes"].get_all_points()), atol=0.02)
    for index, (group, _) in enumerate(parts["layers"]):
        corners = drawn(lambda i, order=online.LAYER + index: i["order"] == order)
        if corners:     # a marked point is a ball or a disc, without corners
            np.testing.assert_allclose(box(corners), box(group.get_all_points()), atol=0.02)
