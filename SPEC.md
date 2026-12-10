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
scheme, following the overland flow model in the HEC-HMS Technical Reference
Manual, "Kinematic Wave Transform Model." Its audience is hydrologists and
students who want a small, readable solver whose results can be checked
against analytical solutions.

## Scope

### In scope

- One planar overland flow plane of unit width, with uniform length, slope,
  and Manning roughness.
- A constant rainfall rate over a given duration, followed by no rainfall.
- A constant infiltration rate, subtracted from rainfall to give rainfall
  excess.
- The unit discharge at the bottom of the plane over time (the outlet
  hydrograph).
- A plot of that hydrograph, unit discharge against time.
- Validating inputs and reporting invalid ones with clear errors.

### Non-goals

- Channels, collectors, subcollectors, and more than one plane.
- Rainfall that varies in time (hyetographs) or in space.
- Infiltration models other than a constant rate, such as Green-Ampt or
  initial-and-constant losses.
- U.S. customary units. All inputs and outputs use SI units, except the
  rainfall and infiltration rates, which use millimeters per hour.
- The conservation-form scheme that HEC-HMS switches to when its stability
  factor exceeds 1, and adaptive time stepping. Inputs that violate the
  stability condition are rejected instead.
- Water depth or discharge at points other than the outlet, as public output.
- Reading or writing data files.

## Background

Shallow flow over a plane of unit width follows the continuity equation

$$\frac{\partial h}{\partial t} + \frac{\partial q}{\partial x} = i_e$$

and the kinematic approximation of Manning's equation in SI units

$$q = \alpha h^m, \qquad \alpha = \frac{\sqrt{S_0}}{n}, \qquad m = \frac{5}{3}$$

where $h$ is the flow depth (m), $q$ the unit discharge (m²/s), $x$ the
distance down the plane (m), $t$ time (s), $i_e$ the rainfall excess rate
(m/s), $S_0$ the slope (m/m), and $n$ the Manning roughness
coefficient (s/m^(1/3)). Per unit width, the flow area $A$ in HEC-HMS
equals $h$.

The rainfall excess rate is the rainfall rate minus the infiltration rate,
or zero when infiltration is greater:
`excess_rate = max(rainfall_rate - infiltration_rate, 0)`.

For constant excess $i_e$ on a plane of length $L$, starting dry, the
method of characteristics gives these outlet values, used as test oracles:

- Equilibrium unit discharge: $q_e = i_e L$.
- Time to equilibrium: $t_e = \left( L / (\alpha i_e^{m-1}) \right)^{1/m}$.
- Rising limb, for $0 \le t \le t_e$: $q(t) = \alpha (i_e t)^m$.
- Recession, after rainfall stops at $t_r \ge t_e$: each outlet discharge
  $q$ between 0 and $q_e$ occurs at time
  $t = t_r + (L - q / i_e) / (m \alpha^{1/m} q^{(m-1)/m})$.

### Reference case

Several acceptance criteria use this case:

| Input | Value |
|---|---|
| Plane length | 100 m |
| Slope | 0.01 m/m |
| Manning roughness | 0.1 s/m^(1/3) |
| Rainfall rate | 50 mm/h |
| Infiltration rate | 10 mm/h |
| Rainfall duration | 3600 s |
| Simulation duration | 10800 s |
| Number of segments | 50 |
| Time step | 2 s |

Derived values: $\alpha = 1.0$ m^(1/3)/s, $i_e = 40$ mm/h
$= 1.1111 \times 10^{-5}$ m/s, $q_e = 1.1111 \times 10^{-3}$ m²/s, and
$t_e = 1519.5$ s.

## Requirements

Each requirement has an ID, a short title, a description, an interface when it
adds public code, and acceptance criteria.

### REQ-001-NSE: Compute the Nash-Sutcliffe efficiency (withdrawn)

Withdrawn: this requirement belonged to the template's example and is not
part of this project. Its code and tests will be removed in a later PR.

### REQ-002-KWS: Simulate the outlet hydrograph of an overland flow plane

- **Description:** Provide a function that computes the unit discharge at the
  bottom of a planar hillslope over time, for constant rainfall and
  infiltration rates. It solves the kinematic wave equation with the
  explicit standard-form finite-difference scheme of HEC-HMS (Equation 9 of
  the Kinematic Wave Transform Model chapter, after Leclerc and Schaake), with
  flow computed from $q = \alpha h^m$. The plane starts dry ($h = 0$
  everywhere at $t = 0$), and no water enters at its upstream end
  ($h = 0$ at $x = 0$ for all $t$). Rainfall excess is constant within each
  time step and uniform along the plane.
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
        rainfall_duration: float,
        simulation_duration: float,
        number_of_segments: int,
        time_step: float,
    ) -> Hydrograph
    ```

  - Inputs:
    - `plane_length`: length of the plane along the flow path, in meters.
    - `slope`: slope of the plane, in meters per meter.
    - `roughness`: Manning roughness coefficient, in seconds per meter to
      the one-third power.
    - `rainfall_rate`, `infiltration_rate`: constant rates, in millimeters
      per hour.
    - `rainfall_duration`: time from the start during which rain falls, in
      seconds.
    - `simulation_duration`: total simulated time, in seconds.
    - `number_of_segments`: number of equal distance steps along the plane.
    - `time_step`: computation time step, in seconds.
  - Returns: a `Hydrograph`, a frozen dataclass in the same module with two
    one-dimensional `numpy.float64` arrays of equal length:
    - `time`: times from 0 to `simulation_duration` at every time step, in
      seconds.
    - `unit_discharge`: unit discharge at the outlet at each time, in square
      meters per second.
  - Raises `ValueError`, with a message naming the argument, if:
    - any argument is not finite;
    - `plane_length`, `slope`, `roughness`, `time_step`, or
      `simulation_duration` is not greater than zero;
    - `rainfall_rate`, `infiltration_rate`, or `rainfall_duration` is
      negative;
    - `rainfall_duration` is greater than `simulation_duration`;
    - `number_of_segments` is less than 2;
    - `simulation_duration` or `rainfall_duration` is not a whole multiple
      of `time_step`;
    - the Courant number $c \Delta t / \Delta x$ is greater than 1, where
      $c = m \alpha h_e^{m-1}$ is the kinematic wave speed at the
      equilibrium depth $h_e = (i_e L / \alpha)^{1/m}$ and
      $\Delta x$ = `plane_length / number_of_segments`. With no rainfall
      excess, this check does not apply.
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
    time for that discharge by no more than $0.05 t_e$ (76 s).
  - For the reference case, the total outflow volume (the trapezoidal
    integral of unit discharge over time) plus the water still on the plane
    at the end is within 1% of the total rainfall excess,
    $i_e L t_r = 4.0$ m² per meter of width.
  - Every unit discharge is greater than or equal to 0.
  - When the infiltration rate equals or exceeds the rainfall rate, every
    unit discharge is exactly 0.
  - When the rainfall duration is 0, every unit discharge is exactly 0.
  - Inputs that give a Courant number above 1, such as the reference case
    with a time step of 20 s and 100 segments (Courant number 2.19), raise
    `ValueError`.
  - Each invalid input listed under Raises produces `ValueError`.

### REQ-003-PLOT: Plot the outlet hydrograph

- **Description:** Provide a function that draws a hydrograph, unit
  discharge against time, with Matplotlib.
- **Interface:**
  - Module: `kinematic_wave_solver.plotting`
  - Signature:
    `plot_hydrograph(hydrograph: Hydrograph, ax: matplotlib.axes.Axes | None = None) -> matplotlib.axes.Axes`
  - Inputs: `hydrograph`, the result of `simulate_overland_flow`; `ax`, the
    axes to draw on, or `None` to create a new figure and axes.
  - Returns: the axes drawn on.
  - Raises `ImportError` with a message naming the optional dependency to
    install when Matplotlib is not installed.
- **Acceptance criteria:**
  - The returned axes hold exactly one line, whose x data equals
    `hydrograph.time` converted to minutes and whose y data equals
    `hydrograph.unit_discharge`.
  - The x-axis label is "Time (min)" and the y-axis label is
    "Unit discharge (m²/s)".
  - When `ax` is given, the function draws on it and returns the same
    object.
  - The package imports and `simulate_overland_flow` runs without
    Matplotlib installed.

## Constraints

- Python 3.13 or newer.
- NumPy is the only required runtime dependency. Matplotlib is an optional
  dependency, needed only for plotting (REQ-003-PLOT).
- Development environments are supported on `linux-64` only, for now.
- Licensed under the Apache License 2.0.

## References

- Hydrologic Engineering Center. (n.d.). Kinematic wave transform model. In
  *HEC-HMS technical reference manual*. U.S. Army Corps of Engineers.

## Open design questions

- None at this time. Choices made while drafting are listed in the PR for
  review.
