# Changelog

All notable changes to this project are listed here, newest first.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.2.1](https://github.com/patkusch/skillgate/releases/tag/v0.2.1) - 2026-12-25

### Fixed
- A skill that was linked into a skills folder, rather than copied, was left out of `scan` and `verify` without a word. It is now checked like the others.
- A skill asking for Bash with no limits was not reported when its tools were written as a list, such as `[Bash, Read]` or with quotes around each name.
- A damaged lock file, or one in a folder that does not exist, ended in a Python error. It now gives a plain message and exit code 2, and a damaged file is left as it was.
- `rm -fr ~`, `rm -r -f /` and `rm -rf "$HOME"` were missed: only `rm -r` and `rm -rf` with a bare path were noticed.
- `curl ... | python3` runs whatever it downloads, just like `curl ... | sh`, but only the shell version was reported. Python, Node, Perl and Ruby now count too, and so does `sudo -E bash`.
- `skillgate scan my-skill/SKILL.md` answered "No SKILL.md found". It now checks the skill that file belongs to.
- A SKILL.md saved by a Windows editor starts with an invisible marker. skillgate called it hidden text, said DON'T INSTALL, and could not read the name or description. One marker at the very start is now ignored.

## [0.2.0](https://github.com/patkusch/skillgate/releases/tag/v0.2.0) - 2026-12-14

### Fixed
- A skill could hide code in `node_modules`, `.venv` or `__pycache__` and still get OK, because skillgate skipped those folders without saying so. It now says which folders it did not read, and the verdict is REVIEW.
- A link to a folder outside the skill was passed over in silence. It is now pointed out, and `verify` notices if it starts pointing somewhere else.
- A file that could not be opened was left out of the result. It is now pointed out, and the verdict is REVIEW.
- Padding a file past the 2 MB limit hid whatever came after it, and the skill could still get OK. A file that was only partly read now gets REVIEW.
- `Bash(*)` and `Bash(*:*)` allow any command, like plain `Bash`, and are now reported the same way.
- A description written as `description: >` with the text below it no longer shows a stray `>`, and an empty one is noticed.
- `verify` said "never approved" when the path was typed differently from when it was approved (`./skills/x`, a full path, or from another folder). The lock file now counts paths from where it is. Older lock files still work.
- `approve` refuses a web address. It used to record a temporary folder that `verify` could never find again.

## [0.1.1](https://github.com/patkusch/skillgate/releases/tag/v0.1.1) - 2026-12-10

### Added
- `skillgate --version` prints the version.
- Tests for the plain-text, JSON and SARIF reports.

### Fixed
- The GitHub Action now uses the current `actions/setup-python`, so people who use it no longer run an outdated step.

## [0.1.0] - 2026-09-29

First release. It checks an agent skill before you install it: what it can touch, what it says it does, and whether it changed since you approved it.

- An ignore file, so you can silence a finding you have decided is fine.
- Scanning a skill straight from a GitHub address.
- A GitHub Action that runs the check on pull requests.
- Fewer false alarms: several were found by running it on real skills and fixed before the release.
