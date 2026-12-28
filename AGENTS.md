# FediStage

- KISS: the shortest path to a real talk and a real conversation. Django templates, own CSS, vanilla JS; no HTMX/Tailwind/Node.
- UI: `docs/styleguide.md` is binding; values only through the variables in `static/app.css`.
- Docs, specs and code comments in English. Decisions in `docs/adr/`, behavior in `openspec/changes/`. Interfaces: `docs/schnittstellen.md`.
- Check: `make check`; for flows or UI also `make smoke`, and update the README text.
- Tests use `tests/fakemasto.py`. Real servers (`scripts/live-check.py`) only when asked; delete test posts, never print tokens.
- `40C3/`, `docs/ux/index.html` and the old images in `docs/ux/` are historical and stay unchanged.
- No publishing, push or deployment without being asked. Own code is AGPL-3.0-or-later.

## Working in parallel (binding for humans and agents)

Many people work at the same time, each in their own clone. Details: `CONTRIBUTING.md`.

- One task (issue), one branch, one small pull request. Change nothing outside the task: no drive-by refactoring, no reformatting, no re-sorting.
- Fetch `main` and update your branch before starting and before the pull request. Never discard other people's changes, no force-push to their branches.
- `models.py` and migrations only if the task carries the `migration` label (at most one open at a time).
- `static/app.css` and `django.po`: only the affected lines. Do not run `msgmerge` over the whole file.
- Do not renew in pull requests: `docs/screenshots/`, `docs/sbom*`. The maintainer does that on `main`. For visible changes attach a screenshot to the pull request.
- New dependencies only after agreement in the issue.
- Larger behavior changes: own change under `openspec/changes/<name>/`, do not extend the MVP change.
