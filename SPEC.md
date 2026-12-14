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

`kinematic_wave_solver` computes the runoff hydrograph from a single, uniform
hillslope (an overland flow plane) during and after a storm. It solves the
one-dimensional kinematic wave equation with an explicit finite-difference
scheme in conservation form, for the overland flow problem described in the
HEC-HMS Technical Reference Manual, "Kinematic Wave Transform Model." Its
audience is hydrologists and students who want a small, readable solver whose
results can be checked against analytical solutions.

## Scope

### In scope

- One planar overland flow plane of unit width, with uniform length, slope,
  and Manning roughness.
- A constant rainfall rate for a given number of time steps, followed by no
  rainfall.
- Infiltration at a constant capacity for the whole simulation, into an
  infinite subsurface reservoir, limited only by the water on the surface
  (infiltration excess, never storage limited).
- The unit discharge at the bottom of the plane over time (the outlet
  hydrograph), in physical units.
- A dimensionless version of that hydrograph, with time and unit discharge
  each scaled from 0.0 to 1.0.
- A Plotly figure of the dimensionless hydrograph.
- Validating inputs and reporting invalid ones with clear errors.

### Non-goals

- Channels, collectors, subcollectors, and more than one plane.
- Rainfall that varies in time (hyetographs) or in space.
- Infiltration models other than a constant rate, such as Green-Ampt or
  initial-and-constant losses.
- U.S. customary units. All inputs and outputs use SI units, except the
  rainfall and infiltration rates, which use millimeters per hour.
- The HEC-HMS standard-form scheme (its Equation 9), the switch between
  schemes on its stability factor, and adaptive time stepping. Inputs that
  violate the stability condition are rejected instead.
- Water depth or discharge at points other than the outlet, as public output.
- Rendering or displaying figures, and depending on Panel. The figure is
  returned as data for the caller to display.
- Reading or writing data files.

## Background

### Governing equations

Shallow flow over a plane of unit width follows the continuity equation

$$\frac{\partial h}{\partial t} + \frac{\partial q}{\partial x} = r(t) - f_a(x, t)$$

and the kinematic approximation of Manning's equation in SI units

$$q = \alpha h^m, \qquad \alpha = \frac{\sqrt{S_0}}{n}, \qquad m = \frac{5}{3}$$

where $h$ is the flow depth (m), $q$ the unit discharge (m²/s), $x$ the
distance down the plane (m), $t$ time (s), $r$ the rainfall rate (m/s),
$f_a$ the actual infiltration rate (m/s), $S_0$ the slope (m/m), and $n$ the
Manning roughness coefficient (s/m^(1/3)). Per unit width, the flow area $A$
in HEC-HMS equals $h$.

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
form adds rainfall and moves water down the plane:

$$h^{*}_{i,k+1} = h_{i,k} + \Delta t \, r_k - \frac{\alpha \Delta t}{\Delta x} \left( h_{i,k}^{m} - h_{i-1,k}^{m} \right), \qquad i = 1, \ldots, N$$

Then infiltration removes water at the capacity rate, but never more than
is there:

$$F_{i,k} = \min \left( \Delta t \, f, \; h^{*}_{i,k+1} \right), \qquad h_{i,k+1} = h^{*}_{i,k+1} - F_{i,k}$$

Boundary condition: no inflow at the top of the plane, $h_{0,k} = 0.0$ for
all $k$. Initial condition: the plane starts dry, $h_{i,0} = 0.0$ for all
$i$. The outlet hydrograph is $q_{N,k} = \alpha h_{N,k}^m$ for
$k = 0, \ldots, K$.

The scheme advances depth, not discharge, for two reasons. It conserves
mass: each flux leaves one node and enters the next, so the water on the
plane changes only by rainfall added, infiltration removed, and outflow
leaving at node $N$. And it can start from a dry plane: the same scheme
written in $q$ advances $q$ at the wave speed $c = dq/dh$, which is zero
when $q = 0$, so a plane that starts dry would never begin to flow.

Over the whole simulation, these totals per meter of plane width balance
exactly, apart from floating-point round-off:

- Rainfall: $\Delta t \, N \Delta x \sum_{k=0}^{K-1} r_k$.
- Infiltration: $\Delta x \sum_{k=0}^{K-1} \sum_{i=1}^{N} F_{i,k}$.
- Outflow: $\Delta t \sum_{k=0}^{K-1} q_{N,k}$.
- Storage at the end: $\Delta x \sum_{i=1}^{N} h_{i,K}$.

The scheme is stable when the Courant number $c \Delta t / \Delta x$ is at
most 1, where $c = m \alpha h^{m-1}$ is the kinematic wave speed. The highest
speed in this problem occurs at the equilibrium depth
$h_e = (i_e L / \alpha)^{1/m}$.

### Analytical solutions

For a plane of length $L$, starting dry, with rainfall rate $r$ greater
than the infiltration capacity $f$, the method of characteristics gives
these outlet values, used as test oracles:

- Equilibrium unit discharge: $q_e = i_e L$.
- Time to equilibrium: $t_e = \left( L / (\alpha i_e^{m-1}) \right)^{1/m}$.
- Rising limb, for $0 \le t \le t_e$: $q(t) = \alpha (i_e t)^m$.
- Recession, after rainfall stops at $t_r \ge t_e$: depth falls at rate $f$
  along each characteristic. Each outlet discharge $q$ between 0 and $q_e$
  occurs at time $t = t_r + (h_0 - h) / f$, where
  $h = (q / \alpha)^{1/m}$ is the outlet depth,
  $x_0 = (f L + q) / r$ is where that characteristic started when rain
  stopped, and $h_0 = (i_e x_0 / \alpha)^{1/m}$ is its depth then.
- The outlet goes dry ($q = 0$) at
  $t_d = t_r + \left( i_e f L / (r \alpha) \right)^{1/m} / f$, and the
  whole plane is dry from then on.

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
$= 1.1111 \times 10^{-5}$ m/s, $q_e = 1.1111 \times 10^{-3}$ m²/s,
$t_e = 1519.5$ s, $t_d = 5914.1$ s, a total rainfall of 5.0 m² per meter of
width, and a Courant number of 0.110.

## Requirements

Each requirement has an ID, a short title, a description, an interface when it
adds public code, and acceptance criteria.

### REQ-001-NSE: Compute the Nash-Sutcliffe efficiency (withdrawn)

Withdrawn: this requirement belonged to the template's example and is not
part of this project. Its code and tests will be removed in a later PR.

### REQ-002-KWS: Simulate the outlet hydrograph of an overland flow plane

- **Description:** Provide a function that computes the unit discharge at the
  bottom of a planar hillslope over time, for constant rainfall and
  infiltration rates, using the numerical scheme, boundary condition, and
  initial condition under Background.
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
    - `slope`: slope of the plane, in meters per meter.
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
    in physical units, with these attributes:
    - `time`: one-dimensional `numpy.float64` array of times from 0 to
      `number_of_time_steps * time_step` at every time step, in seconds.
    - `unit_discharge`: one-dimensional `numpy.float64` array, the same
      length as `time`, of unit discharge at the outlet at each time, in
      square meters per second.
    - `total_rainfall`, `total_infiltration`, `final_storage`: the totals
      defined under Numerical scheme, as floats, in square meters (cubic
      meters per meter of plane width).
    - `units`: a read-only mapping from the name of each attribute above to
      its unit, as a UDUNITS string: `"s"` for `time`, `"m2 s-1"` for
      `unit_discharge`, and `"m2"` for the three totals.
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
    5401 values spaced 2 s apart, and `unit_discharge` has the same length.
  - For the reference case, the unit discharge at time 0 is exactly 0.
  - For the reference case, between $0.1 t_e$ and $0.8 t_e$ (152 s to
    1216 s), every unit discharge is within 1% of the rising-limb solution
    $\alpha (i_e t)^m$. For example, at $t = 760$ s the solution is
    $3.4998 \times 10^{-4}$ m²/s.
  - For the reference case, between $1.2 t_e$ and $t_r$ (1824 s to 3600 s),
    every unit discharge is within 1% of $q_e = 1.1111 \times 10^{-3}$ m²/s.
  - For the reference case, after rainfall stops, for every unit discharge
    greater than $0.05 q_e$, its time differs from the recession solution's
    time for that discharge by no more than $0.02 t_e$ (30 s).
  - For the reference case, every unit discharge at or after
    $t_d + 0.05 t_e$ (5990 s) is exactly 0, and `final_storage` is
    exactly 0.
  - Infiltration continues after rain stops: for the reference case,
    `total_infiltration` is greater than
    $10 \text{ mm/h} \times L \times t_r = 1.0$ m².
  - For the reference case, `total_rainfall` is 5.0 m², within $10^{-12}$
    in relative terms.
  - Total mass balance: for the reference case,
    `total_rainfall - total_infiltration - total_outflow - final_storage`
    is within $10^{-10} \times$ `total_rainfall` of 0, where
    `total_outflow` is $\Delta t \sum_{k=0}^{K-1} q_{N,k}$, computed from
    `time` and `unit_discharge`.
  - For the reference case, `units` maps `time` to `"s"`,
    `unit_discharge` to `"m2 s-1"`, and each total to `"m2"`, and it
    cannot be changed.
  - Every unit discharge is greater than or equal to 0.
  - When the infiltration rate equals or exceeds the rainfall rate, every
    unit discharge is exactly 0, and `total_infiltration` equals
    `total_rainfall` within $10^{-12}$ in relative terms.
  - When the number of rainfall steps is 0, every unit discharge is
    exactly 0.
  - Inputs that give a Courant number above 1, such as the reference case
    with a time step of 20 s and 100 segments (Courant number 2.19), raise
    `ValueError`.
  - Each invalid input listed under Raises produces `ValueError`.

### REQ-003-PLOT: Build a Plotly figure of a dimensionless hydrograph

- **Description:** Provide a function that returns a Plotly figure of a
  dimensionless hydrograph, scaled discharge against scaled time, as a
  dictionary that Panel's Plotly pane (`panel.pane.Plotly`) accepts and can
  update by patching: changing a trace's data in place and triggering the
  pane to refresh.
- **Interface:**
  - Module: `kinematic_wave_solver.plotting`
  - Signature:
    `plot_hydrograph(hydrograph: DimensionlessHydrograph) -> dict[str, Any]`
  - Inputs: `hydrograph`, the result of `make_dimensionless`
    (REQ-004-DIM).
  - Returns: a dictionary with exactly two keys:
    - `"data"`: a list holding one `plotly.graph_objects.Scatter`, drawn as
      a line.
    - `"layout"`: a `plotly.graph_objects.Layout`.
  - Raises `ImportError` with a message naming the optional dependency to
    install when Plotly is not installed.
- **Acceptance criteria:**
  - The dictionary's keys are exactly `"data"` and `"layout"`.
  - `"data"` holds exactly one `plotly.graph_objects.Scatter`, with mode
    `"lines"`, whose x values equal `scaled_time` and whose y values equal
    `scaled_discharge`.
  - The x-axis title is "Scaled time (-)" and the y-axis title is
    "Scaled unit discharge (-)".
  - `plotly.graph_objects.Figure(**figure)` builds a figure from the result
    without error.
  - Setting the scatter's `y` to new values changes the dictionary's
    `"data"` entry in place, so a pane holding the dictionary shows the
    change when triggered.
  - The package imports, and `simulate_overland_flow` and
    `make_dimensionless` run, without Plotly installed.

### REQ-004-DIM: Scale a hydrograph to dimensionless form

- **Description:** Provide a function that converts the outlet hydrograph
  in an `OverlandFlowResult`, which is in physical units, to a dimensionless
  one, with time and unit discharge each scaled from 0.0 to 1.0. Scaled time
  is time divided by the last time in the result. Scaled discharge is unit
  discharge divided by the peak (the largest) unit discharge in the result.
- **Interface:**
  - Module: `kinematic_wave_solver.dimensionless`
  - Signature:
    `make_dimensionless(result: OverlandFlowResult) -> DimensionlessHydrograph`
  - Inputs: `result`, the return value of `simulate_overland_flow`.
  - Returns: a `DimensionlessHydrograph`, a frozen dataclass in the same
    module with two one-dimensional `numpy.float64` arrays of the same
    length as the input's `time`, and their units:
    - `scaled_time`: dimensionless time, from 0.0 to 1.0.
    - `scaled_discharge`: dimensionless unit discharge, from 0.0 to 1.0.
    - `units`: a read-only mapping from `"scaled_time"` and
      `"scaled_discharge"` to `"1"`, the UDUNITS string for a
      dimensionless value.
  - Raises `ValueError` if the peak unit discharge is 0, because the
    discharge cannot be scaled.
- **Acceptance criteria:**
  - For the reference case, `scaled_time` starts at exactly 0.0 and ends at
    exactly 1.0, and equals `time / 10800`.
  - For the reference case, the largest value of `scaled_discharge` is
    exactly 1.0, every value is between 0.0 and 1.0, and the values equal
    `unit_discharge` divided by its largest value.
  - A result whose unit discharge is all zero raises `ValueError`.

## Constraints

- Python 3.13 or newer.
- NumPy is the only required runtime dependency. Plotly is an optional
  dependency, needed only for plotting (REQ-003-PLOT). Panel is not a
  dependency.
- Development environments are supported on `linux-64` only, for now.
- Licensed under the Apache License 2.0.

## References

- Hydrologic Engineering Center. (n.d.). Kinematic wave transform model. In
  *HEC-HMS technical reference manual*. U.S. Army Corps of Engineers.

## Open design questions

- None at this time. Choices made while drafting are listed in the PR for
  review.
