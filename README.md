# claude-kinematic-wave

[![CI](https://github.com/jarq6c/claude-kinematic-wave/actions/workflows/ci.yml/badge.svg)](https://github.com/jarq6c/claude-kinematic-wave/actions/workflows/ci.yml)
[![Docs](https://github.com/jarq6c/claude-kinematic-wave/actions/workflows/docs.yml/badge.svg)](https://jarq6c.github.io/claude-kinematic-wave/)

`kinematic_wave_solver` is a small, readable Python package that simulates
runoff from a single, uniform hillslope (an overland flow plane) during and
after a storm. It solves the one-dimensional kinematic wave equation with an
explicit, first-order upwind finite-difference scheme, given a rainfall rate,
an infiltration rate, the slope, and Manning's roughness. Its results can be
checked against analytical solutions, which makes it useful for teaching and
for testing ideas.

The package is in early development. [SPEC.md](SPEC.md) describes what it
provides:

- `simulate_overland_flow` (available): the flow depth hydrograph at the
  outlet, with water balance totals (REQ-002-KWS);
- `plot_hydrograph` (planned): a Plotly figure of the hydrograph (REQ-003-PLOT);
- `make_dimensionless` (planned): the hydrograph scaled to dimensionless form
  (REQ-004-DIM).

## Installation

The development environment is managed with [pixi](https://pixi.sh). After
installing pixi, clone the repository and run:

```bash
pixi install
```

## Development

```bash
pixi run check   # format check, lint, type check, and tests
pixi run docs    # build the documentation site into site/
```

The [documentation site](https://jarq6c.github.io/claude-kinematic-wave/)
publishes from `main`.

This project is developed with [Claude Code](https://code.claude.com/docs).
[CLAUDE.md](CLAUDE.md) describes the workflow, [LIFECYCLE.md](LIFECYCLE.md)
the development stages, [STYLE.md](STYLE.md) the code conventions, and
[GUIDE.md](GUIDE.md) the setup, settings, and troubleshooting.

## License

Apache License 2.0. See [LICENSE](LICENSE).
