"""Error hierarchy (design D10)."""

import pytest

from fieldlab.errors import (
    FieldLabError,
    InvalidInputError,
    NotSupportedError,
    ReferenceRequiredError,
    SingularPointError,
)


@pytest.mark.parametrize(
    "error,builtin",
    [
        (InvalidInputError, ValueError),
        (SingularPointError, ValueError),
        (ReferenceRequiredError, ValueError),
        (NotSupportedError, NotImplementedError),
    ],
)
def test_catchable_as_fieldlab_error_and_builtin(error, builtin):
    with pytest.raises(FieldLabError):
        raise error("x")
    with pytest.raises(builtin):
        raise error("x")


def test_fieldlab_warning_is_a_user_warning_and_can_be_made_an_error():
    import warnings

    from fieldlab import FieldLabWarning

    assert issubclass(FieldLabWarning, UserWarning)
    with warnings.catch_warnings():
        warnings.simplefilter("error", FieldLabWarning)
        with pytest.raises(FieldLabWarning):
            warnings.warn("projection", FieldLabWarning, stacklevel=1)


def test_display_error():
    from fieldlab import DisplayError, FieldLabError

    assert issubclass(DisplayError, FieldLabError)
    assert issubclass(DisplayError, RuntimeError)
    with pytest.raises(RuntimeError, match="no display"):
        raise DisplayError("no display")
