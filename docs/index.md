# kinematic_wave_solver

`kinematic_wave_solver` simulates runoff from a single, uniform hillslope (an
overland flow plane) during and after a storm. It solves the one-dimensional
kinematic wave equation with an explicit, first-order upwind finite-difference
scheme, given a rainfall rate, an infiltration rate, the slope, and Manning's
roughness, and its results can be checked against analytical solutions.

The package is in early development. The solver, a hydrograph plot, and a
dimensionless form of the hydrograph are specified in `SPEC.md` and will be
documented here as they are added.

## Installation

The development environment is managed with [pixi](https://pixi.sh). After
installing pixi, clone the repository and run:

```bash
pixi install
```

## Development

```bash
pixi run check   # format check, lint, type check, and tests
pixi run docs    # build this site into site/
```
