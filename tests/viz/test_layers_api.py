"""Layer methods of View: argument checks and warnings (visual-layers spec)."""

import warnings

import numpy as np
import pytest

from fieldlab import FieldLabWarning, LineSegment, PointCharge, SingularPointError, System
from fieldlab.units import nC, pC

pytestmark = pytest.mark.viz


def test_two_vector_layers():
    s = System()
    s.add(PointCharge(1 * nC))
    view = s.view().field_vectors().field_vectors(at=[(0, 0.2, 0)])
    layers = view.compute().layers
    assert len(layers) == 2 and len(layers[1].starts) == 1


def test_vector_at_a_body_point_raises_like_system_E():
    s = System()
    s.add(LineSegment((0, 0, 0), (0.1, 0, 0), Q=1 * nC))
    with pytest.raises(SingularPointError):
        s.view().field_vectors(at=[(0.05, 0, 0)])


def test_no_warning_for_coplanar_charges():
    s = System()
    s.add(PointCharge(1 * pC, at=(-0.1, 0, 0)))
    s.add(PointCharge(-1 * pC, at=(0.1, 0, 0)))
    with warnings.catch_warnings():
        warnings.simplefilter("error", FieldLabWarning)
        s.view(cross_section="z=0").field_vectors().compute()


def test_warning_for_off_plane_charge():
    s = System()
    s.add(PointCharge(1 * pC, at=(0, 0, 0.1)))
    s.add(PointCharge(1 * pC, at=(0.2, 0, 0)))
    with pytest.warns(FieldLabWarning, match="projection"):
        s.view(cross_section="z=0").field_vectors().compute()


def test_density_must_be_a_whole_number():
    s = System()
    s.add(PointCharge(1 * nC))
    from fieldlab import InvalidInputError

    with pytest.raises(InvalidInputError, match="density"):
        s.view().field_vectors(density=1.5)
    assert np.isfinite(len(s.view().field_vectors(density=3).compute().layers[0].starts))


def test_field_lines_layer_and_arguments():
    from fieldlab import InvalidInputError

    s = System()
    s.add(PointCharge(1 * nC, at=(0, 0, 0.1)))
    s.add(PointCharge(1 * nC, at=(0.2, 0, 0)))
    layer = s.view().field_lines(plane="z=0").compute().layers[0]
    assert layer.kind == "lines" and layer.lines
    with pytest.raises(InvalidInputError, match="already start in its plane"):
        s.view(cross_section="z=0").field_lines(plane="z=0")
    with pytest.raises(InvalidInputError, match="count"):
        s.view().field_lines(count=0)
    with pytest.warns(FieldLabWarning, match="field lines are a projection"):
        s.view(cross_section="z=0").field_lines().compute()


def test_equipotential_reference_rules():
    from fieldlab import InfiniteLine, ReferenceRequiredError

    s = System()
    s.add(InfiniteLine(1 * nC))
    with pytest.raises(ReferenceRequiredError, match=r"System\(reference="):
        s.view().equipotentials(labels=True)
    with pytest.raises(ReferenceRequiredError):
        s.view().equipotentials(levels=[1.0, 2.0])
    layer = s.view().equipotentials().compute().layers[0]      # automatic, no labels: fine
    assert layer.lines
    s2 = System(reference=(0.5, 0, 0))
    s2.add(InfiniteLine(1 * nC))
    assert s2.view().equipotentials(labels=True).compute().layers[0].labels


def test_equipotential_arguments():
    from fieldlab import InvalidInputError

    s = System()
    s.add(PointCharge(1 * nC))
    with pytest.raises(InvalidInputError, match="levels"):
        s.view().equipotentials(levels="many")
    with pytest.raises(InvalidInputError, match="own plane"):
        s.view(cross_section="z=0").equipotentials(plane="y=0")
    layer = s.view().equipotentials(plane="y=0.01").compute().layers[0]
    assert layer.plane.axis == 1


def test_forces_and_points_api():
    from fieldlab import InfiniteLine, InvalidInputError, NotSupportedError

    s = System()
    q1 = s.add(PointCharge(1 * nC, at=(-0.1, 0, 0), name="Q1"))
    s.add(PointCharge(-1 * nC, at=(0.1, 0, 0), name="Q2"))
    line = s.add(InfiniteLine(1 * nC, through=(0, 0.2, 0)))
    with pytest.raises(NotSupportedError, match="infinite"):
        s.view().forces(on=line)
    with pytest.raises(InvalidInputError, match="not in this system"):
        s.view().forces(on=PointCharge(1 * nC))
    c = s.view().forces().forces(on=q1, components=True).point((0, 0.05, 0), "A1").compute()
    assert [a.name for a in c.layers[0].arrows] == ["Q1", "Q2"]     # all finite sources
    assert c.layers[2].name_tex == "A_{1}"
    legend = [e.parts for e in c.legend]
    assert [("text", "Сила на "), ("math", "Q_{1}")] in legend
    with pytest.raises(InvalidInputError, match=r"point B .* outside the view's region"):
        s.view().point((50, 0, 0), "B")


def test_point_off_plane_is_faded():
    s = System()
    s.add(PointCharge(1 * nC))
    layer = s.view(cross_section="z=0").point((0.1, 0, 0.05), "A").compute().layers[0]
    assert layer.faded and np.allclose(layer.position, (0.1, 0, 0))


def test_chained_calls_problem_4():
    s = System()
    s.add(PointCharge(20 * pC, at=(-0.2, 0, 0)))
    s.add(PointCharge(20 * pC, at=(0.2, 0, 0)))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 0.4, 0)))
    c = s.view().field_lines().forces(on=q3).compute()
    assert [layer.kind for layer in c.layers] == ["lines", "forces"]


# -- width and opacity (sizes-and-opacity, task 4.1) ----------------------------------------------
def _dipole():
    s = System()
    s.add(PointCharge(1 * nC, at=(-0.1, 0, 0), name="Q1"))
    s.add(PointCharge(-1 * nC, at=(0.1, 0, 0), name="Q2"))
    return s


WIDTH_WORDS = r'"thin", "normal", "thick" or a number from 0\.25 to 4'
OPACITY_RANGE = r"greater than 0 and at most 1"


@pytest.mark.parametrize("method", ["field_vectors", "field_lines", "equipotentials", "forces"])
@pytest.mark.parametrize("width", ["bold", 0, 0.2, 5, True, False, float("nan"), None])
def test_wrong_width_raises_at_the_call(method, width):
    from fieldlab import InvalidInputError

    view = _dipole().view()
    with pytest.raises(InvalidInputError, match=WIDTH_WORDS):
        getattr(view, method)(width=width)
    assert view.layers == []


@pytest.mark.parametrize("method", ["field_vectors", "field_lines", "equipotentials", "forces",
                                    "point"])
@pytest.mark.parametrize("opacity", [0, -0.5, 1.01, True, "half", float("inf"), None])
def test_wrong_opacity_raises_at_the_call(method, opacity):
    from fieldlab import InvalidInputError

    view = _dipole().view()
    args = ((0, 0.05, 0), "A") if method == "point" else ()
    with pytest.raises(InvalidInputError, match=OPACITY_RANGE):
        getattr(view, method)(*args, opacity=opacity)
    assert view.layers == []


def test_specs_hold_the_factors():
    view = (_dipole().view()
            .field_vectors(width="thin", opacity=0.3)
            .field_lines(width=2.5)
            .equipotentials(opacity=0.4)
            .forces(width="thick", opacity=1)
            .point((0, 0.05, 0), "A", opacity=0.5)
            .field_lines())
    looks = [(getattr(spec, "width", None), spec.opacity) for spec in view.layers]
    assert looks == [(0.6, 0.3), (2.5, 0.7), (1.0, 0.4), (1.6, 1.0), (None, 0.5), (1.0, 0.7)]


def test_two_field_line_layers_keep_their_styles():
    from fieldlab.viz.view import LayerStyle

    c = (_dipole().view(cross_section="z=0")
         .field_lines(width="thin", opacity=0.5)
         .field_lines(width="thick")
         .point((0, 0.05, 0), "A", opacity=0.25)
         .compute())
    assert [layer.kind for layer in c.layers] == ["lines", "lines", "point"]
    assert c.layer_styles == [LayerStyle(0.6, 0.5), LayerStyle(1.6, 0.7), LayerStyle(1.0, 0.25)]
    assert [e.style for e in c.legend] == c.layer_styles


def test_force_legend_entries_share_their_layer_style():
    from fieldlab.viz.view import LayerStyle

    c = _dipole().view().forces(width="thin", opacity=0.7).compute()
    assert len(c.legend) == 2
    assert all(e.style == LayerStyle(0.6, 0.7) for e in c.legend)


def test_defaults_normal_width_and_a_quiet_field():
    """Field lines and equipotentials at 0.7 so charges and forces stand out (user's review);
    the other layers solid."""
    from fieldlab.viz.view import LayerStyle

    c = (_dipole().view().field_lines().equipotentials().field_vectors().forces()
         .point((0, 0.05, 0), "A").compute())
    assert c.layer_styles == [LayerStyle(1.0, 0.7), LayerStyle(1.0, 0.7), LayerStyle(),
                              LayerStyle(), LayerStyle()]
    assert LayerStyle() == LayerStyle(1.0, 1.0)


@pytest.mark.parametrize("method", ["field_vectors", "field_lines", "equipotentials", "forces",
                                    "point"])
def test_layer_docstrings_mention_the_look(method):
    from fieldlab.viz.view import View

    doc = getattr(View, method).__doc__
    assert "opacity" in doc
    if method != "point":
        assert "width" in doc
