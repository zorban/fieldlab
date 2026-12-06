"""Names as TeX, on-screen texts in both alphabets, SI formatting (design D13)."""

import re

import pytest

from fieldlab import InvalidInputError, settings
from fieldlab.viz.labels import si_tex, to_tex
from fieldlab.viz.style import (
    ALPHABETS,
    TEXTS,
    charge_color,
    format_si,
    resolve_alphabet,
    text_parts,
)

CYRILLIC = re.compile(r"[Ѐ-ӿ]")
LATIN = re.compile(r"[A-Za-zčćšžđČĆŠŽĐ]")


@pytest.mark.parametrize("name,tex", [
    ("Q3", "Q_{3}"), ("Q_ab", "Q_{ab}"), ("A", "A"), ("Q12", "Q_{12}"),
    ("Ring1", r"\mathrm{Ring}_{1}"), ("x$", r"\mathrm{x\$}"), ("Q'", "Q'"),
])
def test_to_tex(name, tex):
    assert to_tex(name) == tex


def test_every_text_exists_in_both_alphabets():
    assert set(TEXTS) == set(ALPHABETS)
    assert set(TEXTS["cyrillic"]) == set(TEXTS["latin"])
    for key in TEXTS["latin"]:
        assert ([p for p in text_parts(TEXTS["latin"][key]) if p[0] == "symbol"]
                == [p for p in text_parts(TEXTS["cyrillic"][key]) if p[0] == "symbol"]), key


def test_alphabets_do_not_mix():
    for key, text in TEXTS["latin"].items():
        assert not CYRILLIC.search(text), key
    for key, text in TEXTS["cyrillic"].items():
        prose = "".join(t for kind, t in text_parts(text) if kind == "text")
        assert not LATIN.search(prose), key


def test_resolve_alphabet(monkeypatch):
    assert resolve_alphabet(None) == "cyrillic"
    monkeypatch.setattr(settings, "alphabet", "latin")
    assert resolve_alphabet(None) == "latin"
    assert resolve_alphabet("cyrillic") == "cyrillic"
    with pytest.raises(InvalidInputError, match=r'"cyrillic".*"latin"'):
        resolve_alphabet("greek")


@pytest.mark.parametrize("value,unit,text", [
    (1200, "V", "1,2 kV"), (0, "V", "0 V"), (-0.05, "V", "−50 mV"), (2.5e-6, "V", "2,5 μV"),
    (12.345, "V", "12,3 V"), (999.96, "V", "1 kV"), (1e-12, "N", "1 pN"), (150, "V", "150 V"),
])
def test_format_si(value, unit, text):
    assert format_si(value, unit) == text


def test_si_tex():
    assert si_tex("1,2 kV") == r"1{,}2\,\mathrm{kV}"
    assert si_tex("2,5 μV") == r"2{,}5\,\mathrm{\mu V}"


def test_charge_colors():
    assert charge_color(1) == "#E53935" and charge_color(-1) == "#1E88E5"
    assert charge_color(0) == "#9E9E9E"
    assert charge_color(0, scale=1) == "#9E9E9E"
    assert charge_color(1, scale=1) == "#E53935"
