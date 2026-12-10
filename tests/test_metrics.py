"""Tests for kinematic_wave_solver.metrics, covering REQ-001-NSE in SPEC.md."""

import numpy as np
import pytest
from numpy.typing import NDArray

from kinematic_wave_solver.metrics import nash_sutcliffe_efficiency

# ---------------------------------------------------------------------------
# Acceptance criteria 1 and 2, plus other known values
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("simulated", "observed", "expected"),
    [
        # Criterion 1: a perfect simulation has no error.
        pytest.param([1.0, 3.0, 2.0], [1.0, 3.0, 2.0], 1.0, id="perfect"),
        # Criterion 2: the observed mean (2) matches the reference model.
        pytest.param([2.0, 2.0, 2.0], [1.0, 2.0, 3.0], 0.0, id="observed-mean"),
        # Squared errors sum to 2; squared deviations from the mean (3) sum
        # to 10, so NSE = 1 - 2 / 10 = 0.8.
        pytest.param(
            [2.0, 3.0, 2.0, 4.0, 4.0],
            [1.0, 3.0, 2.0, 5.0, 4.0],
            0.8,
            id="imperfect",
        ),
        # Squared errors sum to 8; squared deviations from the mean (2) sum
        # to 2, so NSE = 1 - 8 / 2 = -3.
        pytest.param([3.0, 2.0, 1.0], [1.0, 2.0, 3.0], -3.0, id="reversed"),
    ],
)
def test_nse_known_values(
    simulated: list[float], observed: list[float], expected: float
) -> None:
    result = nash_sutcliffe_efficiency(simulated, observed)
    assert result == pytest.approx(expected)


class SeriesLike:
    """Stand-in for ``pandas.Series`` in tests, without depending on pandas.

    It exposes its values only through NumPy's array protocol
    (``__array__``), which is how ``numpy.asarray`` reads a
    ``pandas.Series``. It is not iterable and has no length, so a test
    passes only if the function converts its inputs with NumPy.
    """

    def __init__(self, values: list[float]) -> None:
        self._values = values

    def __array__(
        self,
        dtype: np.dtype[np.float64] | None = None,
        copy: bool | None = None,
    ) -> NDArray[np.float64]:
        return np.asarray(self._values, dtype=np.float64)


def test_nse_accepts_lists_and_arrays_alike() -> None:
    simulated = [2.0, 3.0, 2.0, 4.0, 4.0]
    observed = [1.0, 3.0, 2.0, 5.0, 4.0]
    from_lists = nash_sutcliffe_efficiency(simulated, observed)
    from_arrays = nash_sutcliffe_efficiency(
        np.array(simulated), np.array(observed)
    )
    assert from_lists == pytest.approx(from_arrays)


def test_nse_accepts_series_like_inputs() -> None:
    simulated = [2.0, 3.0, 2.0, 4.0, 4.0]
    observed = [1.0, 3.0, 2.0, 5.0, 4.0]
    from_lists = nash_sutcliffe_efficiency(simulated, observed)
    from_series = nash_sutcliffe_efficiency(
        SeriesLike(simulated), SeriesLike(observed)
    )
    assert from_series == pytest.approx(from_lists)


def test_nse_series_like_with_missing_values_raises() -> None:
    # pandas stores missing values as NaN, which SPEC.md says to reject.
    with pytest.raises(ValueError, match="simulated must contain only finite"):
        nash_sutcliffe_efficiency(
            SeriesLike([1.0, np.nan, 3.0]), SeriesLike([1.0, 2.0, 3.0])
        )


# ---------------------------------------------------------------------------
# Acceptance criterion 3: constant observations
# ---------------------------------------------------------------------------


def test_nse_constant_observations_raise() -> None:
    with pytest.raises(ValueError, match="observed must not be constant"):
        nash_sutcliffe_efficiency([1.0, 2.0, 3.0], [2.0, 2.0, 2.0])


# ---------------------------------------------------------------------------
# Acceptance criterion 4: every invalid input listed under Raises
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("simulated", "observed", "message"),
    [
        pytest.param(
            [[1.0, 2.0]],
            [1.0, 2.0],
            "simulated must be one-dimensional",
            id="simulated-2d",
        ),
        pytest.param(
            [1.0, 2.0],
            [[1.0, 2.0]],
            "observed must be one-dimensional",
            id="observed-2d",
        ),
        pytest.param(
            [1.0, 2.0],
            [1.0, 2.0, 3.0],
            "must have the same length",
            id="length-mismatch",
        ),
        pytest.param([], [], "must not be empty", id="empty"),
        pytest.param(
            [1.0, np.nan],
            [1.0, 2.0],
            "simulated must contain only finite values",
            id="simulated-nan",
        ),
        pytest.param(
            [1.0, 2.0],
            [1.0, np.inf],
            "observed must contain only finite values",
            id="observed-inf",
        ),
    ],
)
def test_nse_invalid_inputs_raise(
    simulated: list[float] | list[list[float]],
    observed: list[float] | list[list[float]],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        nash_sutcliffe_efficiency(simulated, observed)


# ---------------------------------------------------------------------------
# Acceptance criterion 5: the return value is float-compatible
# ---------------------------------------------------------------------------


def test_nse_returns_a_float_compatible_value() -> None:
    result = nash_sutcliffe_efficiency([1.0, 2.0], [1.0, 3.0])
    assert isinstance(result, float)
