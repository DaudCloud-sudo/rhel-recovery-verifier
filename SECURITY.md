# Security policy

## Supported versions

The project is pre-release (0.x). Only the latest commit on `main` receives fixes.

## Reporting a vulnerability

Report privately through GitHub: on the repository's **Security** tab, choose **Report a vulnerability**. If that option is not available, open an issue that says you have a security report, without technical details, and the maintainer will arrange a private channel.

Include the affected version or commit, the environment, and the smallest synthetic reproduction you can. Never include real backup data, credentials or keys.

## Relevant classes of issue

- The tool reports success without fully checking the declared contract (a false pass).
- A path in the contract or the restored tree escapes the restore root, for example through symlinks or `..`.
- The tool writes to the source data or modifies or deletes backups.
- Credentials appear in reports, logs or error output.
