"""User settings.

Change them by assignment, for example::

    import fieldlab.settings
    fieldlab.settings.formula_time_limit = 10    # seconds
"""

#: How long (in seconds) sympy may spend on one integral for a formula result (non-uniform
#: densities, total charge). When it takes longer, the result is numeric only.
formula_time_limit: float = 5.0
