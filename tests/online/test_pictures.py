"""The picture on the page: its parts, texts, moving it and the switches."""

import os
from pathlib import Path

import pytest

from .conftest import BROWSER, ROOT

EXAMPLES = sorted(p.stem for p in (ROOT / "examples").glob("zadatak_*.py"))
START = "from fieldlab import *\nfrom fieldlab.units import cm, nC\ns = System()\n"
THREE = START + ("s.add(PointCharge(1*nC, at=(-10*cm, 0, 0), name='Q1'))\n"
                 "q = s.add(PointCharge(-1*nC, at=(10*cm, 0, 0), name='Q2'))\n")


def drawing(page):
    """The canvas's pixels, without the texts over it."""
    page.frames()
    return page.tab.evaluate("() => { const { stage } = fieldlab; stage.drawNow(); "
                             "return stage.canvas.toDataURL(); }")


def colours(page):
    """How many different colours the drawn canvas has (1: nothing but the background)."""
    page.frames()
    return page.tab.evaluate("""() => {
        const { stage } = fieldlab;
        stage.drawNow();
        const copy = document.createElement('canvas');
        Object.assign(copy, { width: 300, height: 200 });
        const context = copy.getContext('2d');
        context.drawImage(stage.canvas, 0, 0, 300, 200);
        const data = new Uint32Array(context.getImageData(0, 0, 300, 200).data.buffer);
        return new Set(data).size;
    }""")


def title_and_legend(page):
    return page.tab.evaluate("""() => {
        const words = (e) => [...e.querySelectorAll('[lang=sr]')].map(w => w.textContent.trim());
        return [words(document.querySelector('.title')), words(document.querySelector('.legend'))];
    }""")


# -- what is drawn --------------------------------------------------------------------------------
@pytest.mark.parametrize("name", EXAMPLES)
def test_gallery_pictures(page, name, tmp_path):
    page.run((ROOT / "examples" / f"{name}.py").read_text(encoding="utf-8"))
    assert colours(page) > 20
    title, legend = title_and_legend(page)
    assert title[0].startswith(f"Задатак {int(name[-3:])}")
    expected = {"zadatak_004": ["Линије електричног поља", "Сила на"],
                "zadatak_009": ["Линије електричног поља", "Тачка"],
                "zadatak_019": ["Линије електричног поља", "Еквипотенцијалне линије"],
                "zadatak_027": ["Линије електричног поља", "Еквипотенцијалне линије", "Тачка"],
                "zadatak_028": ["Линије електричног поља", "Тачка"]}[name]
    assert set(expected) <= set(legend)
    folder = Path(os.environ.get("FIELDLAB_PICTURES", tmp_path))    # to compare with slike/
    folder.mkdir(parents=True, exist_ok=True)
    page.tab.locator("#stage").screenshot(path=folder / f"{name}.png")


@pytest.mark.parametrize("body", [
    "PointCharge(1*nC)", "LineSegment((-5*cm, 0, 0), (5*cm, 0, 0), Q=1*nC)", "InfiniteLine(1*nC)",
    "Ring(5*cm, Q=1*nC)", "Arc(5*cm, (0, 2), Q=1*nC)", "Disc(5*cm, Q=1*nC)",
    "Strip(1*nC, x=(-5*cm, 5*cm), y=0)", "SphereSurface(5*cm, Q=1*nC)", "Ball(5*cm, Q=1*nC)"])
def test_every_body_in_3d_and_in_a_section(page, body):
    out = page.run(START + f"s.add({body})\ns.view(axes=False, legend=False).window()\n"
                           "s.view(cross_section='z=0', axes=False).window()")
    assert out == ""
    for tab in (0, 1):
        page.tab.locator("#tabs button").nth(tab).click()
        assert colours(page) > 3


@pytest.mark.parametrize("layer", [
    "field_lines()", "field_vectors()", "equipotentials(labels=True)",
    "forces(on=q, components=True)", "point((0, 5*cm, 0), 'P')"])
@pytest.mark.parametrize("section", ["None", "'z=0'"])
def test_every_layer_changes_the_picture(page, layer, section):
    plain = THREE + f"v = s.view(cross_section={section}, legend=False)\n"
    page.run(plain + "v.window()")
    without = drawing(page)
    assert page.run(plain + f"v.{layer}\nv.window()") == ""
    assert drawing(page) != without


def test_print_theme_and_latin_text(page):
    page.run(THREE + "s.view(theme='print', alphabet='latin').field_lines().window()")
    assert title_and_legend(page)[1] == ["Linije električnog polja"]
    corner = page.tab.evaluate("() => getComputedStyle(document.querySelector('#stage'))"
                               ".backgroundColor")
    assert corner == "rgb(255, 255, 255)"


def test_the_drawing_is_clear_of_the_title_and_the_legend(page):
    page.run((ROOT / "examples/zadatak_019.py").read_text(encoding="utf-8"))
    boxes = page.tab.evaluate("() => [fieldlab.stage.titleBox, fieldlab.stage.legendBox]")
    for label in page.picture["labels"]:
        for box in boxes:
            assert (label["right"] < box["left"] or label["left"] > box["right"]
                    or label["bottom"] < box["top"] or label["top"] > box["bottom"]), label["tex"]


# -- moving it ------------------------------------------------------------------------------------
def test_turning_a_3d_picture_and_going_back(page):
    page.run(THREE + "s.view().field_lines().window()")
    start, before = page.picture, drawing(page)
    page.drag(150, 60)
    turned = page.picture
    assert turned["theta"] < start["theta"] and turned["phi"] < start["phi"]
    assert turned["zoom"] == start["zoom"] and drawing(page) != before
    page.tab.click("[data-do=reset]")
    assert page.picture == start and drawing(page) == before


def test_moving_and_zooming_a_3d_picture(page):
    page.run(THREE + "s.view().window()")
    start = page.picture
    page.drag(80, 0, button="right")
    moved = page.picture
    assert moved["pan"][0] == pytest.approx(start["pan"][0] + 80, abs=1)
    assert moved["theta"] == start["theta"]
    page.tab.mouse.wheel(0, -100)
    assert page.picture["zoom"] > start["zoom"]
    assert page.tab.evaluate("() => scrollY") == 0


def test_a_cross_section_moves_and_never_tilts(page):
    page.run(THREE + "s.view(cross_section='z=0').window()")
    start = page.picture
    page.drag(90, 40)
    moved = page.picture
    assert (moved["phi"], moved["theta"]) == (start["phi"], start["theta"])
    assert moved["pan"] == pytest.approx([start["pan"][0] + 90, start["pan"][1] + 40], abs=1)


def test_a_cross_section_zooms_about_the_mouse(page):
    page.run(THREE + "s.view(cross_section='z=0', labels=True).window()")

    def place():
        (label,) = [la for la in page.picture["labels"] if la["tex"].startswith(r"x\ ")]
        return (label["left"] + label["right"]) / 2, (label["top"] + label["bottom"]) / 2

    x, y = place()
    box = page.tab.locator("#stage").bounding_box()
    page.tab.mouse.move(box["x"] + x, box["y"] + y)
    page.tab.mouse.wheel(0, 100)
    assert place() == pytest.approx((x, y), abs=2)      # what is under the mouse stays there


@pytest.mark.skipif(BROWSER not in ("chromium", "chrome"), reason="fingers through Chromium's CDP")
def test_fingers(new_page):
    page = new_page(viewport={"width": 390, "height": 844}, has_touch=True)
    page.run(THREE + "s.view().window()")
    page.tab.locator("#stage").scroll_into_view_if_needed()
    box = page.tab.locator("#stage").bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    cdp = page.context.new_cdp_session(page.tab)

    def touch(kind, *points):
        cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [
            {"x": px, "y": py, "id": i} for i, (px, py) in enumerate(points)]})

    start = page.picture
    touch("touchStart", (x, y))
    touch("touchMove", (x + 30, y))
    touch("touchMove", (x + 60, y))
    touch("touchEnd")
    turned = page.picture
    assert turned["theta"] < start["theta"] and turned["pan"] == start["pan"]
    touch("touchStart", (x - 30, y), (x + 30, y))
    touch("touchMove", (x - 45, y), (x + 45, y))
    touch("touchMove", (x - 60, y), (x + 60, y))
    touch("touchEnd")
    pinched = page.picture
    assert pinched["zoom"] > 1.5 * turned["zoom"] and pinched["theta"] == turned["theta"]


# -- switches, keys and several pictures ----------------------------------------------------------
def test_switches_and_keys(page):
    page.run(THREE + "s.view().title('Naslov').field_lines().window()")
    everything = page.picture
    for part, key, role in (("axes", "a", "axis"), ("names", "n", "name")):
        page.tab.click(f"[data-do={part}]")
        assert not [la for la in page.picture["labels"] if la["role"] == role]
        page.tab.focus("#stage")
        page.tab.keyboard.press(key)
        assert page.picture["labels"] == everything["labels"]
    for part, key, element in (("legend", "l", ".legend"), ("title", "t", ".title")):
        page.tab.click(f"[data-do={part}]")
        page.frames()
        assert page.tab.is_hidden(element)
        assert page.tab.get_attribute(f"[data-do={part}]", "aria-pressed") == "false"
        page.tab.focus("#stage")
        page.tab.keyboard.press(key)
        page.frames()
        assert page.tab.is_visible(element)


def test_the_views_own_switches_are_the_start(page):
    page.run(THREE + "s.view(axes=False, labels=False, legend=False).field_lines().window()")
    assert page.picture["shown"] == {"axes": False, "legend": False, "names": False,
                                     "title": True}
    assert page.picture["labels"] == []
    page.tab.click("[data-do=names]")
    assert [la["tex"] for la in page.picture["labels"]] == ["Q_{1}", "Q_{2}"]


def test_typing_is_not_a_command(page):
    page.run(THREE + "s.view().window()")
    page.tab.click(".cm-content")
    page.tab.keyboard.press("Control+End")
    page.tab.keyboard.type("\na")
    assert page.program.endswith("\na") and page.picture["shown"]["axes"]


def test_two_views_are_both_there(page):
    page.run(THREE + "s.view().window()\ns.view(cross_section='z=0').show()")
    assert page.picture["mode"] == "plane"
    page.tab.click("text=Slika 1")
    assert page.picture["mode"] == "3d"
    page.run("print(1)")
    assert page.tab.is_hidden("#tabs") and page.tab.is_visible("#empty")
