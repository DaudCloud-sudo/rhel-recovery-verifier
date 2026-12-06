# Contributing

## Set up

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e . ruff
```

## Before opening a pull request

```bash
ruff check .
ruff format --check .
python -m unittest discover -s tests -v
```

CI runs the same checks in Red Hat UBI 9 (Python 3.9) and UBI 10 (Python 3.12) containers and on Ubuntu (Python 3.12, 3.13), and builds the package.

## Workflow

1. Branch from `main`: `feat/…`, `fix/…`, `docs/…` or `chore/…`.
2. Make small commits with [Conventional Commit](https://www.conventionalcommits.org/) messages, such as `feat: add SHA-256 content check`.
3. Add tests for both the passing and the failing behaviour.
4. Update `CHANGELOG.md` (Unreleased) and the README capability table if behaviour changed.
5. Open a pull request. The maintainer reviews and merges it.

## Rules

- Standard library only at runtime ([ADR 0002](docs/decisions/0002-python-standard-library-only.md)).
- Synthetic data only: no real backups, credentials or personal data in issues, tests or examples.
- A change that could make the tool report success without checking everything is a blocker. See the reliability principles in README.md.
- Read [AGENTS.md](AGENTS.md) for the full working rules.
