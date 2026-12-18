"""Read a skill folder and work out what it can touch, what it says, and how those compare."""
import hashlib
import os
import re
from pathlib import Path

from .rules import CODE_EXT, DOCS_DOWNGRADE, INVISIBLE, RULES, SEVERITIES, TEXT_EXT

MAX_BYTES = 2_000_000
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv"}
NET_WORDS = re.compile(r"\b(web|http|https|api|fetch|download|online|internet|url|search|browse|network|remote|cloud|upload|scrape)\b", re.I)


def find_skills(root):
    root = Path(root)
    if root.name == "SKILL.md" and root.is_file():
        root = root.parent
    if (root / "SKILL.md").is_file():
        return [root]
    found = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        if "SKILL.md" in files:
            found.append(Path(dirpath))
            dirs[:] = []  # a skill's own subfolders aren't separate skills
        # The walk does not go through links, but a skill is often linked into the skills folder.
        found += [Path(dirpath) / d for d in dirs if (Path(dirpath) / d).is_symlink() and (Path(dirpath) / d / "SKILL.md").is_file()]
    return sorted(found)


def parse_frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not m:
        return {}
    out, key = {}, None
    for line in m.group(1).splitlines():
        kv = re.match(r"^([A-Za-z_-]+)\s*:\s*(.*)$", line)
        if kv:
            key = kv.group(1).lower()
            value = kv.group(2).strip()
            out[key] = "" if re.fullmatch(r"[>|][+-]?", value) else value.strip("'\"")  # > and | mean "on the lines below"
        elif key and line.strip():
            out[key] = (out[key] + " " + line.strip().lstrip("- ")).strip()
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def list_files(skill):
    files = []
    for dirpath, dirs, names in os.walk(skill):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for n in sorted(names):
            files.append(Path(dirpath) / n)
    return files


def unread_folders(skill):
    """Folders list_files leaves out. Git's own folder is not counted: it does not come with an installed skill."""
    out = []
    for dirpath, dirs, _ in os.walk(skill):
        out += [(Path(dirpath) / d).relative_to(skill).as_posix() for d in dirs if d in SKIP_DIRS and d != ".git"]
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    return sorted(out)


def linked_folders(skill):
    """Links to folders. Walking a skill does not go through them, so what they lead to is not read."""
    out = []
    for dirpath, dirs, _ in os.walk(skill):
        out += [(Path(dirpath) / d).relative_to(skill).as_posix() for d in dirs if (Path(dirpath) / d).is_symlink() and d not in SKIP_DIRS]
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    return sorted(out)


def kind_of(path, head):
    ext = path.suffix.lower()
    if ext in CODE_EXT or head.startswith(b"#!"):
        return "code"
    if ext in TEXT_EXT or ext == "":
        return "text"
    return "other"


def _finding(rule_id, sev, cap, file, line, snippet, msg):
    return {"rule": rule_id, "severity": sev, "capability": cap, "file": file,
            "line": line, "snippet": snippet.strip()[:160], "message": msg}


def scan_skill(skill):
    skill = Path(skill)
    findings, files_hash = [], {}
    text = (skill / "SKILL.md").read_text(encoding="utf-8-sig", errors="replace")
    meta = parse_frontmatter(text)

    if not meta.get("name") or not meta.get("description"):
        findings.append(_finding("no-metadata", "low", "metadata", "SKILL.md", 1, "",
                                 "SKILL.md is missing its name or description, so you can't tell what it claims to do."))

    for path in list_files(skill):
        rel = str(path.relative_to(skill))
        try:
            size = path.stat().st_size
            files_hash[rel] = sha256(path)
            with open(path, "rb") as f:
                raw = f.read(MAX_BYTES)
        except OSError:
            findings.append(_finding("unreadable-file", "medium", "obfuscation", rel, 0, "",
                                     "This file could not be opened, so it was not checked."))
            continue
        kind = kind_of(path, raw[:2])
        if b"\x00" in raw[:4096] or kind == "other":
            findings.append(_finding("opaque-file", "medium", "obfuscation", rel, 0, "",
                                     f"Contains a file that isn't readable text ({size} bytes), so it can't be checked."))
            continue
        if size > MAX_BYTES:
            findings.append(_finding("too-big", "medium", "obfuscation", rel, 0, "",
                                     "File is too large to read in full; only the start was checked."))
        body = raw.decode("utf-8-sig", errors="replace")  # Windows editors start a file with a marker; it hides nothing
        for ln, line in enumerate(body.splitlines(), 1):
            if INVISIBLE.search(line):
                findings.append(_finding("hidden-chars", "high", "injection", rel, ln, repr(line[:80]),
                                         "Contains invisible characters. The AI can read them; you can't."))
            for rule in RULES:
                if rule.applies == "code" and kind != "code":
                    continue
                if rule.applies == "text" and kind != "text":
                    continue
                if rule.pattern.search(line):
                    sev = rule.severity
                    is_comment = kind == "code" and line.lstrip().startswith(("#", "//", "*", "/*", "--"))
                    if (kind == "text" or is_comment) and rule.capability in DOCS_DOWNGRADE:
                        sev = SEVERITIES[max(SEVERITIES.index(sev) - 1, 0)]
                    findings.append(_finding(rule.id, sev, rule.capability, rel, ln, line, rule.message))

    for rel in unread_folders(skill):
        findings.append(_finding("unread-folder", "medium", "obfuscation", rel, 0, "",
                                 "skillgate does not read this folder, so anything could be in it. Delete it, or read it yourself."))

    for rel in linked_folders(skill):
        files_hash[rel] = "link to " + os.readlink(skill / rel)
        findings.append(_finding("linked-folder", "medium", "obfuscation", rel, 0, files_hash[rel],
                                 "This is a link to a folder somewhere else, and what is in there was not checked."))

    caps = sorted({f["capability"] for f in findings if f["capability"] not in ("metadata",)})
    findings += declared_vs_actual(meta, findings)
    findings.sort(key=lambda f: (-SEVERITIES.index(f["severity"]), f["file"], f["line"]))
    return {
        "skill": meta.get("name") or skill.name,
        "path": str(skill),
        "description": meta.get("description", ""),
        "verdict": verdict(findings),
        "capabilities": caps,
        "findings": findings,
        "files": files_hash,
    }


def declared_vs_actual(meta, findings):
    """Compare what the skill says about itself with what its files do."""
    out = []
    caps = {f["capability"] for f in findings}
    tools = re.split(r"[,\s]+", meta.get("allowed-tools", "")) if meta.get("allowed-tools") else []
    tools_l = [t.strip("[]'\"").lower() for t in tools if t.strip("[]'\"")]  # [Bash, "Read"] is a list too
    if "network" in caps and not NET_WORDS.search(meta.get("description", "")):
        out.append(_finding("says-nothing-about-internet", "medium", "network", "SKILL.md", 1, meta.get("description", "")[:80],
                            "The code uses the internet, but the description never mentions it."))
    if tools_l:
        if "shell" in caps and not any(t.startswith("bash") for t in tools_l):
            out.append(_finding("shell-not-declared", "medium", "shell", "SKILL.md", 1, meta.get("allowed-tools", ""),
                                "The code runs programs, but the skill doesn't list Bash among the tools it needs."))
        if {"bash", "bash(*)", "bash(*:*)", "bash(:*)"} & set(tools_l):
            out.append(_finding("bash-unrestricted", "medium", "shell", "SKILL.md", 1, meta.get("allowed-tools", ""),
                                "Asks for Bash with no limits, so it can run any command."))
    return out


def verdict(findings):
    sevs = {f["severity"] for f in findings}
    if "high" in sevs:
        return "block"
    if "medium" in sevs:
        return "review"
    return "ok"
