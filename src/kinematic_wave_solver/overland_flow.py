"""Simulate the outlet hydrograph of an overland flow plane.

The plane is a single, uniform hillslope of unit width. Water depth on the
plane obeys the one-dimensional kinematic wave equation with Manning's
equation, solved with an explicit, first-order upwind scheme in conservation
form. All computation is in SI units; rates are given in millimeters per hour
and depths are returned in millimeters.
"""

import math
from dataclasses import dataclass
from enum import StrEnum

import numpy as np
from numpy.typing import NDArray

SECONDS_PER_HOUR: float = 3600.0
"""Number of seconds in one hour."""

MILLIMETERS_PER_METER: float = 1000.0
"""Number of millimeters in one meter."""

MANNING_EXPONENT: float = 5.0 / 3.0
"""Exponent on flow depth in Manning's equation for a wide plane."""


class UnitString(StrEnum):
    """Unit of a result value, as a string that pint can parse.

    Each member's value is a unit expression, written with SI symbols, that
    the default unit registry of the pint package parses. Because members
    are strings, they compare equal to their plain string values, and a
    value with its unit can become a pint quantity, for example
    ``pint.UnitRegistry().Quantity(result.final_storage,
    result.units.final_storage)``. pint is not needed to run the package.
    """

    SECOND = "s"
    """Seconds."""

    MILLIMETER = "mm"
    """Millimeters."""

    DIMENSIONLESS = "dimensionless"
    """A dimensionless value."""


@dataclass(frozen=True)
class OverlandFlowResultUnits:
    """Unit of each value in an ``OverlandFlowResult``.

    Each field has the same name as the ``OverlandFlowResult`` attribute it
    describes.

    Attributes
    ----------
    time : UnitString
        Unit of ``time``.
    flow_depth : UnitString
        Unit of ``flow_depth``.
    total_rainfall : UnitString
        Unit of ``total_rainfall``.
    total_infiltration : UnitString
        Unit of ``total_infiltration``.
    final_storage : UnitString
        Unit of ``final_storage``.
    """

    time: UnitString
    flow_depth: UnitString
    total_rainfall: UnitString
    total_infiltration: UnitString
    final_storage: UnitString


@dataclass(frozen=True, eq=False)
class OverlandFlowResult:
    """Outlet hydrograph and water totals of an overland flow simulation.

    Results compare by identity; compare their fields to compare values.

    Attributes
    ----------
    time : numpy.ndarray
        Read-only one-dimensional array of the time at every time step, in
        the unit given by ``units.time``.
    flow_depth : numpy.ndarray
        Read-only one-dimensional array, the same length as ``time``, of flow
        depth at the outlet, in the unit given by ``units.flow_depth``.
    total_rainfall : float
        Accumulated rainfall over the whole simulation, as a depth of water
        per unit area of the plane, in the unit given by
        ``units.total_rainfall``.
    total_infiltration : float
        Accumulated infiltration over the whole simulation, as a depth of
        water per unit area of the plane, in the unit given by
        ``units.total_infiltration``.
    final_storage : float
        Water on the plane at the end of the simulation, as a depth per unit
        area of the plane, in the unit given by ``units.final_storage``.
    units : OverlandFlowResultUnits
        Unit of each attribute above, as a ``UnitString`` that pint can
        parse.
    """

    time: NDArray[np.float64]
    flow_depth: NDArray[np.float64]
    total_rainfall: float
    total_infiltration: float
    final_storage: float
    units: OverlandFlowResultUnits


def simulate_overland_flow(
    *,
    plane_length: float,
    slope: float,
    roughness: float,
    rainfall_rate: float,
    infiltration_rate: float,
    time_step: float,
    number_of_rainfall_steps: int,
    number_of_time_steps: int,
    number_of_segments: int,
) -> OverlandFlowResult:
    r"""Simulate the flow depth at the outlet of an overland flow plane.

    Rain falls at a constant rate for the first ``number_of_rainfall_steps``
    time steps and then stops. Infiltration removes water at a constant
    capacity for the whole simulation, but never more than is on the
    surface. The plane starts dry and receives no inflow at its top.

    Parameters
    ----------
    plane_length : float
        Length of the plane along the flow path, in meters.
    slope : float
        Bed slope of the plane, in meters per meter.
    roughness : float
        Manning roughness coefficient, in seconds per meter to the one-third
        power.
    rainfall_rate : float
        Constant rainfall rate while rain falls, in millimeters per hour.
    infiltration_rate : float
        Constant infiltration capacity for the whole simulation, in
        millimeters per hour.
    time_step : float
        Computation time step, in seconds.
    number_of_rainfall_steps : int
        Number of time steps, from the start, during which rain falls.
    number_of_time_steps : int
        Total number of time steps to simulate.
    number_of_segments : int
        Number of equal distance steps along the plane.

    Returns
    -------
    OverlandFlowResult
        Time in seconds, outlet flow depth in millimeters, and the rainfall,
        infiltration, and final storage totals in millimeters.

    Raises
    ------
    ValueError
        If an argument is not finite; if ``plane_length``, ``slope``,
        ``roughness``, or ``time_step`` is not greater than zero; if
        ``rainfall_rate`` or ``infiltration_rate`` is negative; if
        ``number_of_time_steps`` is less than 1; if
        ``number_of_rainfall_steps`` is negative or greater than
        ``number_of_time_steps``; if ``number_of_segments`` is less than 2;
        or if the rainfall rate exceeds the infiltration rate and the
        Courant number at the equilibrium depth is greater than 1.

    Notes
    -----
    With $\alpha = S_0^{1/2} / n$ and $m = 5/3$, each time step updates the
    depth $h$ at nodes $i = 1, \ldots, N$, with $h_0 = 0$:

    $$\tilde{h}_{i,k+1} = h_{i,k} + \Delta t \, r_k
    - \frac{\alpha \, \Delta t}{\Delta x}
    \left( h_{i,k}^{m} - h_{i-1,k}^{m} \right)$$

    ``h_tilde[i] = h[i] + dt * r - alpha * dt / dx * (h[i]**m - h[i-1]**m)``

    $$h_{i,k+1} = \tilde{h}_{i,k+1}
    - \min \left( \Delta t \, f, \; \tilde{h}_{i,k+1} \right)$$

    ``h_new[i] = h_tilde[i] - min(dt * f, h_tilde[i])``

    The scheme is stable when the Courant number $c \, \Delta t / \Delta x$
    is at most 1, where $c = m \, \alpha \, h_e^{m-1}$ is the kinematic wave
    speed at the equilibrium depth $h_e = (i_e L / \alpha)^{1/m}$ and
    $i_e = r - f$ is the rainfall excess.

    ``courant = m * alpha * h_e**(m - 1) * dt / dx``

    References
    ----------
    .. [1] U.S. Army Corps of Engineers, Hydrologic Engineering Center.
       (n.d.). Kinematic wave transform model. *HEC-HMS Technical Reference
       Manual*. Retrieved December 14, 2026, from
       https://www.hec.usace.army.mil/confluence/hmsdocs/hmstrm/transform/kinematic-wave-transform-model

    Examples
    --------
    >>> result = simulate_overland_flow(
    ...     plane_length=100.0,
    ...     slope=0.01,
    ...     roughness=0.1,
    ...     rainfall_rate=50.0,
    ...     infiltration_rate=10.0,
    ...     time_step=2.0,
    ...     number_of_rainfall_steps=1800,
    ...     number_of_time_steps=5400,
    ...     number_of_segments=50,
    ... )
    >>> float(result.time[-1])
    10800.0
    """
    _validate_arguments(
        plane_length=plane_length,
        slope=slope,
        roughness=roughness,
        rainfall_rate=rainfall_rate,
        infiltration_rate=infiltration_rate,
        time_step=time_step,
        number_of_rainfall_steps=number_of_rainfall_steps,
        number_of_time_steps=number_of_time_steps,
        number_of_segments=number_of_segments,
    )

    rainfall_rate_si = rainfall_rate / MILLIMETERS_PER_METER / SECONDS_PER_HOUR
    infiltration_rate_si = (
        infiltration_rate / MILLIMETERS_PER_METER / SECONDS_PER_HOUR
    )
    manning_coefficient = math.sqrt(slope) / roughness
    segment_length = plane_length / number_of_segments

    if rainfall_rate_si > infiltration_rate_si:
        courant_number = _courant_number(
            plane_length=plane_length,
            manning_coefficient=manning_coefficient,
            rainfall_excess=rainfall_rate_si - infiltration_rate_si,
            time_step=time_step,
            segment_length=segment_length,
        )
        if courant_number > 1.0:
            raise ValueError(
                f"time_step and number_of_segments give a Courant number of "
                f"{courant_number:.3g} at the equilibrium depth; it must be "
                f"at most 1. Use a shorter time_step or fewer segments."
            )

    outlet_depth, infiltrated_depth_sum, final_depth = _advance(
        manning_coefficient=manning_coefficient,
        rainfall_rate=rainfall_rate_si,
        infiltration_rate=infiltration_rate_si,
        time_step=time_step,
        segment_length=segment_length,
        number_of_rainfall_steps=number_of_rainfall_steps,
        number_of_time_steps=number_of_time_steps,
        number_of_segments=number_of_segments,
    )

    time = np.arange(number_of_time_steps + 1, dtype=np.float64) * time_step
    flow_depth = outlet_depth * MILLIMETERS_PER_METER
    time.flags.writeable = False
    flow_depth.flags.writeable = False

    # SPEC.md defines total rainfall as dt * sum(r_k). Since r_k is the
    # constant rate for the first K_r steps and 0 after, that sum equals
    # dt * K_r * r, computed here directly to avoid summation round-off.
    total_rainfall = (
        time_step
        * number_of_rainfall_steps
        * rainfall_rate_si
        * MILLIMETERS_PER_METER
    )
    total_infiltration = (
        infiltrated_depth_sum / number_of_segments * MILLIMETERS_PER_METER
    )
    final_storage = float(np.mean(final_depth)) * MILLIMETERS_PER_METER

    return OverlandFlowResult(
        time=time,
        flow_depth=flow_depth,
        total_rainfall=total_rainfall,
        total_infiltration=total_infiltration,
        final_storage=final_storage,
        units=OverlandFlowResultUnits(
            time=UnitString.SECOND,
            flow_depth=UnitString.MILLIMETER,
            total_rainfall=UnitString.MILLIMETER,
            total_infiltration=UnitString.MILLIMETER,
            final_storage=UnitString.MILLIMETER,
        ),
    )


def _validate_arguments(
    *,
    plane_length: float,
    slope: float,
    roughness: float,
    rainfall_rate: float,
    infiltration_rate: float,
    time_step: float,
    number_of_rainfall_steps: int,
    number_of_time_steps: int,
    number_of_segments: int,
) -> None:
    """Raise ValueError if any argument breaks a rule of the public API."""
    arguments: dict[str, float] = {
        "plane_length": plane_length,
        "slope": slope,
        "roughness": roughness,
        "rainfall_rate": rainfall_rate,
        "infiltration_rate": infiltration_rate,
        "time_step": time_step,
        "number_of_rainfall_steps": number_of_rainfall_steps,
        "number_of_time_steps": number_of_time_steps,
        "number_of_segments": number_of_segments,
    }
    for name, value in arguments.items():
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite, got {value}.")
    for name in ("plane_length", "slope", "roughness", "time_step"):
        if arguments[name] <= 0.0:
            raise ValueError(
                f"{name} must be greater than zero, got {arguments[name]}."
            )
    for name in ("rainfall_rate", "infiltration_rate"):
        if arguments[name] < 0.0:
            raise ValueError(
                f"{name} must not be negative, got {arguments[name]}."
            )
    if number_of_time_steps < 1:
        raise ValueError(
            f"number_of_time_steps must be at least 1, "
            f"got {number_of_time_steps}."
        )
    if not 0 <= number_of_rainfall_steps <= number_of_time_steps:
        raise ValueError(
            f"number_of_rainfall_steps must be from 0 to "
            f"number_of_time_steps ({number_of_time_steps}), "
            f"got {number_of_rainfall_steps}."
        )
    if number_of_segments < 2:
        raise ValueError(
            f"number_of_segments must be at least 2, got {number_of_segments}."
        )


def _courant_number(
    *,
    plane_length: float,
    manning_coefficient: float,
    rainfall_excess: float,
    time_step: float,
    segment_length: float,
) -> float:
    """Return the Courant number at the equilibrium depth, in SI units."""
    # math.pow, not **, because float ** float is typed as Any.
    equilibrium_depth = math.pow(
        rainfall_excess * plane_length / manning_coefficient,
        1.0 / MANNING_EXPONENT,
    )
    wave_speed = (
        MANNING_EXPONENT
        * manning_coefficient
        * math.pow(equilibrium_depth, MANNING_EXPONENT - 1.0)
    )
    return wave_speed * time_step / segment_length


def _advance(
    *,
    manning_coefficient: float,
    rainfall_rate: float,
    infiltration_rate: float,
    time_step: float,
    segment_length: float,
    number_of_rainfall_steps: int,
    number_of_time_steps: int,
    number_of_segments: int,
) -> tuple[NDArray[np.float64], float, NDArray[np.float64]]:
    """Run the scheme and return depths and summed infiltration, in meters.

    Returns the outlet depth at every time, the infiltrated depth summed over
    nodes 1 to N and all time steps, and the final depths at nodes 1 to N.
    """
    flux_factor = manning_coefficient * time_step / segment_length
    infiltration_capacity = time_step * infiltration_rate
    # depth[0] is the upstream node, held at zero (no inflow).
    depth = np.zeros(number_of_segments + 1, dtype=np.float64)
    outlet_depth = np.zeros(number_of_time_steps + 1, dtype=np.float64)
    infiltrated_depth_sum = 0.0
    for timestep_index in range(number_of_time_steps):
        rainfall_depth = (
            time_step * rainfall_rate
            if timestep_index < number_of_rainfall_steps
            else 0.0
        )
        discharge_term = depth**MANNING_EXPONENT
        intermediate_depth = (
            depth[1:]
            + rainfall_depth
            - flux_factor * (discharge_term[1:] - discharge_term[:-1])
        )
        infiltrated_depth = np.minimum(
            infiltration_capacity, intermediate_depth
        )
        depth[1:] = intermediate_depth - infiltrated_depth
        infiltrated_depth_sum += float(np.sum(infiltrated_depth))
        outlet_depth[timestep_index + 1] = depth[-1]
    return outlet_depth, infiltrated_depth_sum, depth[1:].copy()
