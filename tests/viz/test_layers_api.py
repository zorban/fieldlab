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
