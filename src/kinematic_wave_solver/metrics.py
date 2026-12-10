"""Evaluation metrics that compare simulated and observed streamflow.

Implements ``REQ-001-NSE`` in ``SPEC.md``.
"""

import numpy as np
from numpy.typing import ArrayLike, NDArray

__all__ = ["nash_sutcliffe_efficiency"]


def _validate_series(
    simulated: ArrayLike, observed: ArrayLike
) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Convert both series to float arrays and check that they can be compared.

    Parameters
    ----------
    simulated : array_like
        Simulated values.
    observed : array_like
        Observed values.

    Returns
    -------
    tuple of numpy.ndarray
        ``simulated`` and ``observed`` as one-dimensional float64 arrays.

    Raises
    ------
    ValueError
        If either series is not one-dimensional, the lengths differ, the
        series are empty, or any value is not finite.
    """
    simulated_array = np.asarray(simulated, dtype=np.float64)
    observed_array = np.asarray(observed, dtype=np.float64)
    for name, array in (
        ("simulated", simulated_array),
        ("observed", observed_array),
    ):
        if array.ndim != 1:
            raise ValueError(
                f"{name} must be one-dimensional, got {array.ndim} dimensions."
            )
    if simulated_array.size != observed_array.size:
        raise ValueError(
            "simulated and observed must have the same length, got "
            f"{simulated_array.size} and {observed_array.size}."
        )
    if simulated_array.size == 0:
        raise ValueError("simulated and observed must not be empty.")
    for name, array in (
        ("simulated", simulated_array),
        ("observed", observed_array),
    ):
        if not np.all(np.isfinite(array)):
            raise ValueError(f"{name} must contain only finite values.")
    return simulated_array, observed_array


def nash_sutcliffe_efficiency(
    simulated: ArrayLike, observed: ArrayLike
) -> float:
    r"""Compute the Nash-Sutcliffe efficiency (NSE).

    Parameters
    ----------
    simulated : array_like
        Simulated streamflow, in any flow unit.
    observed : array_like
        Observed streamflow, in the same unit as ``simulated``.

    Returns
    -------
    float
        Dimensionless efficiency, from negative infinity to 1. A value of 1
        is a perfect fit, and 0 means the simulation is no better than the
        mean of the observations.

    Raises
    ------
    ValueError
        If either input is not one-dimensional, the lengths differ, the
        inputs are empty, any value is not finite, or the observations are
        constant.

    Notes
    -----
    $$
    \mathrm{NSE} = 1 - \frac{\sum_{t=1}^{n} (S_t - O_t)^2}
    {\sum_{t=1}^{n} (O_t - \bar{O})^2}
    $$

    where $S_t$ and $O_t$ are the simulated and observed values at
    timestep $t$, $n$ is the number of timesteps, and $\bar{O}$ is the mean
    of the observations. In code-style names:

    ``NSE = 1 - sum((simulated - observed)**2)
    / sum((observed - mean(observed))**2)``

    Because errors are squared, NSE is most sensitive to errors at high
    flows.

    References
    ----------
    .. [1] Nash, J. E., & Sutcliffe, J. V. (1970). River flow forecasting
       through conceptual models part I — A discussion of principles.
       *Journal of Hydrology, 10*(3), 282-290.
       https://doi.org/10.1016/0022-1694(70)90255-6
    """
    simulated_array, observed_array = _validate_series(simulated, observed)
    sum_of_squared_errors = float(
        np.sum((simulated_array - observed_array) ** 2)
    )
    sum_of_squared_deviations = float(
        np.sum((observed_array - observed_array.mean()) ** 2)
    )
    if sum_of_squared_deviations == 0.0:
        raise ValueError(
            "observed must not be constant; NSE is undefined when the "
            "observations do not vary."
        )
    return 1.0 - sum_of_squared_errors / sum_of_squared_deviations
