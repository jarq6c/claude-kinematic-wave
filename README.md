# claude-python-template

[![CI](https://github.com/jarq6c/claude-python-template/actions/workflows/ci.yml/badge.svg)](https://github.com/jarq6c/claude-python-template/actions/workflows/ci.yml)
[![Docs](https://github.com/jarq6c/claude-python-template/actions/workflows/docs.yml/badge.svg)](https://jarq6c.github.io/claude-python-template/)

A template for building a Python package with
[Claude Code](https://code.claude.com/docs) on the web. You describe what you
need; Claude proposes how to build it, writes the code and tests, and opens
each change for you to review on GitHub. Nothing moves forward without your
approval.

It is written for researchers, scientists, and engineers who write some Python
but are not professional software developers. You do not need to know Git,
continuous integration, or packaging tools before you start: the steps below
say what to click, what to type, and what you should see. Experienced
developers can skim the numbered steps and skip the explanations.

The template includes a small working example, `example_package`, which
computes the Nash-Sutcliffe efficiency of simulated streamflow. It shows one
requirement carried all the way from `SPEC.md` to code, tests, and a
[published documentation site](https://jarq6c.github.io/claude-python-template/).

**Where to find more:** [GUIDE.md](GUIDE.md) is the reference: a
[glossary](GUIDE.md#glossary), what each file is for, settings,
[troubleshooting](GUIDE.md#troubleshooting), and
[why the template works this way](GUIDE.md#why-these-practices).

## Contents

- [Before you start](#before-you-start)
- [Part 1: Set up your repository](#part-1-set-up-your-repository)
- [Part 2: Your first session](#part-2-your-first-session)
- [Part 3: The development cycle](#part-3-the-development-cycle)
- [Part 4: Day to day](#part-4-day-to-day)
- [Make this README yours](#make-this-readme-yours)

## Before you start

You need:

- a [GitHub](https://github.com) account;
- a Claude account with access to
  [Claude Code on the web](https://claude.ai/code);
- about an hour for Parts 1 and 2.

You do not need to install anything on your computer. Claude works in a cloud
environment, and you review its work on GitHub in your browser. To work on
your own computer as well, see
[Working on your own computer](GUIDE.md#working-on-your-own-computer).

New to terms like *repository*, *branch*, or *pull request*? Each is explained
in two or three sentences in the [glossary](GUIDE.md#glossary).

## Part 1: Set up your repository

You do these steps once per project, in your browser.

**1. Create your repository from the template.** On this template's GitHub
page, choose **Use this template → Create a new repository**. Pick a name and
choose **Private** or **Public**.

*You should see* your new repository, with the same files as the template.

**2. Give Claude access to it.** Connect your GitHub account to Claude at
<https://claude.ai/connect-github>, and install the Claude GitHub App on the
new repository when asked. Claude needs this to read the code, push branches,
and open issues and pull requests.

*You should see* your repository in the list when you start a session at
[claude.ai/code](https://claude.ai/code).

**3. Create a cloud environment for the repository.** A cloud environment is
the computer Claude works on: what it may reach on the internet and what is
installed when each session starts. This project needs
[pixi](https://pixi.sh), the tool that installs Python and every package the
project uses. Create an environment for it:

1. At [claude.ai/code](https://claude.ai/code), start a new session. It
   preselects an environment and a repository.
2. Click **Choose environment**, then **+ New environment**.
3. Give the environment a name you will recognize, such as your repository's
   name, and add your repository.
4. Set **Network access** and the **Setup script** as shown below. Leave
   **Network secrets** and **Environment variables** empty; this project
   needs neither.

The settings:

- **Network access:** limited, with package managers allowed, plus this
  allowed host:

  ```text
  conda-mapping.prefix.dev
  ```

- **Setup script:**

  ```bash
  mkdir -p /root/.pixi/bin
  curl -fsSL -o /tmp/pixi.tar.gz https://github.com/prefix-dev/pixi/releases/latest/download/pixi-x86_64-unknown-linux-musl.tar.gz
  tar -xzf /tmp/pixi.tar.gz -C /root/.pixi/bin
  rm /tmp/pixi.tar.gz
  ln -sf /root/.pixi/bin/pixi /usr/local/bin/pixi
  ```

The setup script installs pixi each time a session starts, and its last line
puts pixi on the command path so Claude can run it by name. The allowed host
lets pixi look up which conda packages match Python package names.

*You should see* the new environment under **Choose environment**. You can
start a session with it now or after steps 4 to 6; step 7 picks up from
there. If a session later reports that pixi is not found, see
[Troubleshooting](GUIDE.md#troubleshooting).

**4. Turn on the documentation site.** In your repository on GitHub, open
**Settings → Pages** and set **Source** to **GitHub Actions**.

*You should see* the site at `https://<your-username>.github.io/<repository>/`
after the first change is merged into `main`.

**5. Protect `main`.** `main` is the branch that holds your accepted work.
Protecting it means every change must come through a pull request that
passes the automated checks. Follow
[Protecting `main`](GUIDE.md#protecting-main); it takes a few minutes.
*Why:* [protecting `main`](GUIDE.md#why-these-practices).

**6. Turn on security alerts.** Open **Settings → Advanced Security** (called
**Code security** on some accounts) and turn on **Dependabot alerts**,
**Dependabot security updates**, and **Private vulnerability reporting**.
GitHub then tells you when a package your project uses has a known security
problem, and gives people a private way to report one. `SECURITY.md` points
reporters to that private route.

## Part 2: Your first session

**7. Start a session.** At [claude.ai/code](https://claude.ai/code), start a
new session. Under **Choose environment**, pick the environment from step 3,
and check that your repository is selected. Use this environment for every
session on this project. Then type your requests in the prompt box. In a cloud
session, Claude edits files without asking; it asks before other actions,
depending on the permission mode you pick next to the prompt box. When it
asks, read the command before approving it. Either way, nothing reaches
`main` until you merge a pull request.

**8. Check that everything works.** Type:

> Run `pixi install` and then `pixi run check`, and tell me the results.

`pixi install` creates the project's environment: its own copy of Python and
every package, in a folder named `.pixi/envs/default/` inside the repository
(about 600 MB). Folders whose names start with a dot are hidden in most file
browsers, so you may never see it. Git ignores it, and it can be deleted
safely: `pixi install` rebuilds it exactly from `pixi.lock`.
`pixi run check` then runs the format check, linter, type checker, and
tests.

*You should see* Claude report that all checks passed and the tests ran. If
not, ask Claude what failed, or see [Troubleshooting](GUIDE.md#troubleshooting).

**9. Make your first change: rename the example package.** Every new project
needs this, and it walks through one full cycle. Type:

> Rename `example_package` to `flow_metrics`, following the rename steps in
> GUIDE.md.

Use your own package name: lowercase letters, digits, and underscores. Then:

1. **Claude proposes the change as a GitHub issue and stops.** Read it. Check
   the list of files it will change and the decisions it asks you to make.
   Reply on the issue to approve it or ask for changes, then tell Claude in the
   session.
2. **Claude makes the change and opens a pull request, then stops.** Open the
   pull request on GitHub. Read the summary, then **Files changed**. Wait for
   the green check mark, which means the automated checks passed.
3. **Review.** To ask for a change, comment on a line in **Files changed** and
   tell Claude. Claude pushes a fix and replies with the commit that made it.
   Resolve the comment once you are satisfied.
4. **Merge.** Choose **Merge pull request**. The change is now on `main`.

You have now been through every gate.

**10. Replace the example requirements.** `SPEC.md` still describes the
example. Start your own project with its first requirement:

> Help me replace the example requirement in SPEC.md with my project's first
> requirement. The package should …

Claude asks questions, then proposes the requirement as a pull request that
changes only `SPEC.md`. Set the `Status` line at the top of `SPEC.md` to show
how settled the requirements are: `alpha`, `beta`, `candidate`, or `release`.
If your project uses conventions other than those in `STYLE.md`, such as a
different docstring style, change `STYLE.md` the same way. The next section
describes the cycle that follows.

## Part 3: The development cycle

All work follows the same loop, in every stage: **you state a need, Claude
offers candidate solutions with trade-offs and a recommendation, you judge
them, and Claude refines** until you approve. You decide; Claude proposes,
builds, and checks. [LIFECYCLE.md](LIFECYCLE.md) defines the stages in full;
this table shows them from your side.

| Stage | What you say | What you get back | What you check before approving |
|---|---|---|---|
| Requirements analysis | "Help me write a requirement in SPEC.md: the package should …" | A pull request that changes only `SPEC.md` | Each acceptance criterion names a specific input and expected result |
| System design | "Propose a design for REQ-002-…" | A design as a GitHub issue | Files, functions, planned tests, and the decisions listed |
| Coding and testing | Approve the design on the issue | One pull request with code, tests, and a table of checks | A test per acceptance criterion, checks passed, explanations make sense |
| Deployment | "Prepare a release." | A release plan as an issue, then a version change | Version number and release notes, before Claude tags the release |
| Maintenance | "This gives the wrong answer when …" | A triage of the problem and which stage it returns to | That the routing makes sense; for a bug, a test that fails before the fix |

Some habits make the cycle work:

- **Start from requirements.** Claude never invents requirements. If
  `SPEC.md` does not cover something, Claude asks rather than guesses.
- **Expect one small pull request at a time,** sized to read in 15 to
  20 minutes. *Why:* [small pull requests](GUIDE.md#why-these-practices).
- **Read the "Decisions needing review" section** of each pull request. It
  lists every choice Claude made that the requirements did not dictate.
- **Ask why.** If code or a decision is unclear, ask on the pull request.
  Understanding what you merge is the point of reviewing it.

## Part 4: Day to day

**Starting a session.** Each new session on the web starts from a fresh copy
of the repository, so begin by naming the work: "Continue with issue #12" or
"Address the review comments on pull request #15." Claude also keeps notes
in `HANDOFF.md`, a local file that is never committed. When it exists, Claude
tells you when it was last changed, so you can spot changes you did not
expect. Notes in it last only as long as the session, so the issues and pull
requests on GitHub are the lasting record.

**One pull request at a time.** Claude does not start new work until the
open pull request is merged, unless you say otherwise. This keeps every
change small and reviewable.

**Monthly upkeep.** About once a month, ask Claude to update the locked
package versions:

> Update the dependencies with `pixi update` in a new pull request.

Read the changes to `pixi.lock` in the pull request, and merge once the checks
pass. See [Keep dependencies current](GUIDE.md#going-further) for why, and
[Dependencies and prompt injection](GUIDE.md#going-further) for the risks to
watch.

**Changing how Claude works.** Claude follows `CLAUDE.md` (the workflow),
`LIFECYCLE.md` (the stages), `STYLE.md` (code conventions), and `SPEC.md`
(what to build). Edit them as your project's needs change, through a pull
request like any other change. To stop Claude asking before specific
commands, see [Claude Code settings](GUIDE.md#claude-code-settings).

## Make this README yours

This README is for setting up the template. Once your project is set up,
replace it with a README about your project: what it does, how to install it,
and how to use it. Keep [GUIDE.md](GUIDE.md), and link to it from your new
README so collaborators can find the setup and workflow reference.

## License

Apache License 2.0. See [LICENSE](LICENSE).
