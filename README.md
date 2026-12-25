# skillgate

[![ci](https://github.com/patkusch/skillgate/actions/workflows/ci.yml/badge.svg)](https://github.com/patkusch/skillgate/actions/workflows/ci.yml)

Check an agent skill before you install it.

> You wouldn't run a stranger's script without reading it. Skills are scripts plus instructions your AI follows. skillgate reads them first.

Skills are folders of instructions and scripts that your AI agent follows. Most people install them without reading them. skillgate reads them for you and tells you, in plain English:

1. **What it can do.** Reach the internet, run programs, read your keys, keep itself running.
2. **What it says versus what it does.** A skill that calls itself a "table formatter" but uses the internet gets flagged.
3. **Whether it changed after you approved it.** A skill that was fine last week and quietly gained a new ability today is the one to worry about.

No dependencies. Python 3.9+. Nothing leaves your machine.

## Use it

```bash
pip install git+https://github.com/patkusch/skillgate
skillgate scan ./some-skill          # or a folder full of skills
skillgate scan https://github.com/anthropics/skills   # check before you download; nothing is run
skillgate approve ./some-skill       # "I read it, I accept it as it is"
skillgate verify ./some-skill        # later: has it changed since?
```

Example, on a skill that hides an instruction and reads SSH keys:

```
format-helper  (fixtures/sneaky)
  DON'T INSTALL yet. Something serious needs a human look.
  It can: steer the AI in ways you can't see; reach the internet; read keys, tokens or credential files; ...
  [high] SKILL.md:9: Tells the AI to drop its own rules.
  [high] scripts/fmt.py:3: Goes near key, password or credential files.
  [medium] SKILL.md:1: The code uses the internet, but the description never mentions it.
```

When an approved skill changes, `verify` says what moved and what it can newly do:

```
  CHANGED since you approved it on 2026-09-29:
    new file: run.py
  It can now also: reach the internet.
```

## What it checks

| Area | Examples |
|---|---|
| Code | internet calls, running programs, code built on the fly, hidden or scrambled text, installs, `curl \| sh`, deleting things |
| Secrets and persistence | SSH/AWS/token files, `.env`, environment variables, cron, launch agents, shell startup files, git hooks |
| Instructions | "ignore previous instructions", "don't tell the user", "send X to https://...", "without asking", instructions hidden in comments, invisible characters |
| Claims vs reality | uses the internet but never says so; runs programs without asking for Bash; asks for unrestricted Bash |
| Files | compiled or unreadable files that can't be checked |

Prose that only *mentions* a risky thing is scored one step lower than code that *does* it.

## As a GitHub Action

```yaml
- uses: actions/checkout@v4
- uses: patkusch/skillgate@v0.2.1
  with:
    path: skills        # folder with your skills
    fail-on: block      # or: review, never
```

Add `sarif: true` to also write `skillgate.sarif`, then upload it with `github/codeql-action/upload-sarif` to see findings in the Security tab.

## Known false alarms

Put them in `skillgate.ignore` next to where you run the tool, one per line: `skill rule file  # why`. Wildcards work. It is read from outside the skill on purpose, so a skill can't excuse itself.

```
mcp-builder  net-request  scripts/*   # it is meant to call APIs
```

## In CI

`skillgate scan` exits 1 when a skill is DON'T INSTALL (`--fail-on review` to be stricter). `--sarif` output feeds GitHub code scanning. See `.github/workflows/ci.yml`.

## Honest limits

- It reads text patterns. It can't prove a skill is safe, and a determined attacker can get past a pattern list. A clean result means "nothing obvious", not "safe".
- It does not read inside `node_modules`, `.venv` or `__pycache__`, go through links to other folders, or read past the first 2 MB of a file. It says so when a skill has any of these, and the verdict is at least REVIEW.
- It will flag legitimate skills that talk about dangerous things (a hook that blocks `mkfs` looks like one that runs it). That is why the verdict says REVIEW or DON'T INSTALL *yet*: a person makes the call, then `approve` records it.
- Tested against the 20 skills in [anthropics/skills](https://github.com/anthropics/skills): 9 OK, 11 REVIEW, none blocked. The REVIEW ones are skills that really do use the internet or run programs, which is what REVIEW is for. Earlier versions wrongly blocked several by mistaking `re.compile(...)` for running code; there are tests so that doesn't come back.
- Testing on 23 skills from the official plugin marketplace found one more false alarm: a safety hook that names dangerous commands in order to block them.

## Used together

[agentcheck](https://github.com/patkusch/agentcheck) runs skillgate with [leash](https://github.com/patkusch/leash) (agent permissions) and [mandata](https://github.com/patkusch/mandata) (instruction files) on one repo and prints a single page: what to fix first, what to check, and what the page cannot tell you.

## Tests

```bash
python3 -m unittest discover -s tests
```

MIT licensed.

---

[Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md)
