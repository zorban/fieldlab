"""User settings.

Change them by assignment, for example::

    import fieldlab.settings
    fieldlab.settings.formula_time_limit = 10    # seconds
    fieldlab.settings.alphabet = "latin"         # on-screen text in Serbian Latin
    fieldlab.settings.text_size = "large"        # larger text, for example on a projector
    fieldlab.settings.theme = "print"            # dark on white, for exams and handouts
"""

#: How long (in seconds) sympy may spend on one integral for a formula result (non-uniform
#: densities, total charge). When it takes longer, the result is numeric only.
formula_time_limit: float = 5.0

#: Alphabet of the words drawn on screen (legend, titles): "cyrillic" (Serbian Cyrillic, the
#: default) or "latin" (Serbian Latin). Symbols, formulas and names are always in Latin letters.
#: ``System.view(alphabet=...)`` overrides it for one view.
alphabet: str = "cyrillic"

#: Size of all text drawn on screen (names, values, ticks, legend, title): "small", "medium" (the
#: default) or "large", or a number from 0.5 to 3 that scales the medium size.
#: ``System.view(text_size=...)`` overrides it for one view.
text_size: str | float = "medium"

#: Colours of every view: "screen" (light text and lines on black, the default) or "print"
#: (white background, black text, darker colours; for exams and handouts).
#: ``System.view(theme=...)`` overrides it for one view.
theme: str = "screen"
