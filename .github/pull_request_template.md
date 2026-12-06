## What and why

<!-- One or two sentences. Link the requirement (FR-xx / NFR-xx) or issue. -->

## How it was verified

<!-- Commands run and the environment (CI, RHEL version, etc.). -->

## Checklist

- [ ] Tests cover both the passing and the failing behaviour
- [ ] `ruff check .`, `ruff format --check .` and the unittest suite pass
- [ ] No change can let the tool report a pass without checking everything
- [ ] CHANGELOG (Unreleased) and README capability table updated if behaviour changed
- [ ] No real data, credentials or personal email in files or commits
