# Cognivyn Open Agent Skills

Open-source, task-focused skills for agent clients such as [Kilo](https://kilo.ai/) and [Claude Code](https://docs.anthropic.com/en/docs/claude-code). Each skill is a self-contained directory with a `SKILL.md` file that tells an agent when and how to use it.

## Skills at a glance

| Skill | Use it when you want to… | Main requirements | Documentation |
| --- | --- | --- | --- |
| [`bun-dokploy-infisical`](./bun-dokploy-infisical/) | Generate Bun monorepo Dockerfile and Compose deployment assets for Dokploy, Traefik, and Infisical runtime secret injection | Bun monorepo, Docker Compose, Dokploy, Traefik, and an Infisical Universal Auth machine identity | [Overview](./docs/skills/bun-dokploy-infisical/README.md) · [`SKILL.md`](./bun-dokploy-infisical/SKILL.md) |
| [`bun-turbo-perf`](./bun-turbo-perf/) | Diagnose and speed up a Bun + Turborepo + TypeScript monorepo — cache hit rate, typecheck (TypeScript 7 / tsrs / Vite+), CI, and Docker | Bun workspaces, Turborepo 2.x, TypeScript; Python 3 for the audit/benchmark scripts | [Overview](./docs/skills/bun-turbo-perf/README.md) · [`SKILL.md`](./bun-turbo-perf/SKILL.md) |
| [`ci-fast`](./ci-fast/) | Accelerate repository CI pipelines to sub-minute turnaround with strict time budgets, timing-based test sharding, and PR test selection | GitHub CLI (`gh`), Bun runtime, Git | [Overview](./docs/skills/ci-fast/README.md) · [`SKILL.md`](./ci-fast/SKILL.md) |
| [`env-sync-infisical`](./env-sync-infisical/) | Audit a monorepo .env.example files against env-var usage and Infisical secrets, then report gaps and drift across environments | Infisical CLI with an active login session | [Overview](./docs/skills/env-sync-infisical/README.md) · [`SKILL.md`](./env-sync-infisical/SKILL.md) |
| [`gh-epic-issue`](./gh-epic-issue/) | Create an epic GitHub issue with child issues, linked as native sub-issues or via a task-list fallback | GitHub CLI (`gh`) installed and authenticated | [Overview](./docs/skills/gh-epic-issue/README.md) · [`SKILL.md`](./gh-epic-issue/SKILL.md) |
| [`gh-issue-create`](./gh-issue-create/) | Create a GitHub issue from the current repository, including a plan or Markdown checklist | GitHub CLI (`gh`) installed and authenticated | [Overview](./docs/skills/gh-issue-create/README.md) · [`SKILL.md`](./gh-issue-create/SKILL.md) |
| [`gh-project`](./gh-project/) | View and update GitHub Projects v2 items - list items, add issues/PRs, move Status and Priority fields | GitHub CLI (`gh`) with the `project` OAuth scope | [Overview](./docs/skills/gh-project/README.md) · [`SKILL.md`](./gh-project/SKILL.md) |
| [`gh-task-complete`](./gh-task-complete/) | Complete a GitHub task end to end: verify checks, post a summary, close the issue, update project status, clean up the branch | GitHub CLI (`gh`) installed and authenticated | [Overview](./docs/skills/gh-task-complete/README.md) · [`SKILL.md`](./gh-task-complete/SKILL.md) |
| [`git-clean`](./git-clean/) | Safely synchronize the local `main` branch with `origin` without losing local work | Git and an `origin` remote | [Overview](./docs/skills/git-clean/README.md) · [`SKILL.md`](./git-clean/SKILL.md) |
| [`git-clean-local`](./git-clean-local/) | Delete stale local branches while keeping protected branches intact, with a dry-run preview and explicit confirmation | Git | [Overview](./docs/skills/git-clean-local/README.md) · [`SKILL.md`](./git-clean-local/SKILL.md) |
| [`journey-capture`](./journey-capture/) | Automate step-by-step screenshot capture across web app user journeys (signup, checkout, onboarding) using `agent-browser`. Produces numbered screenshots plus a `journey.json` manifest | `agent-browser` CLI installed | [Overview](./docs/skills/journey-capture/README.md) · [`SKILL.md`](./journey-capture/SKILL.md) |
| [`gh-next-issue`](./gh-next-issue/) | Pick the next GitHub issue to work on, ranked by project fields, labels, and milestones, with confirmation before branching | GitHub CLI (`gh`) installed and authenticated | [Overview](./docs/skills/gh-next-issue/README.md) · [`SKILL.md`](./gh-next-issue/SKILL.md) |
| [`telegram-mode`](./telegram-mode/) | Compress assistant prose into concise or Telegram-style English to reduce output tokens while keeping code and paths exact | Any supported agent client | [Overview](./docs/skills/telegram-mode/README.md) · [`SKILL.md`](./telegram-mode/SKILL.md) |
| [`win-disk-diagnostics`](./win-disk-diagnostics/) | Inspect, diagnose, and audit Windows storage volumes, locked NT kernel space, developer bloat, and OS waste | PowerShell 5.1+ (Windows) | [Overview](./docs/skills/win-disk-diagnostics/README.md) · [`SKILL.md`](./win-disk-diagnostics/SKILL.md) |

The [skill-specific documentation](./docs/skills/) contains concise usage and safety notes. The corresponding `SKILL.md` is the authoritative workflow an agent follows.

## Repository documentation

The repository-wide guidance is organized under [`docs/`](./docs/):

- [Architecture](./docs/architecture.md) explains the package contract and discovery boundaries.
- [Scalability](./docs/scalability.md) explains progressive disclosure and safe catalog growth.
- [Authoring guide](./docs/authoring-guide.md) explains how to create and update skills.
- [Validation](./docs/validation.md) lists local checks and pull-request quality gates.

Skill packages intentionally remain top-level directories because the CLI and supported agent clients discover them by locating `SKILL.md`. Shared policy belongs in `docs/`; skill-specific detail belongs in each package's `references/`, `scripts/`, or `templates/` directory.

## Slash commands in OpenCode

Skills and slash commands are separate registries, so a `SKILL.md` alone never adds a slash command. This repository ships thin wrappers under [`.opencode/commands/`](./.opencode/commands/) that load a skill and forward `$ARGUMENTS`:

| Command | Loads | Requires |
| --- | --- | --- |
| `/ci-fast` | `ci-fast` | GitHub CLI (`gh`), Bun, Git |
| `/bun-turbo-perf` | `bun-turbo-perf` | Bun workspaces, Turborepo, TypeScript, Python 3 |
| `/git-clean` | `git-clean` | Git with an `origin` remote |
| `/git-clean-local` | `git-clean-local` | Git |
| `/gh-issue-create <title>` | `gh-issue-create` | `gh` installed and authenticated |
| `/gh-next-issue` | `gh-next-issue` | `gh` installed and authenticated |
| `/gh-epic-issue <title>` | `gh-epic-issue` | `gh` installed and authenticated |
| `/gh-project` | `gh-project` | `gh` with the `project` scope |
| `/gh-task-complete` | `gh-task-complete` | `gh` installed and authenticated |
| `/telegram-mode [lite\|full\|off]` | `telegram-mode` | Any supported agent client |

The wrappers add no workflow steps; each `SKILL.md` stays authoritative. Copy the wrapper pattern when adding a command for a new skill, and install the skill itself with `./agent-skills add <name>` so the client can load it.

## Quick start

1. Clone this repository.
2. Initialize a local skills workspace.
3. List available skills.
4. Add the skill folders you need to your agent client’s skills directory.
5. Restart or reload the client so it discovers the skill.

```bash
./agent-skills init
./agent-skills list
./agent-skills validate
./agent-skills add git-clean
```

For the GitHub issue skill, authenticate the CLI once before use:

```bash
gh auth login
gh auth status
```

## CLI commands

The repository includes a dependency-free Python CLI. Run it from the repository root or any subdirectory.

```text
agent-skills init [--skills-dir PATH]
agent-skills create NAME [--directory PATH]
agent-skills list
agent-skills validate [NAME ...]
agent-skills add NAME [NAME ...] [--link]
agent-skills remove NAME [NAME ...] [--force]
```

### `init`

Creates `.agent-skills/config.json` and `.agent-skills/manifest.json` in the repository and creates the configured skills directory. The default destination is `$HOME/.agents/skills`. Run it repeatedly without changing existing configuration.

### `create`

Creates a new top-level skill directory containing a valid `SKILL.md`. When creating in the repository root, it also creates `docs/skills/<name>/README.md`. Names must use lowercase letters, numbers, and single hyphens, such as `release-notes`.

```bash
./agent-skills create release-notes
```

The command refuses to overwrite an existing skill. Complete the generated trigger description, workflow, safety rules, and validation instructions before committing the skill.

### `list`

Lists repository skills and labels each local skill as `available` or `added`. It also lists skills visible on the local `origin/main` remote-tracking branch. The command does not fetch from the network, so the remote section reflects the most recent local Git fetch. It is read-only and can be used before `init`.

```text
local:
  git-clean       added
  gh-issue-create available
remote (origin/main):
  git-clean
  gh-issue-create
```

If no `origin/main` tracking branch is available, the command reports the remote section as unavailable or empty while still showing local skills.

### `validate`

Checks one named skill or all repository skills when no name is supplied. Validation verifies the `SKILL.md` frontmatter, that the declared skill name matches its directory, and that optional dependencies exist. Dependencies use the supported metadata form:

```markdown
---
name: release-notes
description: >-
  Create release notes from a repository history.
metadata:
  dependencies:
    - git-clean
---
```

The command is read-only and returns a non-zero exit status when any skill is invalid, a dependency is missing, or dependencies form a cycle. It detects malformed or unterminated frontmatter, missing required fields, name mismatches, invalid dependency names, self-dependencies, and circular dependency chains.

### `add`

Copies skills into the initialized skills directory by default. Use `--link` to create a directory symlink when the client and platform support it.

```bash
./agent-skills add gh-issue-create git-clean
./agent-skills add git-clean --link
```

Skills are validated before being added. Existing destinations are never silently overwritten.

### `remove`

Removes only skills recorded in the workspace manifest. If a copied skill contains local modifications, removal stops unless `--force` is provided. Unmanaged directories are never removed.

```bash
./agent-skills remove git-clean
./agent-skills remove git-clean --force
```

`remove` affects only the local added copy or link; it does not delete the source skill from this repository.

## Installation without the CLI

Skills are discovered from a **skills directory**. The CLI above is the recommended workflow. You can also install an individual skill manually by cloning this repository and then linking or copying that skill’s folder.

```bash
git clone https://github.com/Cognivyn/agent-skills.git
cd agent-skills
```

### Link on macOS or Linux

```bash
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD/<skill>" "$HOME/.agents/skills/<skill>"
```

### Link on Windows

Run the following from an elevated PowerShell prompt. Update the destination if your client uses a different skills directory:

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.agents\skills" | Out-Null
cmd /c mklink /J "$env:USERPROFILE\.agents\skills\<skill>" "$PWD\<skill>"
```

### Copy instead of linking

Use a copy when you want an independent installation that does not track repository changes:

```bash
mkdir -p "$HOME/.agents/skills/<skill>"
cp -R "./<skill>/"* "$HOME/.agents/skills/<skill>/"
```

After installation, restart or reload the agent client. If your client uses a different skills directory, follow that client’s documentation and substitute its path in the commands above.

## How discovery works

Every skill directory contains a `SKILL.md` with YAML frontmatter:

```markdown
---
name: git-clean
description: >-
  Safely synchronize a local main branch with origin ...
---
```

The agent uses the `name` and `description` to decide when the skill applies, then follows the workflow in the body of `SKILL.md`. Keep trigger descriptions specific enough to avoid accidental matches and include the important safety boundaries in the workflow itself.

## Safety and scope

- **`gh-issue-create`** detects the active shell before writing a multi-line issue body. It uses `--body-file`, reuses existing labels, avoids hardcoded repository paths, and verifies the result with `gh issue list`.
- **`git-clean`** checks for local changes before switching branches or fetching. It never uses `git reset --hard`, `git clean`, forced checkout, or automatic conflict resolution. Dirty trees, detached HEADs, rebase conflicts, and stash-restore conflicts stop for explicit user action.
- The CLI validates skills before adding them, tracks added names in `.agent-skills/manifest.json`, and restricts removal to manifest-managed destinations.
- `agent-skills validate` checks frontmatter and `metadata.dependencies` without modifying the repository.

Read each skill’s `SKILL.md` before adapting it for another agent client or workflow.

## Contributing

Contributions are welcome. Read the [authoring guide](./docs/authoring-guide.md) and [validation guide](./docs/validation.md) before making changes. Add each new skill as its own top-level directory containing a `SKILL.md` with valid YAML frontmatter, concise trigger language, a deterministic workflow, safety rules, and validation instructions. Add a short companion guide under `docs/skills/<skill>/README.md`, then update the skills table above.

Create a scaffold with:

```bash
./agent-skills create my-skill
```

Before opening a pull request, run the repository’s skill validator and test suite from the repository root:

```bash
./agent-skills validate
python -m unittest discover -s tests -v
```

Run the CLI test suite and also verify Markdown links and examples, test shell-specific commands in the environments they target, and confirm that the README describes the current skill inventory.
