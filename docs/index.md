# kinematic_wave_solver

`kinematic_wave_solver` simulates runoff from a single, uniform hillslope (an
overland flow plane) during and after a storm. It solves the one-dimensional
kinematic wave equation with an explicit, first-order upwind finite-difference
scheme, given a rainfall rate, an infiltration rate, the slope, and Manning's
roughness, and its results can be checked against analytical solutions.

The package is in early development. The solver is available; a hydrograph
plot and a dimensionless form of the hydrograph are specified in `SPEC.md` and
will be documented here as they are added.

## Installation

The development environment is managed with [pixi](https://pixi.sh). After
installing pixi, clone the repository and run:

```bash
pixi install
```

## Usage

Simulate three hours on a 100 m plane with a 1% slope, under one hour of rain
at 50 mm/h and a constant infiltration capacity of 10 mm/h:

```python
from kinematic_wave_solver.overland_flow import simulate_overland_flow

result = simulate_overland_flow(
    plane_length=100.0,  # m
    slope=0.01,  # m/m
    roughness=0.1,  # s/m^(1/3)
    rainfall_rate=50.0,  # mm/h
    infiltration_rate=10.0,  # mm/h
    time_step=2.0,  # s
    number_of_rainfall_steps=1800,  # rain for 3600 s
    number_of_time_steps=5400,  # simulate 10800 s
    number_of_segments=50,  # grid spacing 100 m / 50 = 2 m
)
result.flow_depth.max()  # peak outlet depth, about 16.9 mm
result.total_infiltration  # about 14.2 mm
```

`result.time` is in seconds and `result.flow_depth` in millimeters, as
`result.units` records. See the [API reference](api.md) for the full
interface, the numerical scheme, and the errors it raises.

## Development

```bash
pixi run check   # format check, lint, type check, and tests
pixi run docs    # build this site into site/
```
