"""Tests of the basic behavior of simulate_overland_flow (REQ-002-KWS).

These cover return types, the shape of the time axis, units and their pint
compatibility, immutability, and every error the function can raise. Water
totals and the analytical solutions are tested in their own modules.
"""

import dataclasses
import math
from typing import TypedDict

import numpy as np
import pint
import pytest

from kinematic_wave_solver.overland_flow import (
    OverlandFlowResult,
    OverlandFlowResultUnits,
    UnitString,
    simulate_overland_flow,
)


class SimulationInputs(TypedDict):
    plane_length: float
    slope: float
    roughness: float
    rainfall_rate: float
    infiltration_rate: float
    time_step: float
    number_of_rainfall_steps: int
    number_of_time_steps: int
    number_of_segments: int


# The reference case in SPEC.md.
REFERENCE_CASE: SimulationInputs = {
    "plane_length": 100.0,
    "slope": 0.01,
    "roughness": 0.1,
    "rainfall_rate": 50.0,
    "infiltration_rate": 10.0,
    "time_step": 2.0,
    "number_of_rainfall_steps": 1800,
    "number_of_time_steps": 5400,
    "number_of_segments": 50,
}


@pytest.fixture(
    params=[
        REFERENCE_CASE,
        # No infiltration: the plane never dries after rain stops.
        {**REFERENCE_CASE, "infiltration_rate": 0.0},
        # Rain stops before equilibrium (t_r = 400 s < t_e = 1519.5 s).
        {**REFERENCE_CASE, "number_of_rainfall_steps": 200},
        # The fewest segments allowed, on a short, steep, smooth plane.
        {
            **REFERENCE_CASE,
            "plane_length": 10.0,
            "slope": 0.1,
            "roughness": 0.02,
            "number_of_segments": 2,
        },
    ],
    ids=["reference", "no-infiltration", "short-storm", "two-segments"],
)
def valid_inputs(request: pytest.FixtureRequest) -> SimulationInputs:
    inputs: SimulationInputs = request.param
    return inputs


def test_returns_result_with_documented_types(
    valid_inputs: SimulationInputs,
) -> None:
    result = simulate_overland_flow(**valid_inputs)
    assert isinstance(result, OverlandFlowResult)
    for array in (result.time, result.flow_depth):
        assert isinstance(array, np.ndarray)
        assert array.dtype == np.float64
        assert array.ndim == 1
    for total in (
        result.total_rainfall,
        result.total_infiltration,
        result.final_storage,
    ):
        assert isinstance(total, float)


@pytest.mark.parametrize(
    ("inputs", "number_of_times", "last_time"),
    [
        # 5400 steps of 2 s: 5401 times from 0 s to 5400 * 2 = 10800 s.
        (REFERENCE_CASE, 5401, 10800.0),
        # A single step of 2 s: times 0 s and 2 s.
        (
            {
                **REFERENCE_CASE,
                "number_of_rainfall_steps": 1,
                "number_of_time_steps": 1,
            },
            2,
            2.0,
        ),
    ],
    ids=["reference", "one-step"],
)
def test_time_axis_covers_every_step(
    inputs: SimulationInputs, number_of_times: int, last_time: float
) -> None:
    result = simulate_overland_flow(**inputs)
    assert result.time.shape == (number_of_times,)
    assert result.flow_depth.shape == (number_of_times,)
    assert result.time[0] == 0.0
    assert result.time[-1] == last_time
    np.testing.assert_array_equal(np.diff(result.time), inputs["time_step"])


@pytest.mark.parametrize("inputs", [REFERENCE_CASE], ids=["reference"])
def test_outlet_starts_dry(inputs: SimulationInputs) -> None:
    result = simulate_overland_flow(**inputs)
    assert result.flow_depth[0] == 0.0


@pytest.mark.parametrize("inputs", [REFERENCE_CASE], ids=["reference"])
def test_outlet_flows_while_rain_exceeds_infiltration(
    inputs: SimulationInputs,
) -> None:
    result = simulate_overland_flow(**inputs)
    # Rain falls until 1800 steps * 2 s = 3600 s.
    during_rain = (result.time > 0.0) & (result.time <= 3600.0)
    assert np.all(result.flow_depth[during_rain] > 0.0)


def test_flow_depth_is_never_negative(valid_inputs: SimulationInputs) -> None:
    result = simulate_overland_flow(**valid_inputs)
    assert np.all(result.flow_depth >= 0.0)


@pytest.mark.parametrize("inputs", [REFERENCE_CASE], ids=["reference"])
def test_units_match_each_attribute(inputs: SimulationInputs) -> None:
    result = simulate_overland_flow(**inputs)
    assert result.units == OverlandFlowResultUnits(
        time=UnitString.SECOND,
        flow_depth=UnitString.MILLIMETER,
        total_rainfall=UnitString.MILLIMETER,
        total_infiltration=UnitString.MILLIMETER,
        final_storage=UnitString.MILLIMETER,
    )


def test_unit_fields_cannot_be_reassigned() -> None:
    result = simulate_overland_flow(**REFERENCE_CASE)
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.units.time = UnitString.MILLIMETER  # type: ignore[misc]  # frozen


def test_unit_fields_name_every_result_attribute() -> None:
    unit_names = [
        field.name for field in dataclasses.fields(OverlandFlowResultUnits)
    ]
    result_names = [
        field.name
        for field in dataclasses.fields(OverlandFlowResult)
        if field.name != "units"
    ]
    assert sorted(unit_names) == sorted(result_names)


@pytest.mark.parametrize(
    ("unit", "plain_string"),
    [
        (UnitString.SECOND, "s"),
        (UnitString.MILLIMETER, "mm"),
        (UnitString.DIMENSIONLESS, "dimensionless"),
    ],
)
def test_unit_strings_equal_their_plain_values(
    unit: UnitString, plain_string: str
) -> None:
    assert unit == plain_string


@pytest.mark.parametrize(
    ("unit", "dimensionality"),
    [
        (UnitString.SECOND, "[time]"),
        (UnitString.MILLIMETER, "[length]"),
        # pint writes "no dimensions" as an empty dimensionality string.
        (UnitString.DIMENSIONLESS, ""),
    ],
)
def test_unit_strings_parse_with_pint(
    unit: UnitString, dimensionality: str
) -> None:
    registry = pint.UnitRegistry()
    assert registry.Unit(unit).dimensionality == registry.get_dimensionality(
        dimensionality
    )


def test_every_unit_string_is_tested() -> None:
    # The two tests above list members by hand; this catches a new member
    # that was added to UnitString without a pint test.
    assert set(UnitString) == {
        UnitString.SECOND,
        UnitString.MILLIMETER,
        UnitString.DIMENSIONLESS,
    }


def test_attributes_cannot_be_reassigned() -> None:
    result = simulate_overland_flow(**REFERENCE_CASE)
    with pytest.raises(dataclasses.FrozenInstanceError):
        result.final_storage = 1.0  # type: ignore[misc]  # frozen dataclass


@pytest.mark.parametrize("attribute", ["time", "flow_depth"])
def test_arrays_are_read_only(attribute: str) -> None:
    result = simulate_overland_flow(**REFERENCE_CASE)
    array = getattr(result, attribute)
    with pytest.raises(ValueError, match="read-only"):
        array[0] = 1.0


def test_results_compare_by_identity() -> None:
    first = simulate_overland_flow(**REFERENCE_CASE)
    second = simulate_overland_flow(**REFERENCE_CASE)
    assert first == first
    assert first != second


@pytest.mark.parametrize(
    "inputs",
    [
        # Rain for every step.
        {**REFERENCE_CASE, "number_of_rainfall_steps": 5400},
        # No rain at all.
        {**REFERENCE_CASE, "number_of_rainfall_steps": 0},
        # The fewest segments allowed.
        {**REFERENCE_CASE, "number_of_segments": 2},
    ],
    ids=["rain-every-step", "no-rain-steps", "two-segments"],
)
def test_accepts_boundary_values(inputs: SimulationInputs) -> None:
    result = simulate_overland_flow(**inputs)
    assert result.flow_depth.shape == (inputs["number_of_time_steps"] + 1,)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"plane_length": math.nan}, "plane_length must be finite"),
        ({"slope": math.inf}, "slope must be finite"),
        ({"roughness": -math.inf}, "roughness must be finite"),
        ({"rainfall_rate": math.nan}, "rainfall_rate must be finite"),
        ({"infiltration_rate": math.inf}, "infiltration_rate must be finite"),
        ({"time_step": math.nan}, "time_step must be finite"),
        ({"plane_length": 0.0}, "plane_length must be greater than zero"),
        ({"slope": -0.01}, "slope must be greater than zero"),
        ({"roughness": 0.0}, "roughness must be greater than zero"),
        ({"time_step": -2.0}, "time_step must be greater than zero"),
        ({"rainfall_rate": -1.0}, "rainfall_rate must not be negative"),
        (
            {"infiltration_rate": -1.0},
            "infiltration_rate must not be negative",
        ),
        (
            {"number_of_time_steps": 0, "number_of_rainfall_steps": 0},
            "number_of_time_steps must be at least 1",
        ),
        (
            {"number_of_rainfall_steps": -1},
            "number_of_rainfall_steps must be from 0",
        ),
        (
            {"number_of_rainfall_steps": 5401},
            "number_of_rainfall_steps must be from 0",
        ),
        ({"number_of_segments": 1}, "number_of_segments must be at least 2"),
        # SPEC.md: dt = 20 s and 100 segments (dx = 1 m) give a Courant
        # number of (5/3) * 1.0 * 0.016883**(2/3) * 20 / 1 = 2.19.
        (
            {"time_step": 20.0, "number_of_segments": 100},
            "Courant number of 2.19",
        ),
    ],
)
def test_invalid_input_raises_value_error(
    changes: dict[str, float], message: str
) -> None:
    inputs = {**REFERENCE_CASE, **changes}
    with pytest.raises(ValueError, match=message):
        # The merged dict mixes float and int values, which mypy cannot match
        # to the keyword types; the values themselves are the point here.
        simulate_overland_flow(**inputs)  # type: ignore[arg-type]


def test_courant_check_skipped_without_rainfall_excess() -> None:
    # The same grid as the Courant failure above, but infiltration equals
    # rainfall, so there is no rainfall excess and no equilibrium depth.
    inputs: SimulationInputs = {
        **REFERENCE_CASE,
        "infiltration_rate": 50.0,
        "time_step": 20.0,
        "number_of_segments": 100,
    }
    result = simulate_overland_flow(**inputs)
    assert result.flow_depth.shape == (5401,)
