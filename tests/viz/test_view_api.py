"""System.view() and the View object (system-view spec; design D2, D13)."""

import pytest

from fieldlab import InvalidInputError, PointCharge, System, settings
from fieldlab.units import m, pC

pytestmark = pytest.mark.viz
A = 0.2 * m


def problem_4():
    s = System()
    s.add(PointCharge(20 * pC, at=(-A, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(A, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * A, 0), name="Q3"))
    return s, q3


def test_empty_system():
    with pytest.raises(InvalidInputError, match="no sources to draw"):
        System().view()


def test_source_added_later_is_drawn():
    s, _ = problem_4()
    view = s.view()
    s.add(PointCharge(1 * pC, at=(0, -A, 0), name="Q4"))
    names = [b.name for b in view.compute().bodies]
    assert names == ["Q1", "Q2", "Q3", "Q4"]


def test_chaining_returns_the_view():
    s, _ = problem_4()
    view = s.view()
    assert view.title("x") is view and view.camera(phi=0, theta=-90) is view


def test_camera_in_cross_section_is_an_error():
    s, _ = problem_4()
    with pytest.raises(InvalidInputError, match="face-on"):
        s.view(cross_section="z=0").camera(phi=10)


def test_default_cross_section_title():
    s, _ = problem_4()
    assert s.view(cross_section="z=0").compute().title == [
        ("text", "Пресек "), ("math", "z"), ("text", " = "), ("math", "0")]
    assert s.view(cross_section="z=0", alphabet="latin").compute().title[0] == ("text",
                                                                                "Presek ")


def test_title_replaces_default_and_keeps_formulas():
    s, _ = problem_4()
    view = s.view(cross_section="z=0").title("Сила на $Q_3$")
    assert view.compute().title == [("text", "Сила на "), ("math", "Q_3")]


def test_alphabet_setting_and_precedence(monkeypatch):
    s, _ = problem_4()
    assert s.view().alphabet == "cyrillic"
    monkeypatch.setattr(settings, "alphabet", "latin")
    assert s.view().alphabet == "latin"
    assert s.view(alphabet="cyrillic").alphabet == "cyrillic"


def test_unknown_alphabet():
    s, _ = problem_4()
    with pytest.raises(InvalidInputError, match=r'"cyrillic".*"latin"'):
        s.view(alphabet="greek")


def test_axes_labels_keep_latin_symbols_and_unit():
    s = System()
    s.add(PointCharge(1 * pC, at=(-0.05, 0, 0)))
    s.add(PointCharge(1 * pC, at=(0.05, 0, 0)))
    c = s.view().compute()
    assert c.unit[0] == "cm"
    assert [a.label_tex for a in c.axes] == [r"x\ [\mathrm{cm}]", r"y\ [\mathrm{cm}]",
                                            r"z\ [\mathrm{cm}]"]
    assert [a.index for a in s.view(cross_section="y=0").compute().axes] == [0, 2]


def test_legend_off():
    s, _ = problem_4()
    assert s.view(legend=False).compute().legend == []


def test_legend_off_and_on_later():
    """legend-toggle D1, system-view scenario "Legend off later"."""
    s, q3 = problem_4()
    view = s.view().field_lines().forces(on=q3)
    assert view.legend is True and len(view.compute().legend) == 2
    view.legend = False
    assert view.legend is False and view.compute().legend == []
    view.legend = True
    assert len(view.compute().legend) == 2


def test_names_off_and_on_later():
    """labels-toggle D1, visual-layers scenario "Names off later"."""
    s, _ = problem_4()
    view = s.view()
    assert view.labels is True and view.compute().labels is True
    view.labels = False
    assert view.labels is False and view.compute().labels is False
    view.labels = True
    assert view.compute().labels is True


@pytest.mark.parametrize("wrong", ["off", 0, 1, None])
def test_wrong_labels_value(wrong):
    """visual-layers scenario "Names switch is not a switch"."""
    s, _ = problem_4()
    with pytest.raises(InvalidInputError, match="labels must be True or False"):
        s.view(labels=wrong)
    for start in (True, False):
        view = s.view(labels=start)
        with pytest.raises(InvalidInputError, match="labels must be True or False"):
            view.labels = wrong
        assert view.labels is start


def test_title_off_and_back():
    """title-toggle D1, system-view scenarios "Title off and back" and "Default title off"."""
    s, _ = problem_4()
    assert s.view(cross_section="z=0").compute().title is not None
    assert s.view(cross_section="z=0", show_title=False).compute().title is None
    view = s.view(cross_section="z=0").title("Dipol")
    shown = view.compute().title
    view.show_title = False
    assert view.show_title is False and view.compute().title is None
    view.show_title = True
    assert view.compute().title == shown
    view.show_title = False
    view.title("Novi naslov")           # set while hidden, shown once turned on
    assert view.compute().title is None
    view.show_title = True
    assert view.compute().title != shown and view.compute().title is not None


@pytest.mark.parametrize("wrong", ["off", 0, 1, None])
def test_wrong_show_title_value(wrong):
    s, _ = problem_4()
    with pytest.raises(InvalidInputError, match="show_title must be True or False"):
        s.view(show_title=wrong)
    for start in (True, False):
        view = s.view(show_title=start)
        with pytest.raises(InvalidInputError, match="show_title must be True or False"):
            view.show_title = wrong
        assert view.show_title is start


@pytest.mark.parametrize("wrong", ["off", 0, 1, None])
def test_wrong_legend_value(wrong):
    """system-view scenario "Not a switch"."""
    s, _ = problem_4()
    with pytest.raises(InvalidInputError, match="legend must be True or False"):
        s.view(legend=wrong)
    for start in (True, False):
        view = s.view(legend=start)
        with pytest.raises(InvalidInputError, match="legend must be True or False"):
            view.legend = wrong
        assert view.legend is start


def test_axes_off_and_on():
    """optional-axes D1, D2: no axes when off, in 3D and in a cross-section; the setter changes
    later computes."""
    s, _ = problem_4()
    assert len(s.view().compute().axes) == 3
    assert len(s.view(cross_section="z=0").compute().axes) == 2
    assert s.view(axes=False).compute().axes == []
    view = s.view()
    assert view.axes is True
    view.axes = False
    assert view.axes is False and view.compute().axes == []
    view.axes = True
    assert len(view.compute().axes) == 3


def test_cross_section_without_axes_keeps_its_title():
    s, _ = problem_4()
    c = s.view(cross_section="z=0", axes=False).compute()
    assert c.axes == [] and c.title == s.view(cross_section="z=0").compute().title


def test_axes_off_with_arrows_at_points():
    """The arrows at points would lengthen an axis; without axes there is none to lengthen."""
    s, _ = problem_4()
    c = s.view(axes=False).field_vectors(at=[(0, -A, 0)]).compute()
    assert c.axes == [] and len(c.layers) == 1


@pytest.mark.parametrize("wrong", ["no", 0, 1, None])
def test_wrong_axes_value(wrong):
    s, _ = problem_4()
    with pytest.raises(InvalidInputError, match="axes must be True or False"):
        s.view(axes=wrong)
    for start in (True, False):
        view = s.view(axes=start)
        with pytest.raises(InvalidInputError, match="axes must be True or False"):
            view.axes = wrong
        assert view.axes is start


def test_text_size_argument_setting_and_setter(monkeypatch):
    s, _ = problem_4()
    assert s.view().text_size == 1.0 and s.view().compute().text_scale == 1.0
    monkeypatch.setattr(settings, "text_size", "small")
    assert s.view().text_size == 0.8
    assert s.view(text_size="large").text_size == 1.25            # the argument wins
    assert s.view(text_size=2).compute().text_scale == 2.0
    view = s.view()
    view.text_size = "large"
    assert view.text_size == 1.25 and view.compute().text_scale == 1.25
    view.text_size = 0.5
    assert view.compute().text_scale == 0.5


@pytest.mark.parametrize("wrong", ["huge", 10, True, 0])
def test_wrong_text_size(wrong):
    s, _ = problem_4()
    with pytest.raises(InvalidInputError, match=r'"small", "medium", "large".*0\.5 to 3'):
        s.view(text_size=wrong)
    view = s.view()
    with pytest.raises(InvalidInputError, match=r"0\.5 to 3"):
        view.text_size = wrong
    assert view.text_size == 1.0                                   # unchanged


def test_text_size_is_documented():
    from fieldlab.viz.view import View

    assert "text_size" in View.__doc__ and "text_size" in System.view.__doc__


# -- axes reach past arrows at given points (longer-point-arrows D6) -------------------------------

def _gallery_view(name):
    from tests.test_gallery import load

    ex = load(name)
    return ex.make_view(ex.make_system())


def _tips(computed):
    (layer,) = [la for la in computed.layers if la.kind == "vectors"]
    return layer.starts + layer.directions * layer.lengths[:, None]


def _axis(computed, index):
    return next(a for a in computed.axes if a.index == index)


def test_axis_reaches_past_an_arrow_along_it_problem_19():
    import numpy as np

    from fieldlab.viz import style

    view = _gallery_view("zadatak_019")
    with_arrow = view.compute()
    view.remove("field_vectors")
    without = view.compute()
    gap = style.AXIS_ARROW_GAP * with_arrow.region.size
    x = _axis(with_arrow, 0)
    assert x.hi >= _tips(with_arrow)[:, 0].max() + gap - 1e-12
    assert x.hi > _axis(without, 0).hi
    assert np.array_equal(x.ticks, _axis(without, 0).ticks)
    assert x.tick_labels == _axis(without, 0).tick_labels
    assert _axis(with_arrow, 1).hi == _axis(without, 1).hi      # y: the arrow is far from its end


def test_z_axis_reaches_past_the_arrow_at_m_problem_28():
    from fieldlab.viz import style

    computed = _gallery_view("zadatak_028").compute()
    gap = style.AXIS_ARROW_GAP * computed.region.size
    assert _axis(computed, 2).hi >= _tips(computed)[:, 2].max() + gap - 1e-12
    assert _axis(computed, 2).hi > computed.region.hi[2]


@pytest.mark.parametrize("at", [None, [(0, 0.5 * A, 0)]], ids=["grid", "inside"])
def test_axes_unchanged_without_arrows_near_their_ends(at):
    s, _ = problem_4()
    plain = s.view().compute()
    computed = s.view().field_vectors(at=at).compute()
    assert [(a.lo, a.hi) for a in computed.axes] == [(a.lo, a.hi) for a in plain.axes]


# -- theme (svg-and-print-theme) ------------------------------------------------------------------
def test_theme_argument_setting_and_setter(monkeypatch):
    from fieldlab.viz import style

    s, _ = problem_4()
    assert s.view().theme == "screen" and s.view().compute().palette is style.SCREEN
    monkeypatch.setattr(settings, "theme", "print")
    assert s.view().theme == "print"
    assert s.view(theme="screen").theme == "screen"                # the argument wins
    view = s.view(theme="screen")
    view.theme = "print"
    assert view.theme == "print" and view.compute().palette is style.PRINT
    view.theme = "screen"
    assert view.compute().palette is style.SCREEN


@pytest.mark.parametrize("wrong", ["dark", None, 1, True])
def test_wrong_theme(wrong):
    s, _ = problem_4()
    if wrong is not None:                                          # None means the setting
        with pytest.raises(InvalidInputError, match=r'"screen".*"print"'):
            s.view(theme=wrong)
    view = s.view(theme="print")
    with pytest.raises(InvalidInputError, match=r'"screen".*"print"'):
        view.theme = wrong
    assert view.theme == "print"                                   # unchanged


def test_theme_is_documented():
    from fieldlab.viz.view import View

    assert '``theme``' in System.view.__doc__ and '"print"' in System.view.__doc__
    assert 'theme="print"' in View.__doc__
    assert "screen" in View.theme.__doc__ and "print" in View.theme.__doc__
