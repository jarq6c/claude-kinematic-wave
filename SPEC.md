# SPEC.md

**Status:** alpha

<!--
How to maintain this file

SPEC.md defines what this project builds. STYLE.md defines how code is
written, and CLAUDE.md defines how Claude Code works. Keep those topics out
of this file.

1. Change the Status line above as the spec matures:
   - alpha (default): requirements are being drafted and may change freely.
   - beta: all planned requirements are written; they may still change
     after review.
   - candidate: requirements are frozen pending final review; only
     corrections.
   - release: requirements are agreed; changes go through a reviewed PR.
   The status describes how settled the spec is. Implementation may start
   at any status once its design is approved.
2. Give each requirement an ID of the form REQ-###-TAG: the next unused
   three-digit number, then a short uppercase tag naming the subject, such
   as REQ-001-NSE. Tags use letters, digits, and hyphens. Once assigned,
   the full ID never changes, and the number is never reused. Always cite
   the full ID, not just the number. To drop a requirement, add
   "(withdrawn)" to its heading and say why, so references in PRs and
   commits stay valid.
   Track progress on requirements in HANDOFF.md, not in this file.
3. When a requirement adds or changes a public function or class, record its
   interface: module, signature, inputs with units, return value, and errors.
4. Write acceptance criteria that a test or a reviewer can check: a specific
   input, action, or condition and the expected result.
5. Move each open question into a requirement, constraint, or non-goal once
   it is answered.
-->

## Purpose

`kinematic_wave_solver` computes the outlet hydrograph, as flow depth over
time, of a single, uniform hillslope (an overland flow plane) during and after
a storm. It solves the one-dimensional kinematic wave equation with an explicit
finite-difference scheme in conservation form, for the overland flow problem
described in the HEC-HMS Technical Reference Manual, "Kinematic Wave
Transform Model." Its audience is hydrologists and students who want a small,
readable solver whose results can be checked against analytical solutions.

## Scope

### In scope

- One planar overland flow plane of unit width, with uniform length, slope,
  and Manning roughness.
- A constant rainfall rate for a given number of time steps, followed by no
  rainfall.
- Infiltration at a constant capacity for the whole simulation, into an
  infinite subsurface reservoir, limited only by the water on the surface
  (infiltration excess, never storage limited).
- The flow depth at the bottom of the plane over time (the outlet
  hydrograph), with the units of each value recorded alongside it.
- A dimensionless version of that hydrograph, with time and flow depth each
  scaled from 0.0 to 1.0.
- A Plotly figure of an outlet hydrograph in any units, labeled with those
  units.
- Validating inputs and reporting invalid ones with clear errors.

### Non-goals

- Channels, collectors, subcollectors, and more than one plane.
- Rainfall that varies in time (hyetographs) or in space.
- Infiltration models other than a constant rate, such as Green-Ampt or
  initial-and-constant losses.
- U.S. customary units, for now. All computation uses SI units (see Units
  under Background). Support for U.S. customary units may be added later.
- The HEC-HMS schemes: its standard form (Equation 9), its conservation
  form (Equations 13-15), the switch between them on its stability factor,
  and adaptive time stepping. HEC-HMS is a loose guide to the problem, not
  a specification of the method. The scheme is the explicit upwind
  conservation form under Numerical scheme, and inputs that violate its
  stability condition are rejected.
- Unit discharge as public output, and flow depth at points other than the
  outlet.
- Rendering or displaying figures, and depending on Panel. The figure is
  returned as data for the caller to display.
- Reading or writing data files.

## Background

### Governing equations

Shallow flow over a plane of unit width follows the continuity equation

```math
\frac{\partial h}{\partial t} + \frac{\partial q}{\partial x} = r(t) - f_a(x, t)
```

and Manning's equation in SI units, simplified for overland flow:

```math
q = \frac{1}{n} h^{5/3} S_0^{1/2}
```

where $h$ is the flow depth (m), $q$ the unit discharge (m²/s), $x$ the
distance down the plane (m), $t$ time (s), $r$ the rainfall rate (m/s),
$f_a$ the actual infiltration rate (m/s), $S_0$ the bed slope (m/m), and $n$
the Manning roughness coefficient (s/m^(1/3)). Per unit width, the flow area
$A$ in HEC-HMS equals $h$.

**Units.** Every equation in this section, and all computation, uses SI
units: meters, seconds, and the SI form of Manning's equation (coefficient
1.0, not the U.S. customary 1.486). Inputs given in other units are
converted to SI before computing: rainfall and infiltration rates from
millimeters per hour to meters per second. Outputs are converted from SI
after computing: flow depth and the water totals from meters to
millimeters, to match the rates.

**Unit strings.** Results record each unit as a member of `UnitString`,
an `enum.StrEnum` in `kinematic_wave_solver.overland_flow`. Each member is
a string that the default unit registry of the
[pint](https://pypi.org/project/Pint/) package parses, written with SI
symbols:

| Member | Value | Meaning |
|---|---|---|
| `UnitString.SECOND` | `"s"` | seconds |
| `UnitString.MILLIMETER` | `"mm"` | millimeters |
| `UnitString.DIMENSIONLESS` | `"dimensionless"` | a dimensionless value |

Because the members are strings, callers can compare them with plain
strings and turn a value and its unit into a pint quantity. pint is not
needed to run the package.

The simplified Manning's equation rests on two assumptions:

- **Wide channel.** The plane is a very wide, shallow channel, so the
  hydraulic radius is approximately equal to the flow depth: $R \approx h$.
- **Kinematic (uniform flow) approximation.** The energy slope (friction
  slope) and the water surface slope are approximated by the bed slope:
  $S_f \approx S_0$. Pressure and acceleration terms in the momentum equation
  are neglected, so depth is locally uniform.

Rainfall and infiltration are accounted for separately. Rain falls at a
constant rate $r$ for the first $t_r$ seconds and then stops. Infiltration
drains water from the surface into an infinite subsurface reservoir at a
constant capacity $f$ for the whole simulation, during and after rain. The
reservoir never fills, so the regime is infiltration excess and is never
storage limited. Infiltration cannot remove more water than is on the
surface, so where the surface is dry, the actual rate $f_a$ is less than
$f$. While rain falls on a wet surface, the net rate is the rainfall excess
$i_e = r - f$, or zero when $f \ge r$.

### Numerical scheme

The plane is divided into $N$ segments of length $\Delta x = L / N$, with
nodes $x_i = i \Delta x$ for $i = 0, \ldots, N$, and time into steps of
length $\Delta t$, with $t_k = k \Delta t$ for $k = 0, \ldots, K$. Let
$h_{i,k}$ be the depth at node $i$ and time $t_k$. Rainfall is constant
within each time step and uniform along the plane: $r_k = r$ for
$k < K_r$, the number of rainfall steps, and $r_k = 0$ afterward.

The scheme is written in depth $h$ alone, with Manning's equation
substituted for $q$. Each step updates every node except the upstream one
in two parts. First, an explicit, first-order upwind step in conservation
form adds rainfall and moves water down the plane, giving an intermediate
depth $\tilde{h}_{i,k+1}$:

```math
\tilde{h}_{i,k+1} = h_{i,k} + \Delta t \, r_k - \frac{\Delta t \, S_0^{1/2}}{n \, \Delta x} \left( h_{i,k}^{5/3} - h_{i-1,k}^{5/3} \right), \qquad i = 1, \ldots, N
```

Then infiltration removes water at the capacity rate, but never more than
is there:

```math
F_{i,k} = \min \left( \Delta t \, f, \; \tilde{h}_{i,k+1} \right), \qquad h_{i,k+1} = \tilde{h}_{i,k+1} - F_{i,k}
```

Boundary condition: no inflow at the top of the plane, $h_{0,k} = 0.0$ for
all $k$. Initial condition: the plane starts dry, $h_{i,0} = 0.0$ for all
$i$. The outlet hydrograph is the flow depth $h_{N,k}$ for
$k = 0, \ldots, K$.

The scheme advances depth, not discharge, for two reasons. It conserves
mass: each flux leaves one node and enters the next, so the water on the
plane changes only by rainfall added, infiltration removed, and outflow
leaving at node $N$. And it can start from a dry plane: the same scheme
written in $q$ advances $q$ at the wave speed $c = dq/dh$, which is zero
when $q = 0$, so a plane that starts dry would never begin to flow.

Over the whole simulation, these totals balance exactly, apart from
floating-point round-off. Each is a depth of water per unit area of the
plane: a volume per unit width divided by the plane length $L$.

- Rainfall: $\Delta t \sum_{k=0}^{K-1} r_k$.
- Infiltration: $(1/N) \sum_{k=0}^{K-1} \sum_{i=1}^{N} F_{i,k}$.
- Outflow:
  $(\Delta t / L) \, (S_0^{1/2} / n) \sum_{k=0}^{K-1} h_{N,k}^{5/3}$.
- Storage at the end: $(1/N) \sum_{i=1}^{N} h_{i,K}$.

The scheme is stable when the Courant number $c \Delta t / \Delta x$ is at
most 1, where $c = (5/3)(S_0^{1/2} / n) h^{2/3}$ is the kinematic wave
speed. The highest speed in this problem occurs at the equilibrium depth
$h_e$ given below.

### Analytical solutions

For a plane of length $L$, starting dry, with rainfall rate $r$ greater
than the infiltration capacity $f$, the method of characteristics gives
these outlet depths, used as test oracles. For brevity, they write
Manning's equation as $q = \alpha h^m$, with $\alpha = S_0^{1/2} / n$ and
$m = 5/3$.

- Equilibrium depth: $h_e = (i_e L / \alpha)^{1/m}$.
- Time to equilibrium: $t_e = \left( L / (\alpha i_e^{m-1}) \right)^{1/m}$.
- Rising limb, for $0 \le t \le t_e$: $h(t) = i_e t$.
- Recession, after rainfall stops at $t_r \ge t_e$, for $f > 0$: depth
  falls at rate $f$ along each characteristic. Each outlet depth $h$
  between 0 and $h_e$ occurs at time $t = t_r + (h_0 - h) / f$, where
  $x_0 = (f L + \alpha h^m) / r$ is where that characteristic started when
  rain stopped, and $h_0 = (i_e x_0 / \alpha)^{1/m}$ is its depth then.
- For $f > 0$, the outlet goes dry ($h = 0$) at
  $t_d = t_r + \left( i_e f L / (r \alpha) \right)^{1/m} / f$, and the
  whole plane is dry from then on. With $f = 0$, the plane never dries,
  and these two formulas do not apply.

### Reference case

Several acceptance criteria use this case:

| Input | Value |
|---|---|
| Plane length | 100 m |
| Slope | 0.01 m/m |
| Manning roughness | 0.1 s/m^(1/3) |
| Rainfall rate | 50 mm/h |
| Infiltration rate | 10 mm/h |
| Time step | 2 s |
| Number of rainfall steps | 1800 (rain for 3600 s) |
| Number of time steps | 5400 (simulate 10800 s) |
| Number of segments | 50 |

Derived values: $\alpha = 1.0$ m^(1/3)/s, $i_e = 40$ mm/h
$= 1.1111 \times 10^{-5}$ m/s, $h_e = 16.883$ mm, $t_e = 1519.5$ s,
$t_d = 5914.1$ s, a total rainfall of 50.0 mm, and a Courant number of
0.110.

## Requirements

Each requirement has an ID, a short title, a description, an interface when it
adds public code, and acceptance criteria.

### REQ-001-NSE: Compute the Nash-Sutcliffe efficiency (withdrawn)

Withdrawn: this requirement belonged to the template's example and is not
part of this project. Its code and tests were removed by the change that
closed issue #4.

### REQ-002-KWS: Simulate the outlet hydrograph of an overland flow plane

- **Description:** Provide a function that computes the flow depth at the
  bottom of a planar hillslope over time, for a constant rainfall rate and
  a constant infiltration capacity, using the numerical scheme, boundary
  condition, and initial condition under Background.
- **Interface:**
  - Module: `kinematic_wave_solver.overland_flow`
  - Signature (all arguments keyword-only):

    ```python
    simulate_overland_flow(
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
    ) -> OverlandFlowResult
    ```

  - Inputs:
    - `plane_length`: length of the plane along the flow path, in meters.
    - `slope`: bed slope of the plane, in meters per meter.
    - `roughness`: Manning roughness coefficient, in seconds per meter to
      the one-third power.
    - `rainfall_rate`: constant rainfall rate while rain falls, in
      millimeters per hour.
    - `infiltration_rate`: constant infiltration capacity for the whole
      simulation, in millimeters per hour.
    - `time_step`: computation time step, in seconds.
    - `number_of_rainfall_steps`: number of time steps, from the start,
      during which rain falls.
    - `number_of_time_steps`: total number of time steps to simulate.
    - `number_of_segments`: number of equal distance steps along the plane.
  - Returns: an `OverlandFlowResult`, a frozen dataclass in the same module,
    with these attributes:
    - `time` (`numpy.typing.NDArray[numpy.float64]`): one-dimensional array
      of times from 0 to `number_of_time_steps * time_step` at every time
      step, in seconds.
    - `flow_depth` (`numpy.typing.NDArray[numpy.float64]`): one-dimensional
      array, the same length as `time`, of flow depth at the outlet at each
      time, in millimeters, the same length unit as the rainfall and
      infiltration rates.
    - `total_rainfall`, `total_infiltration`, `final_storage` (`float`):
      the totals defined under Numerical scheme, as depths of water per unit
      area of the plane, in millimeters.
    - `units` (`OverlandFlowResultUnits`): the unit of each attribute
      above (see Unit strings under Background): `UnitString.SECOND` for
      `time`, and `UnitString.MILLIMETER` for `flow_depth` and the three
      totals.
  - `OverlandFlowResultUnits` is a frozen dataclass in the same module
    with one `UnitString` field for each attribute of `OverlandFlowResult`
    other than `units`: `time`, `flow_depth`, `total_rainfall`,
    `total_infiltration`, and `final_storage`.
  - Raises `ValueError`, with a message naming the argument, if:
    - any argument is not finite;
    - `plane_length`, `slope`, `roughness`, or `time_step` is not greater
      than zero;
    - `rainfall_rate` or `infiltration_rate` is negative;
    - `number_of_time_steps` is less than 1;
    - `number_of_rainfall_steps` is negative or greater than
      `number_of_time_steps`;
    - `number_of_segments` is less than 2;
    - the Courant number at the equilibrium depth (see Background) is
      greater than 1. With no rainfall excess, this check does not apply.
- **Acceptance criteria:**
  - For the reference case, `time` starts at 0 s, ends at 10800 s, and has
    5401 values spaced 2 s apart, and `flow_depth` has the same length.
  - For the reference case, the flow depth at time 0 is exactly 0.
  - For the reference case, between $0.1 t_e$ and $0.8 t_e$ (152 s to
    1216 s), every flow depth is within 1% of the rising-limb solution
    $i_e t$. For example, at $t = 760$ s the solution is
    8.4444 mm.
  - For the reference case, between $1.2 t_e$ and $t_r$ (1824 s to 3600 s),
    every flow depth is within 1% of $h_e = 16.883$ mm.
  - For the reference case, after rainfall stops, for every flow depth
    greater than $0.05 h_e$, its time differs from the recession solution's
    time for that depth by no more than $0.02 t_e$ (30 s).
  - For the reference case, every flow depth at or after
    $t_d + 0.05 t_e$ (5990 s) is exactly 0, and `final_storage` is
    exactly 0.
  - Infiltration continues after rain stops: for the reference case,
    `total_infiltration` is greater than
    $10 \text{ mm/h} \times t_r = 10.0$ mm.
  - For the reference case, `total_rainfall` is 50.0 mm, within
    $10^{-12}$ in relative terms.
  - Total mass balance: for the reference case,
    `total_rainfall - total_infiltration - total_outflow - final_storage`
    is within $10^{-10} \times$ `total_rainfall` of 0, where
    `total_outflow` is the outflow total defined under Numerical scheme,
    in millimeters, computed from `flow_depth` (converted to meters) and
    the inputs.
  - For the reference case, `units` equals
    `OverlandFlowResultUnits(time=UnitString.SECOND,
    flow_depth=UnitString.MILLIMETER,
    total_rainfall=UnitString.MILLIMETER,
    total_infiltration=UnitString.MILLIMETER,
    final_storage=UnitString.MILLIMETER)`, and its fields cannot be
    reassigned.
  - The field names of `OverlandFlowResultUnits` are exactly the field
    names of `OverlandFlowResult` other than `units`.
  - Every `UnitString` member parses with pint's default unit registry:
    `SECOND` with the dimensions of time, `MILLIMETER` of length, and
    `DIMENSIONLESS` as dimensionless.
  - Every flow depth is greater than or equal to 0.
  - When the rainfall rate is 0, with an infiltration rate of 0 or any
    positive value, every flow depth is exactly 0, and `total_rainfall`,
    `total_infiltration`, and `final_storage` are exactly 0.
  - When the rainfall rate is positive and the infiltration rate equals or
    exceeds it, every flow depth is exactly 0, and `total_infiltration`
    equals `total_rainfall` within $10^{-12}$ in relative terms.
  - When the number of rainfall steps is 0, every flow depth is exactly 0.
  - Inputs that give a Courant number above 1, such as the reference case
    with a time step of 20 s and 100 segments (Courant number 2.19), raise
    `ValueError`.
  - Each invalid input listed under Raises produces `ValueError`.

### REQ-003-PLOT: Build a Plotly figure of an outlet hydrograph

- **Description:** Provide a function that returns a Plotly figure of the
  outlet hydrograph in an `OverlandFlowResult`, flow depth against time, in
  whatever units the result records, with each axis labeled from those
  units. The figure is a dictionary that Panel's Plotly pane
  (`panel.pane.Plotly`) accepts and can update by patching: changing a
  trace's data in place and triggering the pane to refresh.
- **Interface:**
  - Module: `kinematic_wave_solver.plotting`
  - Signature:
    `plot_hydrograph(result: OverlandFlowResult) -> HydrographFigure`
  - Inputs: `result`, the return value of `simulate_overland_flow`
    (REQ-002-KWS) or `make_dimensionless` (REQ-004-DIM).
  - Returns: a `HydrographFigure`, a `typing.TypedDict` defined in the same
    module, so the result is a plain dictionary at run time, with exactly
    two keys:
    - `"data"` (`list[plotly.graph_objects.Scatter]`): a list holding one
      scatter trace, drawn as a line.
    - `"layout"` (`plotly.graph_objects.Layout`): the figure layout.
  - Axis titles have the form `"<quantity> (<unit>)"`: `"Time"` and
    `"Flow depth"`, followed by `result.units.time` and
    `result.units.flow_depth`, each written as its string value with no
    special cases, so a dimensionless axis reads `"(dimensionless)"`.
  - Raises `ImportError` with a message naming the optional dependency to
    install when Plotly is not installed.
- **Acceptance criteria:**
  - The dictionary's keys are exactly `"data"` and `"layout"`.
  - `"data"` holds exactly one `plotly.graph_objects.Scatter`, with mode
    `"lines"`, whose x values equal `time` and whose y values equal
    `flow_depth`.
  - For the reference case, the x-axis title is "Time (s)" and the y-axis
    title is "Flow depth (mm)".
  - For the reference case made dimensionless, the x-axis title is
    "Time (dimensionless)" and the y-axis title is
    "Flow depth (dimensionless)".
  - `plotly.graph_objects.Figure(**figure)` builds a figure from the result
    without error.
  - Setting the scatter's `y` to new values changes the dictionary's
    `"data"` entry in place, so a pane holding the dictionary shows the
    change when triggered.
  - The package imports, and `simulate_overland_flow` and
    `make_dimensionless` run, without Plotly installed.

### REQ-004-DIM: Scale an outlet hydrograph to dimensionless form

- **Description:** Provide a function that returns a copy of an
  `OverlandFlowResult` with its outlet hydrograph made dimensionless: time
  and flow depth each scaled from 0.0 to 1.0, and their units recorded as
  dimensionless. Scaled time is time divided by the last time. Scaled depth
  is flow depth divided by the peak (the largest) flow depth; when the peak
  is 0, as when no rainfall becomes runoff, every scaled depth is 0. The
  totals and their units are copied unchanged.
- **Interface:**
  - Module: `kinematic_wave_solver.dimensionless`
  - Signature:
    `make_dimensionless(result: OverlandFlowResult) -> OverlandFlowResult`
  - Inputs: `result`, any `OverlandFlowResult`: the return value of
    `simulate_overland_flow`, or of an earlier call to `make_dimensionless`.
  - Returns: a new `OverlandFlowResult` whose `time` and `flow_depth` are
    scaled, whose `units` has `time` and `flow_depth` set to
    `UnitString.DIMENSIONLESS` (see Unit strings under Background), and
    whose totals and their units equal the input's.
  - Raises `ValueError` if any flow depth is negative, because the solver
    never produces one.
- **Acceptance criteria:**
  - For the reference case, the scaled `time` starts at exactly 0.0 and
    ends at exactly 1.0, and equals the original `time / 10800`.
  - For the reference case, the largest scaled flow depth is exactly 1.0,
    every value is between 0.0 and 1.0, and the values equal the original
    `flow_depth` divided by its largest value.
  - For the reference case, the result's `units` equals
    `OverlandFlowResultUnits(time=UnitString.DIMENSIONLESS,
    flow_depth=UnitString.DIMENSIONLESS,
    total_rainfall=UnitString.MILLIMETER,
    total_infiltration=UnitString.MILLIMETER,
    final_storage=UnitString.MILLIMETER)`, and the totals equal the
    input's.
  - Applying `make_dimensionless` to its own output returns equal values.
  - A result whose flow depth is all zero, such as one with a rainfall
    rate of 0, returns scaled flow depths that are all exactly 0 and a
    scaled `time` that ends at exactly 1.0, without raising.
  - A result with a negative flow depth raises `ValueError`.

## Constraints

- Python 3.13 or newer.
- NumPy is the only required runtime dependency. Plotly is an optional
  dependency, needed only for plotting (REQ-003-PLOT). Panel is not a
  dependency. pint is a development dependency, used only by tests to check
  unit strings; it is not a runtime dependency.
- Development environments are supported on `linux-64` only, for now.
- Licensed under the Apache License 2.0.

## References

- U.S. Army Corps of Engineers, Hydrologic Engineering Center. (n.d.).
  Kinematic wave transform model. *HEC-HMS Technical Reference Manual*.
  Retrieved December 14, 2026, from
  <https://www.hec.usace.army.mil/confluence/hmsdocs/hmstrm/transform/kinematic-wave-transform-model>

## Open design questions

- None at this time.
