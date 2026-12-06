"""User settings.

Change them by assignment, for example::

    import fieldlab.settings
    fieldlab.settings.formula_time_limit = 10    # seconds
    fieldlab.settings.alphabet = "latin"         # on-screen text in Serbian Latin
"""

#: How long (in seconds) sympy may spend on one integral for a formula result (non-uniform
#: densities, total charge). When it takes longer, the result is numeric only.
formula_time_limit: float = 5.0

#: Alphabet of the words drawn on screen (legend, titles): "cyrillic" (Serbian Cyrillic, the
#: default) or "latin" (Serbian Latin). Symbols, formulas and names are always in Latin letters.
#: ``System.view(alphabet=...)`` overrides it for one view.
alphabet: str = "cyrillic"
