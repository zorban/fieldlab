"""FieldLab error types.

Every error derives from :class:`FieldLabError` and also from the matching built-in exception,
so ``except ValueError`` keeps working. Messages say what was wrong and what to do instead.
"""


class FieldLabError(Exception):
    """Base class for all FieldLab errors.

    Example::

        from fieldlab import FieldLabError, Ring
        try:
            Ring(-1, Q=1e-9)
        except FieldLabError as err:      # catches every FieldLab error
            print(err)
    """


class InvalidInputError(FieldLabError, ValueError):
    """A parameter has a wrong value or form (for example a negative radius).

    Example::

        from fieldlab import InvalidInputError, Ring
        try:
            Ring(-1, Q=1e-9)
        except InvalidInputError as err:
            print(err)                    # Ring radius must be positive; got -1
    """


class SingularPointError(FieldLabError, ValueError):
    """The field or potential is not defined at the requested point.

    Example::

        from fieldlab import PointCharge, SingularPointError, System
        s = System()
        s.add(PointCharge(1e-9))
        try:
            s.E(at=(0, 0, 0))             # at the charge itself
        except SingularPointError as err:
            print(err)
    """


class ReferenceRequiredError(FieldLabError, ValueError):
    """A potential was requested where it needs a reference point (infinite sources).

    Example::

        from fieldlab import InfiniteLine, ReferenceRequiredError, System
        s = System()
        s.add(InfiniteLine(1e-9))
        try:
            s.V(at=(1, 0, 0))
        except ReferenceRequiredError as err:
            print(err)                    # suggests System(reference=...) or voltage(A, B)
    """


class NotSupportedError(FieldLabError, NotImplementedError):
    """The request is valid physics, but FieldLab does not support it yet.

    Example::

        from fieldlab import InfiniteLine, NotSupportedError, System
        s = System()
        line = s.add(InfiniteLine(1e-9))
        try:
            s.force_on(line)
        except NotSupportedError as err:
            print(err)                    # forces on infinite bodies are not supported yet
    """


class DisplayError(FieldLabError, RuntimeError):
    """A window cannot be opened: there is no graphical display or no usable OpenGL.

    This happens over SSH, on a server, or in WSL without a desktop. Images and videos still work.

    Example::

        from fieldlab import DisplayError, PointCharge, System
        s = System()
        s.add(PointCharge(1e-9))
        view = s.view()
        try:
            view.window()
        except DisplayError as err:
            print(err)                    # suggests view.show() or view.render(...)
    """


class FieldLabWarning(UserWarning):
    """Something is drawn or calculated, but it may not show what you expect.

    For example, a cross-section through a plane that is not a plane of symmetry shows only the
    in-plane part of the field.

    Example (turn these warnings into errors)::

        import warnings
        from fieldlab import FieldLabWarning
        warnings.simplefilter("error", FieldLabWarning)
    """


__all__ = [
    "DisplayError",
    "FieldLabError",
    "FieldLabWarning",
    "InvalidInputError",
    "NotSupportedError",
    "ReferenceRequiredError",
    "SingularPointError",
]
