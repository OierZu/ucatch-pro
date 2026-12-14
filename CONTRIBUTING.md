# Contributing

1. Create a branch per task: `git checkout -b feat/<module>-<task>` (e.g. `feat/hydro-calibration`).
2. Work inside your own package (see the team split in `docs/ARCHITECTURE.md`).
3. Before pushing: `ruff check src tests && lint-imports && pytest -m "not slow"`.
4. Open a pull request to `main`. CI must be green and one teammate must review it.
5. Changes to `core/entities.py` or `core/protocols.py` require approval from the whole team.
6. Everything in the repository (code, comments, docs, commit messages) is written in English.
