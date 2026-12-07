#!/usr/bin/env python3
"""Structural checks for the agentic engineering system in this repository.

Run through ./scripts/check-framework.sh.

Checks that the eight agents, the skills, the rules, the hook configuration,
and the engineering documents are present, well formed, and consistent with
each other. It validates structure. It does not validate compatibility with
any particular Claude Code version.

Standard library only. Front matter is read with a small parser that supports
what this repository uses: `key: value` pairs and `- item` lists.
"""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

AGENTS = [
    "orchestrator", "product-manager", "architect", "backend-engineer",
    "frontend-engineer", "qa-engineer", "security-engineer", "code-reviewer",
]
READ_ONLY_AGENTS = ["qa-engineer", "security-engineer", "code-reviewer"]
WRITE_TOOLS = {"Edit", "Write", "NotebookEdit", "MultiEdit"}

KNOWLEDGE_SKILLS = [
    "go-idioms", "go-package-architecture", "go-module-design", "go-functional-programming",
    "go-struct-composition", "go-interfaces", "go-error-handling", "go-context-concurrency",
    "go-database-architecture", "go-http-api", "go-testing", "go-security", "go-performance",
    "go-documentation", "go-dependency-management", "go-code-review", "go-refactoring",
    "go-release-management",
]
WORKFLOW_SKILLS = [
    "plan-feature", "implement-feature", "verify-change", "review-change", "cf-security-review",
    "prepare-pr", "design-architecture", "tdd-cycle", "fix-bug", "refactor-code", "security-audit",
    "write-docs", "prepare-release",
]
# Skills that act on a human approval and must not be started by the model.
HUMAN_ONLY_SKILLS = ["implement-feature", "prepare-pr", "prepare-release"]
# Skills that run as a read-only agent in a forked context.
FORKED_SKILLS = {
    "review-change": "code-reviewer",
    "cf-security-review": "security-engineer",
    "security-audit": "security-engineer",
}
# Names Claude Code already uses; a project skill with one of these would replace it.
RESERVED_SKILL_NAMES = {"security-review", "review", "init", "simplify", "code-review", "loop", "run", "debug", "batch"}

REQUIRED_FILES = [
    "AGENTS.md", "CLAUDE.md", "README.md", "CONTRIBUTING.md", "LICENSE", ".gitignore",
    ".claude/settings.json", ".claude/hooks/guard.py", ".claude/hooks/run-guard.sh",
    ".claude/rules/coding-standards.md", ".claude/rules/database.md",
    ".claude/rules/security.md", ".claude/rules/testing.md",
    ".claude/skills/plan-feature/plan-template.md",
    ".claude/skills/design-architecture/adr-template.md",
    ".github/workflows/ci.yml", ".github/PULL_REQUEST_TEMPLATE.md",
    "docs/engineering/architecture.md", "docs/engineering/agents.md",
    "docs/engineering/skills.md", "docs/engineering/workflows.md",
    "docs/engineering/security.md",
    "docs/engineering/policies/git-policy.md",
    "docs/engineering/policies/deployment-policy.md",
    "docs/engineering/policies/permissions.md",
    "docs/engineering/templates/feature-request.md",
    "docs/engineering/templates/bug-report.md",
    "scripts/verify.sh", "scripts/check-framework.sh", "scripts/test_hooks.py",
    "examples/README.md",
]
EXECUTABLES = [
    ".claude/hooks/guard.py", ".claude/hooks/run-guard.sh",
    "scripts/verify.sh", "scripts/check-framework.sh",
]
SECRET_DENY_RULES = ["Read(./.env)", "Read(./.env.*)", "Read(./secrets/**)", "Read(./**/*.pem)", "Read(./**/*.key)"]

errors = []


def error(message):
    errors.append(message)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as handle:
        return handle.read()


def exists(rel):
    return os.path.exists(os.path.join(ROOT, rel))


def front_matter(rel):
    """Return (fields, body). fields maps keys to a string or a list of strings."""
    text = read(rel)
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        error("%s: missing YAML front matter opening delimiter" % rel)
        return {}, text
    try:
        end = lines.index("---", 1)
    except ValueError:
        error("%s: front matter is not closed" % rel)
        return {}, text
    fields, key = {}, None
    for number, line in enumerate(lines[1:end], start=2):
        if not line.strip():
            continue
        item = re.match(r"^\s+-\s+(.*)$", line)
        pair = re.match(r"^([A-Za-z][A-Za-z0-9_-]*):\s*(.*)$", line)
        if item and key is not None:
            if not isinstance(fields[key], list):
                fields[key] = []
            fields[key].append(item.group(1).strip().strip("\"'"))
        elif pair:
            key = pair.group(1)
            value = pair.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            fields[key] = value
        else:
            error("%s:%d: front matter line is not `key: value` or `- item`" % (rel, number))
    return fields, "\n".join(lines[end + 1:])


def tool_names(value):
    """Split a tools field, keeping `Agent(a, b)` together, and return bare names."""
    if isinstance(value, list):
        parts = value
    else:
        parts = re.split(r",\s*(?![^()]*\))", value or "")
    return [re.sub(r"\(.*\)$", "", p.strip()) for p in parts if p.strip()]


def check_required_files():
    for rel in REQUIRED_FILES:
        if not exists(rel):
            error("missing required file: %s" % rel)
    for rel in EXECUTABLES:
        if exists(rel) and not os.access(os.path.join(ROOT, rel), os.X_OK):
            error("%s is not executable" % rel)
    if exists(".claude/commands"):
        error(".claude/commands/ exists: this repository defines slash commands as skills in .claude/skills/")


def check_agents():
    directory = os.path.join(ROOT, ".claude", "agents")
    found = sorted(f[:-3] for f in os.listdir(directory) if f.endswith(".md")) if os.path.isdir(directory) else []
    if len(found) != 8:
        error("expected 8 agent definitions, found %d" % len(found))
    for name in AGENTS:
        if name not in found:
            error("missing agent definition: .claude/agents/%s.md" % name)
    for name in found:
        if name not in AGENTS:
            error("unexpected agent definition: .claude/agents/%s.md" % name)

    for name in found:
        rel = ".claude/agents/%s.md" % name
        fields, body = front_matter(rel)
        if fields.get("name") != name:
            error("%s: name %r does not match the file name" % (rel, fields.get("name")))
        if not fields.get("description"):
            error("%s: missing description" % rel)
        if "tools" not in fields:
            error("%s: no tools list, so the agent would inherit every tool" % rel)
        tools = tool_names(fields.get("tools", ""))
        if fields.get("permissionMode") in ("bypassPermissions", "dontAsk", "auto", "acceptEdits"):
            error("%s: permissionMode %s loosens the approval prompts" % (rel, fields["permissionMode"]))
        if name in READ_ONLY_AGENTS:
            writers = WRITE_TOOLS.intersection(tools)
            if writers:
                error("%s: read-only agent has write tools: %s" % (rel, ", ".join(sorted(writers))))
            if "Agent" in tools or "Task" in tools:
                error("%s: read-only agent can spawn agents" % rel)
        if name == "product-manager" and "Bash" in tools:
            error("%s: the product-manager has no shell" % rel)
        skills = fields.get("skills", [])
        for skill in skills if isinstance(skills, list) else [skills]:
            if skill and not exists(".claude/skills/%s/SKILL.md" % skill):
                error("%s: preloads unknown skill %r" % (rel, skill))
        if len(body.strip()) < 200:
            error("%s: instructions are suspiciously short" % rel)


def check_skills():
    directory = os.path.join(ROOT, ".claude", "skills")
    found = sorted(d for d in os.listdir(directory) if os.path.isdir(os.path.join(directory, d))) if os.path.isdir(directory) else []
    expected = KNOWLEDGE_SKILLS + WORKFLOW_SKILLS
    for name in expected:
        if name not in found:
            error("missing skill: .claude/skills/%s/SKILL.md" % name)
    for name in found:
        if name not in expected:
            error("unlisted skill %r: add it to scripts/check_framework.py and docs/engineering/skills.md" % name)

    seen = {}
    for name in found:
        rel = ".claude/skills/%s/SKILL.md" % name
        if not exists(rel):
            error("%s: missing SKILL.md" % rel)
            continue
        fields, body = front_matter(rel)
        declared = fields.get("name")
        if declared != name:
            error("%s: name %r does not match the directory name" % (rel, declared))
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
            error("%s: skill names are lowercase letters, digits, and hyphens, at most 64 characters" % rel)
        if name in RESERVED_SKILL_NAMES:
            error("%s: %r would replace a Claude Code built-in" % (rel, name))
        if declared in seen:
            error("%s: duplicate skill name, also declared in %s" % (rel, seen[declared]))
        seen[declared] = rel
        description = fields.get("description", "")
        if not description:
            error("%s: missing description" % rel)
        elif len(description) > 1024:
            error("%s: description is %d characters; keep it under 1024" % (rel, len(description)))
        if len(body.strip()) < 300:
            error("%s: instructions are suspiciously short" % rel)
        if "allowed-tools" in fields:
            error("%s: allowed-tools pre-approves tools without a prompt; this repository does not use it" % rel)

        if name in HUMAN_ONLY_SKILLS and fields.get("disable-model-invocation") != "true":
            error("%s: must set disable-model-invocation: true (it acts on a human approval)" % rel)
        if name in FORKED_SKILLS:
            if fields.get("context") != "fork":
                error("%s: must run with context: fork" % rel)
            if fields.get("agent") != FORKED_SKILLS[name]:
                error("%s: must run as agent %s" % (rel, FORKED_SKILLS[name]))
            blocked = fields.get("disallowed-tools", [])
            for tool in ("Edit", "Write"):
                if tool not in blocked:
                    error("%s: disallowed-tools must include %s" % (rel, tool))
        agent = fields.get("agent")
        if agent and agent not in AGENTS:
            error("%s: runs as unknown agent %r" % (rel, agent))
        if name in WORKFLOW_SKILLS and "$ARGUMENTS" not in body:
            error("%s: workflow skill does not use $ARGUMENTS" % rel)
    return found


def check_settings():
    rel = ".claude/settings.json"
    if not exists(rel):
        return
    try:
        settings = json.loads(read(rel))
    except ValueError as err:
        error("%s: invalid JSON: %s" % (rel, err))
        return
    permissions = settings.get("permissions", {})
    if permissions.get("defaultMode", "default") != "default":
        error("%s: permissions.defaultMode must be \"default\"" % rel)
    if permissions.get("disableBypassPermissionsMode") != "disable":
        error("%s: permissions.disableBypassPermissionsMode must be \"disable\"" % rel)
    deny = permissions.get("deny", [])
    for rule in SECRET_DENY_RULES:
        if rule not in deny:
            error("%s: missing deny rule %s" % (rel, rule))
    for rule in permissions.get("allow", []):
        if rule in ("Bash", "Bash(*)", "Edit", "Write", "*") or re.fullmatch(r"Bash\((git push|git merge|go get|rm|sudo|curl|kubectl|terraform)\b.*\)", rule):
            error("%s: allow rule %r pre-approves an action that needs human approval" % (rel, rule))

    hooks = settings.get("hooks", {}).get("PreToolUse", [])
    commands = {}
    for entry in hooks:
        for hook in entry.get("hooks", []):
            commands[entry.get("matcher", "")] = hook.get("command", "")
    bash = [c for m, c in commands.items() if "Bash" in m.split("|")]
    edits = [c for m, c in commands.items() if {"Edit", "Write"} <= set(m.split("|"))]
    if not any("run-guard.sh" in c and c.rstrip().endswith("bash") for c in bash):
        error("%s: no PreToolUse hook runs run-guard.sh bash for the Bash tool" % rel)
    if not any("run-guard.sh" in c and c.rstrip().endswith("files") for c in edits):
        error("%s: no PreToolUse hook runs run-guard.sh files for Edit and Write" % rel)
    for command in commands.values():
        for path in re.findall(r"\.claude/hooks/[A-Za-z0-9_.-]+", command):
            if not exists(path):
                error("%s: hook command refers to missing file %s" % (rel, path))


def markdown_files():
    skip = {".git", "node_modules", "vendor", "worktrees"}
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in skip]
        for name in files:
            if name.endswith(".md"):
                yield os.path.relpath(os.path.join(base, name), ROOT).replace(os.sep, "/")


def check_references(skills):
    """Every skill, agent, and relative link named in the Markdown resolves."""
    slash_ok = set(skills) | {"security-review", "plan", "hooks", "permissions", "agents", "memory", "fewer-permission-prompts"}
    for rel in markdown_files():
        text = read(rel)
        prose = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
        for name in set(re.findall(r"`(go-[a-z-]+)`", prose)):
            if name not in skills and name != "go-platform":
                error("%s: refers to unknown skill `%s`" % (rel, name))
        for name in set(re.findall(r"(?<![\w/.`}>-])`?/([a-z][a-z0-9]*(?:-[a-z0-9]+)+)(?![\w-]|\.[a-z]|/)", prose)):
            if name not in slash_ok:
                error("%s: refers to unknown command /%s" % (rel, name))
        for target in re.findall(r"\]\(([^)\s]+)\)", prose):
            if re.match(r"^(https?:|mailto:|#)", target):
                continue
            path = target.split("#", 1)[0]
            if not path:
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(rel), path))
            if not exists(resolved):
                error("%s: broken link to %s" % (rel, target))


def check_documents(skills):
    if exists("docs/engineering/skills.md"):
        text = read("docs/engineering/skills.md")
        for name in skills:
            if "`%s`" % name not in text and "`/%s`" % name not in text:
                error("docs/engineering/skills.md: does not document skill %s" % name)
    for rel in ("docs/engineering/agents.md", "AGENTS.md"):
        if exists(rel):
            text = read(rel)
            for name in AGENTS:
                if "`%s`" % name not in text:
                    error("%s: does not mention agent %s" % (rel, name))
    if exists("docs/engineering/workflows.md"):
        text = read("docs/engineering/workflows.md")
        for name in WORKFLOW_SKILLS:
            if "/%s" % name not in text:
                error("docs/engineering/workflows.md: does not mention /%s" % name)
    if exists("CLAUDE.md") and not re.search(r"(?m)^@AGENTS\.md\s*$", read("CLAUDE.md")):
        error("CLAUDE.md: must import AGENTS.md with a line reading @AGENTS.md")


def main():
    check_required_files()
    check_agents()
    skills = check_skills()
    check_settings()
    check_references(skills)
    check_documents(skills)

    if errors:
        for message in errors:
            print("ERROR: %s" % message, file=sys.stderr)
        print("Framework structure: %d problem(s)" % len(errors), file=sys.stderr)
        return 1
    print("Claude settings JSON: valid")
    print("Agent definitions: %d" % len(AGENTS))
    print("Skills: %d (%d Go engineering, %d workflow)" % (len(skills), len(KNOWLEDGE_SKILLS), len(WORKFLOW_SKILLS)))
    print("Framework structure: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
