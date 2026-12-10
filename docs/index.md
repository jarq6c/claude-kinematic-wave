# kinematic_wave_solver

`kinematic_wave_solver` is the example project in a template for Python projects
developed with [Claude Code](https://code.claude.com/docs). It provides one
function, `nash_sutcliffe_efficiency`, which scores simulated streamflow against
observed streamflow. Its purpose is to show how a requirement in `SPEC.md`
becomes tested code.

## Installation

The development environment is managed with [pixi](https://pixi.sh). After
installing pixi, clone the repository and run:

```bash
pixi install
```

## Usage

```python
from kinematic_wave_solver.metrics import nash_sutcliffe_efficiency

nash_sutcliffe_efficiency(
    simulated=[2.0, 3.0, 2.0, 4.0, 4.0],
    observed=[1.0, 3.0, 2.0, 5.0, 4.0],
)
# 0.8
```

See the [API reference](api.md) for the full interface, including the errors it
raises.

## Development

```bash
pixi run check   # format check, lint, type check, and tests
pixi run docs    # build this site into site/
```
