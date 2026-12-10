# LIFECYCLE.md

How work moves from a need to maintained software, stage by stage. `CLAUDE.md`
sets the rules for gates, branches, pull requests, and handoff. This file says
what happens inside each stage and what ends it. `SPEC.md` and `STYLE.md` still
define what to build and how to write it.

## The cycle

Every stage runs the same human-in-the-loop cycle (Lu, 2026, §7.1): "A
developer states a need in a prompt; the system answers with candidate
solutions; and those candidates are then judged, refined and reworked over
several cycles."

1. **State.** The developer describes the need. When it is ambiguous, ask
   before proposing anything.
2. **Offer.** Where a real choice exists, meaning a decision not already settled
   by `SPEC.md` or `STYLE.md`, offer two or three candidates. Give the
   trade-offs of each, the evidence behind them, and one recommendation. When
   only one reasonable answer exists, give it and say why.
3. **Judge.** The developer accepts, rejects, or changes the candidates. Never
   treat silence or a related approval as a decision.
4. **Refine.** Revise from the feedback rather than starting over, and repeat
   until the developer approves.

The developer decides; Claude proposes, carries out, and checks. Claude never
skips a stage's exit, and where an exit needs the developer's approval, waits
for it. Work proceeds
in the assistive and cooperative modes that Lu (2026, §7.3) describes, never
the autonomous one, which "brings risks in terms of reliability,
responsibility attribution and control."

When a later stage shows that an earlier decision was wrong, such as a
requirement that cannot be tested or a design that does not fit, stop and
return to that stage. Do not work around it.

## Stages

| Stage | Starts with | Produces | Ends when |
|---|---|---|---|
| Requirements analysis | A need, in the developer's words | A PR that changes only `SPEC.md` | The developer merges it |
| System design | An approved requirement | A design issue or draft PR | The developer approves it |
| Coding | An approved design | Code on a new branch | Format check, lint, and type check pass |
| Testing | Code ready to test | Tests and a verification table in one small PR | The developer merges the PR |
| Deployment | A request for a release | A version bump PR, a tag, and a release | The release is published |
| Maintenance | A bug, update, or change request | A triaged issue | The issue is routed to a stage |

Coding and testing are separate stages with separate checks, but they share one
branch and one PR: tests are written alongside the code and reviewed with it.

### Requirements analysis

- Turn the stated need into requirements in `SPEC.md`, following the
  maintenance notes at the top of that file: an ID, a description, the
  interface for public code, and acceptance criteria.
- Write every acceptance criterion so a test or a reviewer can check it, with
  a specific input and an expected result. A criterion that cannot be
  checked is a question for the developer, not a requirement.
- List what is ambiguous or missing as questions. Never fill a gap with a
  guess.
- Record what the work will not do under Non-goals.
- Open the result as a PR that changes only `SPEC.md`. The PR is itself the
  proposal, so it needs no separate design issue.
- **Exit:** the developer merges the PR before design starts.

### System design

- Propose the design as `CLAUDE.md` describes under Review gates: affected
  files, public interfaces, planned tests, requirement IDs, and decisions.
- Offer candidate designs where the requirement allows more than one, such as
  a function or a class, or one module or two.
- Respect the project's existing structure and conventions. Generated code
  tends to miss architectural assumptions that are never written down
  (Lu, 2026, §5.2), so name the ones the design relies on.
- Name any new dependency and check that it exists on conda-forge under that
  exact name and is the intended project. Generative models can cite packages
  that do not exist or are unsafe (Lu, 2026, §8.3). Adding one still needs the
  developer's approval.
- **Exit:** the developer approves the design on GitHub.

### Coding

- Make only the approved change. If it turns out to need more, stop and return
  to design.
- Code can be syntactically valid and still functionally wrong (Lu, 2026,
  §5.5). Do not count code as working until the testing stage shows it.
- Look for insecure patterns, which generated code can reproduce from its
  training data (Lu, 2026, §8.3). Examples include unchecked input at public
  boundaries, unsafe file or shell use, and secrets in code or logs.
- In the PR, explain any code whose reasoning the diff does not show, so the
  developer can judge it and keep understanding the code base (Lu, 2026,
  §§7.4-7.5).
- **Exit:** the change is complete, and the format check, lint, and type
  check pass. Commit the code together with its tests: `CLAUDE.md` requires
  every check, including the coverage floor, to pass before each commit.

### Testing

- Write at least one test for each acceptance criterion. Each test asserts a
  specific expected value or error, not just that the code runs. Generated
  tests "frequently arrive without meaningful assertions" (Lu, 2026, §6.1).
- Check results against values worked out independently, such as by hand or
  from the literature, never against the code's own output.
- Treat coverage as a floor, not as evidence of correctness. High coverage
  can coexist with missed failures (Lu, 2026, §6.5).
- Report every check in the PR as `CLAUDE.md` describes under Reporting
  verification.
- **Exit:** all checks pass, and the developer merges the PR.

### Deployment

A release happens only when the developer asks for one. Each step that
publishes something needs its own approval (Lu, 2026, §8.3).

1. Propose a release plan as a GitHub issue: the new version, release notes
   drawn from the merged PRs, and the checks to run. Stop for approval.
2. Open a PR that changes `__version__` in the package's `__init__.py`.
3. After it merges, and with approval, create a Git tag such as `v0.2.0` on
   that commit and a GitHub release with the notes.

The documentation site already publishes on every merge to `main`.
Publishing the package to an index such as PyPI is not set up.

- **Exit:** the tag and release exist, and the developer confirms them.

### Maintenance

- Triage each bug report, dependency update, or change request: say what it
  is, how urgent it is, and which stage it goes back to. A new behavior goes
  to requirements analysis; a fix within existing requirements goes to
  design.
- For a bug, first write a test that fails because of it, then fix the bug.
  A fix can introduce new defects (Lu, 2026, §5.3), so run the full checks.
- Refactoring changes structure, not behavior. The existing tests must pass
  unchanged.
- Dependency updates follow `CLAUDE.md` (Ask first) and go in their own PR.
- **Exit:** the developer agrees on the routing, and the work enters that
  stage.

## References

Lu, Y. (2026). Generative AI for software engineering: A review of code
generation, testing, human–AI collaboration, and quality assurance. *Journal
of Emerging Technologies with Industrial Applications, 1*(2), 10.
https://doi.org/10.53941/jetia.2026.100010
