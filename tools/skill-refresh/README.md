# Automatic skill updates for Billcraft

## Set up a trusted clone

1. Install Git and Python 3.10 or newer on PATH. On Windows use Python with the `python` command and Git Bash. On macOS or Linux use `python3` in the commands below. Use the default user skill locations. Configure Git HTTPS access to GitHub, including TEEJORAM/Billcraft for private references.
2. Review this folder, `.codex/hooks.json` and `.claude/settings.json`. Only trust checkouts whose code you control. Hook approval permits executing repository code, including future edits to the Python file. Inspect changes before opening a new session.
3. From the repository root, run the following once per computer and user account. This authorizes the same updater version across all three projects and immediately populates the skill folders before indexing.

   ```sh
   python -I tools/skill-refresh/refresh.py enable
   ```

4. In each clone, open the project from its actual root with the same path spelling. Trust the project in each client. In Codex review and approve the SessionStart command under Hooks or `/hooks`. In Claude Code review project settings and check `/hooks`. Restart both clients. A new path, changed command or client policy can require approval again. No trust decisions ship in Git.

## Verify and manage

Start a session and inspect the timestamp and revisions in `~/.agents/billcraft-portable/<role>.json` before running a manual check. Roles are app, design and guide. Each new SessionStart event attempts a refresh, including resume when the client emits the event. A fresh source has a full commit ID. A cached or unavailable source, lock contention, a timeout or a protected path means some content may still be old. Use local skills and report gaps. Restart if a client already indexed older metadata.

- `python -I tools/skill-refresh/refresh.py check` retries the refresh and prints the report. A partial result exits nonzero.
- `python -I tools/skill-refresh/refresh.py disable` stops this updater for all three clones. It leaves installed content and backups in place. Review changes and rerun enable when the updater digest changes. Disable any redundant user-level updater before enabling this one.
- `python -I tools/skill-refresh/test_refresh.py` runs offline regression tests.

## Scope and trust

All roles fetch Flutter, Superpowers and private Billcraft references. The application also fetches Dart, Rust, Codeguard and Cloudflare. The exact GitHub sources, branches and approved names are in refresh.py. Without private access the public sources can still refresh. The cache holds shallow bare repositories, including private application content when authorized. Keep the cache private and outside shared or published directories.

Only allowlisted Flutter, Dart and Superpowers Markdown can update shared skills in `~/.agents/skills`, `~/.claude/skills` and recognized Superpowers plugin caches. This affects other projects. Matching files become managed. Unrecognized differing files and subsequent edits are preserved and reported. Plugin releases use their Git tag for comparison. Use the plugin manager for plugin code and upgrades. This helper does not install executable dependencies, delete retired files or edit the checkout. Keep local overrides and security pins. Fetched instructions can still be misleading. Review them before use.

The state directory contains snapshots by source and revision, a managed file hash list and timestamped backups. To restore an overwritten file, disable updates, close both clients, compare the backup against your edits and copy the selected file back to the same path relative to your home folder. New files have no previous version. Review before removing any. Cache and backup history can grow over time.
