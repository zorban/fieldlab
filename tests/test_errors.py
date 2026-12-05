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
