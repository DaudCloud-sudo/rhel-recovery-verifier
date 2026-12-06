# Working instructions for contributors and AI agents

## Roles

- AI agents may design, implement, test and document changes.
- The maintainer owns every decision: scope, releases, merges and anything published. Ask when a choice is genuinely theirs; otherwise pick the conventional option and state it in the PR.
- All changes reach `main` through a feature branch and a pull request that the maintainer merges. Never push to `main`, force-push a shared branch or rewrite published history.

## Engineering rules

- Read README.md, docs/ROADMAP.md and the relevant docs/design file before changing scope.
- Follow the reliability principles in README.md. A change that can produce a false pass is a release blocker.
- Every behaviour change ships with tests covering the success and the failure paths. Keep `ruff check`, `ruff format --check` and the unittest suite green.
- Runtime code uses the Python standard library only (ADR 0002). Adding a dependency needs a new ADR.
- Record a significant design choice as a new ADR in docs/decisions/.
- Update CHANGELOG.md under "Unreleased" and the README capability table in the same PR as the change.

## Honesty and evidence

- Mark every capability as implemented, planned or later. Never describe planned behaviour as working.
- Recovery claims need a dated drill record in docs/drills/ that states the environment, commands, expected result and observed result.
- Say which environment a command ran in. Windows, CI containers and a RHEL VM give different evidence about permissions and SELinux.

## Safety and privacy

- Use synthetic data only. Never commit backup repositories, passwords, keys, `.env` files, real logs or disk images.
- Commit with the maintainer's GitHub no-reply address, never a personal email.
- Keep SELinux enforcing and firewalls on. Explain an access failure; never disable a protection to hide it.
- Run destructive storage experiments only on disposable images, never on a system disk.
