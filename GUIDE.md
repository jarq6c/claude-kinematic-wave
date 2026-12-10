# GUIDE.md

Reference material for this template. [README.md](README.md) has the
step-by-step setup and the development cycle, and links here for definitions,
details, troubleshooting, and the reasons behind each practice. Keep this file
when you replace the README with your own project's.

- [Glossary](#glossary)
- [What's included](#whats-included)
- [Claude Code settings](#claude-code-settings)
- [Working on your own computer](#working-on-your-own-computer)
- [Renaming the example package by hand](#renaming-the-example-package-by-hand)
- [Troubleshooting](#troubleshooting)
- [Protecting `main`](#protecting-main)
- [Why these practices](#why-these-practices)
- [Going further](#going-further)

## Glossary

**Repository.** A project's folder of files together with its full history
of changes, stored on GitHub. Each project created from this template is its
own repository.

**Commit.** A saved change to one or more files, with a message explaining
it. A repository's history is a list of commits.

**Branch.** A separate line of commits, so a change can be built and
reviewed without affecting the main version. `main` is the branch that holds
accepted work; Claude makes each change on its own branch, named
`claude/<short-description>`.

**Pull request (PR).** A request to merge a branch into `main`. GitHub shows
the changes, runs the automated checks, and lets you comment on any line
before you merge.

**Issue.** A GitHub page for discussing one piece of work. Claude proposes
each design as an issue, and you approve or ask for changes there.

**Merge.** Accepting a pull request, which adds its commits to `main`.

**Continuous integration (CI).** Checks that GitHub runs automatically on
every pull request: here, formatting, linting, type checking, the tests, and
a build of the documentation. A green check mark means they passed.

**Environment.** A self-contained set of a Python interpreter and installed
packages. pixi creates one for this project at `.pixi/envs/default/` inside
the repository, separate from any other Python on the computer.

**Lock file.** `pixi.lock` records the exact version of every package in the
environment, so every computer and CI install the same ones.

**Ruleset.** GitHub rules that protect a branch, such as requiring every
change to `main` to come through a pull request that passes CI.

**Requirement.** A statement in `SPEC.md` of what the package must do, with
an ID such as `REQ-001-NSE` and acceptance criteria that a test can check.

## What's included

| Path | Purpose |
|---|---|
| `CLAUDE.md` | How Claude works: the development workflow, review gates, Git branching, pull request contents, and what needs approval. Claude Code loads it in every session. |
| `STYLE.md` | Style, standards, and coding conventions for Python code, tests, tooling, and documentation. |
| `LIFECYCLE.md` | The development stages, from requirements analysis to maintenance, and what starts and ends each one. |
| `GUIDE.md` | This reference: glossary, files, settings, troubleshooting, and the reasons behind each practice. |
| `SPEC.md` | The project's requirements, with IDs such as `REQ-001-NSE`, public interfaces, and checkable acceptance criteria. |
| `.claude/settings.json` | Claude Code permission rules and hooks (see below). |
| `pyproject.toml` | Package metadata, the pixi environments and tasks, and tool settings. |
| `pixi.lock` | Exact versions of every package in the development environment. |
| `.pixi/` | The environment that `pixi install` creates, at `.pixi/envs/default/` (about 600 MB). Hidden because its name starts with a dot, ignored by Git, and safe to delete: `pixi install` rebuilds it from `pixi.lock`. |
| `src/example_package/` | The example package. |
| `tests/` | Tests for the example package, mapped to the acceptance criteria in `SPEC.md`. |
| `mkdocs.yml`, `docs/` | The documentation site, built with Zensical. API pages come from docstrings, and LaTeX math in pages and docstrings is rendered with KaTeX. |
| `.github/workflows/` | `ci.yml` runs the checks and builds the docs on every pull request. `docs.yml` publishes the docs to GitHub Pages from `main`. |
| `.github/rulesets/protect-main.json` | A branch ruleset for `main` that you import once (see [Protecting `main`](#protecting-main)). |
| `.github/CODEOWNERS` | A commented-out template for assigning reviewers to files (see [Going further](#going-further)). |
| `SECURITY.md` | How to report a vulnerability privately. |
| `.flake8`, `.gitattributes`, `.gitignore` | Linter settings, lock file handling, and ignored files, including the local `HANDOFF.md`. |

## Claude Code settings

**Permissions.** In Claude Code on the web, Claude edits files without
asking, and the permission mode you pick next to the prompt box decides how
often it asks before other actions. On your own computer, Claude by default
asks before every shell command and every file edit. Reading and searching
files never prompts. Either way, nothing reaches `main` until you merge a pull
request. `.claude/settings.json` pre-approves nothing. Its only rules are a short `deny` list that blocks force
pushes, `git reset --hard`, recursive deletes, `pip`, `uv`, and reading `.env`
files. The deny rules match command text, so they are a backstop, not a
guarantee: the prompt is the main protection.

**Stopping prompts for commands you trust.** Add `allow` rules for exact
commands. On the web, add them to `.claude/settings.json` and merge that
change through a pull request; cloud sessions read the committed file. On
your own computer, you can instead add them to `.claude/settings.local.json`,
which Git ignores, so your choices stay on your machine. Choosing **Yes, don't
ask again** at a prompt saves a rule there for you. The rules look like this:

```json
{
  "permissions": {
    "allow": [
      "Bash(git status)",
      "Bash(git diff *)",
      "Bash(pixi run check)"
    ]
  }
}
```

Allow exact commands rather than broad patterns: `Bash(pixi run *)`, for
example, would approve any command that pixi can run. Local rules add to the
project's rules, and the project's `deny` rules still apply.

**Secret files.** Only `.env` and `.env.*` at the repository root are blocked
from reading. If your project keeps other secrets, such as `.env` files in
subfolders, private keys, or `~/.pypirc`, add matching `Read` rules to `deny`,
for example `"Read(./**/.env)"` or `"Read(./**/*.pem)"`.

**Hooks.**
- At the start of each session, the contents of `HANDOFF.md` are loaded into
  Claude's context, after a line giving the time the file was last modified.
  Claude reports that time to you and compares it with the file's own
  `Last updated` line. A later change you did not make is a warning sign: see
  [Dependencies and prompt injection](#going-further).
- After each file Claude edits or writes, `pixi run format` runs, so code
  always matches `STYLE.md` and pull requests never contain formatting-only
  changes.

## Working on your own computer

The README's steps use Claude Code on the web, which needs nothing installed
locally. To run the checks yourself, or to use Claude Code in a terminal or
editor, set up the project on your own computer. The development environment
is locked for Linux (`linux-64`) only.

1. Clone the repository:

   ```bash
   git clone https://github.com/<your-username>/<repository>.git
   ```

2. Install [pixi](https://pixi.sh), version 0.83 or newer, then open a new
   terminal and check that it is found:

   ```bash
   pixi --version
   ```

3. From the repository folder, create the environment and run the checks:

   ```bash
   pixi install
   ```

   ```bash
   pixi run check
   ```

`pixi install` downloads packages from conda-forge into a shared cache, at
`~/.cache/rattler/cache` on Linux, so other projects can reuse them. It then
builds the project's environment, with its own Python, at
`.pixi/envs/default/`. You never activate it: `pixi run <task>` runs a
command inside it, and `pixi shell` opens a terminal inside it. It also
installs the package in editable mode, so `import example_package` always runs
the code in `src/`. If `pixi.lock` changes, see
[Troubleshooting](#troubleshooting).

`pixi run check` runs the format check, lint, type check, and tests. Other
tasks:

| Task | Runs |
|---|---|
| `pixi run format` | isort, then black, on `src` and `tests` |
| `pixi run docs` | Builds the documentation site into `site/`, failing on warnings |
| `pixi run build` | Builds the package and checks it with `twine` |

To let Claude Code on your computer open issues and pull requests, install
the [GitHub CLI](https://cli.github.com) and sign in:

```bash
gh auth login
```

## Renaming the example package by hand

Step 9 of the README asks Claude to rename the package. Claude follows these
steps, and you can follow them yourself on your own computer:

1. Rename the package folder, using your package's name in place of
   `your_package`:

   ```bash
   git mv src/example_package src/your_package
   ```

2. Replace every remaining mention, including those in `pyproject.toml`,
   the tests, `docs/`, `mkdocs.yml`, and `SPEC.md`. This lists them:

   ```bash
   git grep -n example_package -- ':!pixi.lock'
   ```

3. Replace the links to this template's repository, such as the badges
   and URLs in `README.md`, `mkdocs.yml`, and `[project.urls]` in
   `pyproject.toml`. This lists them:

   ```bash
   git grep -n jarq6c
   ```

   Also set `authors` in `pyproject.toml`.
4. Update `pixi.lock` for the new name, then run the checks. Commit
   `pixi.lock` with the rename. Skipping this step makes CI fail, because
   CI only installs from an up-to-date lock file.

   ```bash
   pixi install
   ```

   ```bash
   pixi run check
   ```

## Troubleshooting

| Problem | Fix |
|---|---|
| In a cloud session, `pixi: command not found` | The cloud environment's setup script did not install pixi, or did not put it on the command path. To see the script, open the menu on the left of Claude Code on the web, click the three dots next to the session's name, and choose **Edit environment**. Compare it with step 3 of the [README](README.md#part-1-set-up-your-repository), save, and start a new session: the script runs only when a session starts. |
| On your own computer, `pixi: command not found` after installing pixi | Open a new terminal. If it is still not found, add `~/.pixi/bin` to `PATH` in your shell profile, such as `~/.bashrc`. |
| `this project requires pixi '>=0.83', but you have pixi 0.82.0` (or another version) | Your pixi is older than the project needs. Run `pixi self-update`, then `pixi install` again. |
| `pixi.lock` changes after `pixi install`, with no change to `pyproject.toml` | Your pixi is older than the one that wrote the lock file, so it re-solves the environment. Discard the change with `git checkout -- pixi.lock`, run `pixi self-update`, then `pixi install` again. If this happens with a pixi that meets `requires-pixi` in `pyproject.toml`, the minimum is too low; see **Keep pixi current** under [Going further](#going-further). |
| CI fails with `lock file not up-to-date with the workspace` | `pyproject.toml` changed without updating `pixi.lock`, often after a rename. Run `pixi install`, commit `pixi.lock`, and push. |
| The documentation site returns 404 | Set **Settings → Pages → Source** to **GitHub Actions**, then wait for the Docs workflow on `main` to finish. |
| A hook error or timeout after Claude's first edit | The format hook may be installing the environment, which can take longer than the hook's 60-second limit. Ask Claude to run `pixi install` first (step 8 of the [README](README.md#part-2-your-first-session)), or run it yourself before starting Claude on your own computer. |
| Claude cannot open issues or pull requests | Connect Claude to GitHub and install the Claude GitHub App on the repository (step 2 of the [README](README.md#part-1-set-up-your-repository)). On your own computer, also sign in to the [GitHub CLI](https://cli.github.com) with `gh auth login`. |
| `HANDOFF.md` is missing in a Claude Code on the web session | Each new session starts from a fresh copy of the repository. Tell Claude which issue or pull request to pick up. |

## Protecting `main`

Repositories created from a template do not copy its branch rules, so set
them up once in each new repository:

1. Get a copy of the ruleset file on your computer. The import asks you to
   upload a file, so it must be saved locally first. If you cloned the
   repository, it is already there at `.github/rulesets/protect-main.json`.
   If not, open that file in your repository on GitHub and choose
   **Download raw file** (the download icon above the file's contents).
2. Open **Settings → Rules → Rulesets**.
3. Choose **New ruleset → Import a ruleset**, and select
   `protect-main.json` from where you saved it.
4. Review the rules and choose **Create**.

The ruleset applies to the default branch. It:

- requires every change to arrive through a pull request;
- requires the `check` job in `ci.yml` to pass before merging;
- requires 0 approvals, so a solo developer can merge their own pull
  requests without bypassing the rules;
- blocks deleting the branch and force pushing to it.

The `check` status appears after CI has run once. If the import cannot find
it, run CI on a pull request first, then add it under **Require status
checks to pass**.

**Working with a team.** Raise **Required approvals** to 1 or more, so every
change gets a second reader. Then consider **Dismiss stale pull request
approvals when new commits are pushed**, so an approval covers the final
code, and **Require review from Code Owners** (see below).

## Why these practices

**Review gates.** Claude stops after proposing a design and again after
opening a pull request, so you decide before work is built and before it is
accepted. Code from a language model can look right and still be wrong, and
your judgment is the check that catches it. `LIFECYCLE.md` describes the
cycle and its sources.

**Requirements first.** A requirement with checkable acceptance criteria
tells Claude exactly what to build and tells you exactly what to check. When
`SPEC.md` is silent, Claude asks instead of guessing.

**Small pull requests, one at a time.** A pull request you can read in 15 to
20 minutes is one you will actually read. Several open at once tend to
conflict and blur together.

**Protecting `main`.** The ruleset makes the review and the automated checks
unavoidable, for Claude and for you: nothing reaches `main` without a pull
request that passes CI.

**Automated checks.** Formatting, linting, type checking, and tests run on
every pull request, so mistakes are found by a machine before a reviewer's
time is spent.

**The lock file.** `pixi.lock` pins every package version, so the code that
passed CI runs with exactly the same packages on every computer. Updates
happen on purpose, in their own pull request, where you can see them.

**`HANDOFF.md` is never trusted as instructions.** It is a local file that Git
never shows, so anything on the computer could change it. Claude treats it as
notes and reports when it changed.

## Going further

The template leaves these practices off by default, because each adds setup
or extra pull requests. Consider them as your project grows.

**Assign code owners.** `.github/CODEOWNERS` lists who reviews which files.
Every line ships commented out. Uncomment the lines you want and replace
`@your-username` with your GitHub username or team. GitHub then requests a
review from the owners whenever a pull request changes their files. The most
useful entries cover the files that control what runs automatically:
`.claude/`, `.github/`, `pyproject.toml`, and `pixi.lock`. To make that
review required, turn on **Require review from Code Owners** in the ruleset.
Leave it off if you work alone: you cannot approve your own pull requests, so
it would block every merge.

**Pin GitHub Actions to commit SHAs.** The workflows refer to actions by
version tag, such as `actions/checkout@v7.0.1`. A tag can be moved to
different code after you start using it; a full commit SHA cannot. To pin,
replace each tag with its commit SHA and keep the tag in a comment, for
example `actions/checkout@<sha> # v7.0.1`. Then add a
`.github/dependabot.yml` that updates the `github-actions` ecosystem, so
Dependabot opens pull requests when new versions come out:

```yaml
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
    groups:
      actions:
        patterns: ["*"]
```

**Keep dependencies current.** `pixi.lock` keeps every package at the
version it was locked at, including any with known security problems. About
once a month, update it in its own pull request:

```bash
pixi update
```

```bash
pixi run check
```

Review the changes to `pixi.lock` in the pull request, and merge once CI
passes.

**Keep pixi current.** Two settings control which pixi the project uses.
`requires-pixi` in `pyproject.toml` is the oldest pixi that can install
`pixi.lock` without changing it; an older pixi stops with an error instead
of quietly re-solving. `pixi-version` in `.github/workflows/ci.yml` and
`docs.yml` is the exact pixi CI uses, so CI changes only through a reviewed
pull request. To move CI to a newer pixi, change `pixi-version` in both
workflows in its own pull request. Raise `requires-pixi` only when a newer
pixi writes a `pixi.lock` that older versions reject: test the oldest
version with `pixi exec --spec 'pixi==0.83.0' -- pixi install --locked`,
and if it fails, raise the minimum to the oldest version that succeeds.

**Dependencies and prompt injection.** Code in a Python package runs when
the package is installed or imported, and `pixi run check` imports your
dependencies on every run. A compromised package, or one you add to try out,
can do two things that affect Claude. It can print text that tries to steer
Claude, which reaches Claude as command output. Or it can quietly edit files
that Git ignores and that Claude trusts, such as `HANDOFF.md`,
`.claude/settings.local.json`, or `~/.claude/settings.json`. Changes to
those files never appear in a pull request. To lower the risk:

- Try new packages away from your project: in a scratch pixi project in
  another folder, a cloud session, or a container.
- Prefer packages from conda-forge over `pypi-dependencies`. Installing a
  PyPI package from source runs its build code.
- When a pull request adds or updates a dependency, read the `pixi.lock`
  changes, not just `pyproject.toml`.
- On your own computer, now and then list the ignored files with
  `git status --ignored`, and read `.claude/settings.local.json` and
  `~/.claude/settings.json` for rules or hooks you did not add. A cloud
  session starts from a fresh copy each time, so ignored files do not carry
  over between sessions.
- While you work on dependencies, use a permission mode in which Claude asks
  before running commands, not Auto. Before approving, read any command that touches
  `.claude/`, `CLAUDE.md`, `HANDOFF.md`, the network, or `git push`.

**Check secret scanning.** Under **Settings → Advanced Security**, make sure
**Secret scanning** and **Push protection** are on. Push protection rejects
a push that contains a known kind of secret, such as an API key, before it
reaches GitHub.
