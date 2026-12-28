# Contributing at 40C3

Five steps from clone to pull request. Use whichever editor or agent (harness) you like.

**You need:** a GitHub account, your own agent with your own API key, Linux with `git`, `make` and [`uv`](https://docs.astral.sh/uv/). Document import only runs on Linux; on macOS or Windows use a Linux VM (WSL2 is untested). No setup? Ask the maintainer, or take on the text walkthrough or the phone test on <https://fedistage.wolkenbar.de>.

## 1. Fork and clone

[Fork](https://github.com/rstockm/fedistage/fork) on GitHub, then (not below `/tmp`, or a sandbox test fails):

```sh
git clone https://github.com/<your-name>/fedistage.git && cd fedistage
git remote add upstream https://github.com/rstockm/fedistage.git
```

## 2. Set up

System packages:

```sh
# Debian/Ubuntu
sudo apt-get install libreoffice-impress poppler-utils bubblewrap util-linux gettext fonts-liberation fonts-crosextra-carlito
# Fedora
sudo dnf install libreoffice-impress poppler-utils bubblewrap util-linux gettext liberation-fonts google-carlito-fonts
```

Ubuntu 24.04 and later blocks the sandbox; `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0` opens it until the next reboot.

Then either run `make demo && make dev` yourself (<http://localhost:8000>), or start your agent in the project folder with:

```text
Set up this project for me.
1. Read AGENTS.md, CONTRIBUTING.md and openspec/config.yaml. These rules apply to everything that follows.
2. Check the prerequisites in docs/entwicklung.md. Ask before installing anything or using sudo.
3. Install OpenSpec following https://raw.githubusercontent.com/Fission-AI/OpenSpec/main/install.md
   and set it up for this harness. The project is already initialized: do not recreate openspec/.
   `git status` must be clean afterwards.
4. Run `make demo` and `make check`.
5. Summarize in ten lines at most: current state, open tasks, what does not work.
```

## 3. Use OpenSpec

[OpenSpec](https://openspec.dev/docs) records *what* gets built before any code is written. Without the prompt from step 2:

```sh
curl -fsSL https://openspec.dev/cli/install.sh | sh   # or: npm install -g @fission-ai/openspec (Node >= 22.20)
openspec init --tools <your-harness> --scope global   # e.g. claude, opencode, codex, cursor
openspec list                                         # open changes
```

Restart your harness afterwards. `export OPENSPEC_TELEMETRY=0` turns telemetry off.

- **Read:** `openspec/changes/add-fedistage-mvp/` with `proposal.md`, `design.md`, `tasks.md` and `specs/`.
- **Bugs, wording, small fixes:** no change needed.
- **Larger change in behavior:** your own change via `/openspec-propose <name>` (Codex: `$openspec-propose`), agree on the proposal in the issue, then `/openspec-apply-change`. Do not extend the MVP change; only update `openspec/specs/` when archiving.

## 4. Pick a task

The [issues labelled `40C3`](https://github.com/rstockm/fedistage/issues?q=is%3Aopen+label%3A40C3) are the task list; `good first issue` is a good start. One person per issue; comment or ask to be assigned before you begin. Pairing is welcome.

## 5. Build and submit

```sh
git fetch upstream && git switch -c topic/short-description upstream/main
# work
make check       # always
make smoke       # also for flows or UI (needs Chromium)
git fetch upstream && git merge upstream/main
git push -u origin HEAD
```

Open a pull request and fill in the template. CI must be green; the maintainer merges. A merge does not deploy anything.

## Development rules

Binding for humans and agents ([AGENTS.md](AGENTS.md)):

- **KISS:** Django templates, own CSS, vanilla JS. No HTMX, Tailwind or Node in the app.
- **One issue, one branch, one small pull request.** No drive-by refactoring, no reformatting. Never discard other people's changes, never force-push to their branches.
- **Language:** docs, specs, code comments and commit subjects are in English. The UI has German source strings plus an English translation in `django.po`.
- **UI:** follow the [style guide](docs/styleguide.md); values only through the variables in `static/app.css`.
- **Tests** run against `tests/fakemasto.py`. Real sign-ins only with consent and a test account; delete test posts afterwards.
- **Never** commit secrets, tokens, private talks, profiles, location data or screenshots of real sessions. Report security problems privately ([SECURITY.md](SECURITY.md)).
- **New dependencies** only after agreement in the issue. Propose new runtime services and security, data or operations decisions as an ADR in `docs/adr/`.
- **License:** your contribution is AGPL-3.0-or-later; you confirm that you may contribute it, including agent-generated code.

Where things usually collide:

| File | Rule |
| --- | --- |
| `models.py`, migrations | Only with the `migration` label, at most one open at a time. |
| `static/app.css`, `django.po` | Change only the affected lines; never run `msgmerge` over the whole file. |
| `docs/screenshots/`, `docs/sbom*` | Leave alone, the maintainer renews them. Attach a screenshot to your pull request. |
| `40C3/`, `docs/ux/index.html`, old images in `docs/ux/` | Historical, stay unchanged. |

Use `git worktree` for a second working copy on the same machine. `make dev` (port 8000) and `make smoke` (port 8765) use fixed ports and cannot run twice.

## Reference

[Commands and variables](docs/entwicklung.md) · [Interfaces](docs/schnittstellen.md) · [Project plan](docs/projektplan.md) · [User journeys](docs/ux/fediverse.md) · [Running on Linux](docs/linux.md)

**Screenshots (maintainer):** `make screenshots` creates them on `main` from the demo data, desktop 1,440 × 900 and mobile 390 × 844; also check usability at 320 CSS pixels. Covered are search, slide, profile, sign-in, private preview, publishing, conversation and material offer. Link them relatively with alt text, name any gaps, no mock-ups posing as screenshots.
