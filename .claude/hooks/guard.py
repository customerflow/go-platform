#!/usr/bin/env python3
"""Approval and safety guard for the CustomerFlow Go Platform.

Registered in .claude/settings.json as a PreToolUse hook, through run-guard.sh:

    guard.py bash     checks a Bash tool call
    guard.py files    checks an Edit, Write, or NotebookEdit tool call
    guard.py scan     scans files for committed secrets (used by scripts and CI)

For a tool call the guard reaches one of three outcomes:

    deny    the action is never performed by an agent (force push, production
            deployment, reading a secret file, ...)
    ask     the action needs explicit human approval at the moment of action
            (merge, protected-branch change, migration, new dependency, ...)
    none    the guard has no opinion and Claude Code's normal permission
            rules decide

The policy this implements is written down in docs/engineering/security.md.
Change the two together, in a pull request a human approves.

This is a guardrail, not a sandbox. It reads command text; it cannot see what
a program does once it runs. Branch protection on the Git host and a restricted
execution environment are the real boundaries.

Standard library only. Runs on Python 3.8 and later.
"""

import json
import os
import re
import shlex
import subprocess
import sys

NONE, ASK, DENY = 0, 1, 2

# Branches agents may not commit to, push to, or merge into without approval.
PROTECTED_BRANCH = re.compile(r"^(main|master|release/.+)$")

# A production marker anywhere in a deployment or database command.
PRODUCTION = re.compile(
    r"(?<![A-Za-z0-9])(?<!non-)(?<!non_)(?<!pre-)(?<!pre_)prod(uction)?(?![A-Za-z])",
    re.IGNORECASE,
)

MAX_DEPTH = 6
SUBSTITUTION = "__SUBSTITUTION__"

SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
KEYWORDS = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!", "{", "}", "time"}
# Wrappers that run another command: name -> options of theirs that take a value.
WRAPPERS = {
    "sudo": {"-u", "-g", "-h", "-p", "-C", "-D", "-R", "-T", "-U"},
    "doas": {"-u", "-C"},
    "env": {"-u", "-C", "-S"},
    "command": set(),
    "builtin": set(),
    "exec": {"-a"},
    "nohup": set(),
    "nice": {"-n"},
    "ionice": {"-c", "-n", "-p"},
    "stdbuf": {"-i", "-o", "-e"},
    "timeout": {"-s", "-k"},
    "xargs": {"-I", "-n", "-P", "-L", "-d", "-E", "-s", "-a"},
    "watch": {"-n", "-d"},
}

DEPLOY_TOOLS = {
    "kubectl", "helm", "helmfile", "kustomize", "terraform", "tofu", "terragrunt", "pulumi",
    "ansible", "ansible-playbook", "flyctl", "fly", "heroku", "vercel", "netlify", "serverless",
    "sls", "cdk", "sam", "aws", "gcloud", "az", "doctl", "eksctl", "argocd", "flux", "skaffold",
    "nomad", "vault", "consul", "goreleaser", "ko", "ssh", "scp", "sftp", "rsync",
}
# Subcommands of deployment tools that only touch local files.
DEPLOY_LOCAL = {
    "terraform": {"fmt", "validate", "version"},
    "tofu": {"fmt", "validate", "version"},
    "helm": {"lint", "template", "version"},
    "kustomize": {"build", "version"},
    "goreleaser": {"check", "healthcheck"},
}
DB_TOOLS = {
    "psql", "mysql", "mariadb", "mongosh", "mongo", "redis-cli", "sqlcmd", "cockroach",
    "clickhouse-client", "pg_dump", "pg_dumpall", "pg_restore", "mysqldump", "dropdb", "createdb",
    "migrate", "goose", "atlas", "dbmate", "tern", "sql-migrate", "flyway", "liquibase",
}
DESTRUCTIVE_SQL = re.compile(
    r"\b(drop\s+(table|database|schema|index|column)|truncate(\s+table)?\s+\w|delete\s+from|"
    r"alter\s+table\s+\S+\s+drop)\b",
    re.IGNORECASE,
)
PACKAGE_MANAGERS = {"apt", "apt-get", "dnf", "yum", "apk", "brew", "snap", "pip", "pip3", "pipx", "npm", "pnpm", "yarn"}
FILE_READERS = {
    "cat", "less", "more", "head", "tail", "bat", "nl", "tac", "od", "xxd", "hexdump", "strings",
    "base64", "cp", "mv", "scp", "rsync", "source", ".", "vim", "vi", "nano", "jq", "yq", "openssl",
    "tar", "zip", "gzip", "gpg", "diff", "cmp", "sort", "uniq", "cut", "tee", "dd", "ln", "curl", "wget",
    "grep", "egrep", "fgrep", "rg", "ag", "ack", "awk", "sed", "python", "python3", "perl", "ruby", "node",
}
PATTERN_FIRST = {"grep", "egrep", "fgrep", "rg", "ag", "ack", "awk", "sed"}
FILE_WRITERS = {"tee", "cp", "mv", "rm", "chmod", "chown", "truncate", "ln", "install", "dd", "rsync", "patch", "touch"}

# Paths whose change alters what agents may do or what automation runs.
SENSITIVE_PATH = re.compile(
    r"(^|/)(\.claude/|\.github/|\.mcp\.json$|\.git/(hooks|config)|CODEOWNERS$)"
)

HIGH_CONFIDENCE_SECRETS = [
    ("private key", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
    ("AWS access key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Stripe live key", re.compile(r"\b[sr]k_live_[0-9A-Za-z]{20,}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("credentials in a URL", re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@'\"]+:[^/\s:@'\"${}<>]{6,}@[^/\s'\"]+")),
]
GENERIC_SECRET = re.compile(
    r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?key|auth[_-]?token|private[_-]?key)\w*"
    r"[\"']?\s*(?::=|[:=])\s*[\"'`]([^\"'`\s]{12,})[\"'`]"
)
PLACEHOLDER = re.compile(
    r"(?i)(example|changeme|change-me|placeholder|replace|redacted|dummy|fake|test|sample|your[_-]|xxx|\*\*\*|<|\$\{|\{\{|%s)"
)
APPROVAL_MARK = re.compile(
    r"(?im)(\[[xX]\]\s*(plan|merge|deployment) approved|\[[xX]\]\s*accepted|^\s*(approved|accepted)\s*$)"
)


# --------------------------------------------------------------------------
# Shared helpers
# --------------------------------------------------------------------------

class Verdict:
    """Collects findings and keeps the most restrictive one."""

    def __init__(self):
        self.level = NONE
        self.reasons = []

    def add(self, level, reason):
        if level > self.level:
            self.level = level
            self.reasons = [reason]
        elif level == self.level and level != NONE and reason not in self.reasons:
            self.reasons.append(reason)

    def deny(self, reason):
        self.add(DENY, reason)

    def ask(self, reason):
        self.add(ASK, reason)


def is_secret_path(path):
    """Report whether path names a file that conventionally holds credentials."""
    path = path.strip("\"'").rstrip("/")
    name = os.path.basename(path)
    if name in (".env.example", ".env.template", ".env.sample", ".env.dist"):
        return False
    if name == ".env" or name.startswith(".env."):
        return True
    if name.endswith((".pem", ".key", ".p12", ".pfx", ".jks", ".keystore")):
        return True
    if name in ("id_rsa", "id_dsa", "id_ecdsa", "id_ed25519", ".netrc", ".git-credentials", ".pgpass"):
        return True
    parts = path.split("/")
    return any(p in ("secrets", ".private", ".ssh", ".aws", ".gnupg") for p in parts[:-1])


def current_branch(cwd):
    try:
        out = subprocess.run(
            ["git", "symbolic-ref", "--short", "-q", "HEAD"],
            cwd=cwd or None, capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    branch = out.stdout.strip()
    return branch or None


def is_protected(branch):
    return bool(branch) and bool(PROTECTED_BRANCH.match(branch))


def has_short(args, letter):
    """True if a short-option cluster such as -fd contains letter."""
    pattern = re.compile(r"-[A-Za-z]*%s[A-Za-z]*" % re.escape(letter))
    return any(pattern.fullmatch(a) for a in args)


def has_any(args, *names):
    return any(a == n or a.startswith(n + "=") for a in args for n in names)


# --------------------------------------------------------------------------
# Shell command splitting
# --------------------------------------------------------------------------

HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
SHELL_HEREDOC = re.compile(r"(^|[\s;&|(])(ba|z|da|k)?sh\b[^|;&]*<<")


def strip_heredocs(script):
    """Remove here-document bodies, which are data, not commands.

    A body fed to a shell interpreter is a script, so it is returned separately
    for analysis.
    """
    lines = script.split("\n")
    kept, nested = [], []
    i = 0
    while i < len(lines):
        line = lines[i]
        kept.append(line)
        matches = list(HEREDOC.finditer(line))
        i += 1
        for m in matches:
            terminator = m.group(2)
            body = []
            while i < len(lines) and lines[i].strip() != terminator:
                body.append(lines[i])
                i += 1
            i += 1  # the terminator line
            if SHELL_HEREDOC.search(line):
                nested.append("\n".join(body))
    return "\n".join(kept), nested


def _closing_paren(text, start):
    """Index of the parenthesis closing the one at text[start]."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                return i
    return len(text)


def split_commands(script, depth=0):
    """Split a shell script into simple command strings.

    Commands nested in $(...), `...`, and <(...) are returned as their own
    entries, and replaced by a placeholder in the command that contains them.
    """
    if depth > MAX_DEPTH:
        return [script]
    script, nested = strip_heredocs(script)
    out = []
    for body in nested:
        out.extend(split_commands(body, depth + 1))

    cur = []
    quote = None
    i, n = 0, len(script)

    def flush():
        text = "".join(cur).strip()
        del cur[:]
        if text:
            out.append(text)

    while i < n:
        c = script[i]
        if quote == "'":
            cur.append(c)
            if c == "'":
                quote = None
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            cur.append(script[i:i + 2])
            i += 2
            continue
        if c == "`":
            j = script.find("`", i + 1)
            j = n if j == -1 else j
            out.extend(split_commands(script[i + 1:j], depth + 1))
            cur.append(SUBSTITUTION)
            i = j + 1
            continue
        if c in "$<>" and i + 1 < n and script[i + 1] == "(" and (c == "$" or quote is None):
            j = _closing_paren(script, i + 1)
            out.extend(split_commands(script[i + 2:j], depth + 1))
            cur.append(SUBSTITUTION)
            i = j + 1
            continue
        if quote == '"':
            cur.append(c)
            if c == '"':
                quote = None
            i += 1
            continue
        if c in "'\"":
            quote = c
            cur.append(c)
            i += 1
            continue
        if c == "&":
            prev = script[i - 1] if i else ""
            nxt = script[i + 1] if i + 1 < n else ""
            if prev in "<>" or nxt == ">":  # a redirection such as 2>&1 or &>file
                cur.append(c)
                i += 1
                continue
        if c in ";\n&|()":
            flush()
            i += 1
            continue
        cur.append(c)
        i += 1
    flush()
    return out


def tokenize(command):
    try:
        return shlex.split(command, posix=True)
    except ValueError:
        return command.split()


def normalize(tokens):
    """Strip keywords, assignments, and wrappers from the front of a command.

    Returns (argv, assignments, wrappers_seen).
    """
    assignments, wrappers = [], []
    tokens = list(tokens)
    while tokens:
        head = tokens[0]
        if head in KEYWORDS:
            tokens.pop(0)
            continue
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", head):
            assignments.append(tokens.pop(0))
            continue
        name = os.path.basename(head)
        if name in WRAPPERS:
            wrappers.append(name)
            takes_value = WRAPPERS[name]
            tokens.pop(0)
            while tokens and tokens[0].startswith("-") and tokens[0] != "-":
                opt = tokens.pop(0)
                if opt in takes_value and tokens:
                    tokens.pop(0)
            if name == "timeout" and tokens:
                tokens.pop(0)  # the duration
            continue
        break
    if tokens:
        tokens[0] = os.path.basename(tokens[0])
    return tokens, assignments, wrappers


# --------------------------------------------------------------------------
# Bash rules
# --------------------------------------------------------------------------

def git_parse(argv):
    """Return (subcommand, args, directory given with -C)."""
    i, cdir = 1, None
    while i < len(argv):
        a = argv[i]
        if a == "-C" and i + 1 < len(argv):
            cdir = argv[i + 1]
            i += 2
            continue
        if a in ("-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env") and i + 1 < len(argv):
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        return a, argv[i + 1:], cdir
    return None, [], cdir


def positionals(args, value_options=()):
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if a in value_options:
            skip = True
            continue
        if a.startswith("-"):
            continue
        out.append(a)
    return out


def check_git(argv, cwd, v):
    sub, args, cdir = git_parse(argv)
    if sub is None:
        return
    if cdir:
        cwd = os.path.join(cwd or "", cdir)

    if has_any(args, "--no-verify") and sub in ("commit", "push", "merge", "am", "rebase", "cherry-pick"):
        v.deny("`git %s --no-verify` skips verification hooks." % sub)

    if sub == "push":
        refs = positionals(args, ("--repo", "-o", "--push-option", "--receive-pack", "--exec"))[1:]
        forced = (
            has_any(args, "--force", "--mirror", "--force-with-lease", "--force-if-includes")
            or has_short(args, "f")
            or any(r.startswith("+") for r in refs)
        )
        if forced:
            v.deny("Force pushes are not allowed. Add a new commit instead of rewriting published history.")
            return
        deleting = has_any(args, "--delete") or has_short(args, "d") or any(r.startswith(":") for r in refs)
        targets = []
        for r in refs:
            dst = r.split(":", 1)[1] if ":" in r else r
            if dst == "HEAD":
                dst = current_branch(cwd) or ""
            targets.append(dst[len("refs/heads/"):] if dst.startswith("refs/heads/") else dst)
        if not refs:
            targets.append(current_branch(cwd) or "")
        protected = [t for t in targets if is_protected(t)]
        if protected and deleting:
            v.deny("Deleting the protected branch `%s` is not allowed." % protected[0])
        elif protected:
            v.ask("This pushes directly to the protected branch `%s`. Protected branches change through a human-approved pull request." % protected[0])
        elif deleting:
            v.ask("This deletes a remote branch or tag, which cannot be undone from here.")
        if has_any(args, "--tags", "--follow-tags") or any(t.startswith("refs/tags/") or re.match(r"^v\d", t) for t in targets):
            v.ask("Pushing a tag publishes a release. Tagging and publishing are human actions.")
        return

    if sub in ("commit", "cherry-pick", "revert", "am") and is_protected(current_branch(cwd)):
        v.ask("This commits directly on the protected branch `%s`. Work on a task branch." % current_branch(cwd))
    if sub == "commit" and has_any(args, "--amend"):
        v.ask("`git commit --amend` rewrites the previous commit. Do not rewrite history that may be shared without approval.")

    if sub == "merge" and not has_any(args, "--abort", "--quit", "--continue"):
        v.ask("Merges need explicit human approval.")
    if sub == "pull" and not has_any(args, "--ff-only"):
        v.ask("`git pull` can create a merge or a rebase. Use `git pull --ff-only`, or get approval for the merge.")
    if sub == "rebase" and not has_any(args, "--abort", "--quit", "--continue", "--skip", "--show-current-patch"):
        v.ask("`git rebase` rewrites history. It needs approval, and must never be used on shared history.")

    if sub == "reset" and has_any(args, "--hard"):
        v.deny("`git reset --hard` discards work. Recover with a new commit or a new branch instead.")
    if sub == "clean" and (has_short(args, "f") or has_any(args, "--force")) and not (has_short(args, "n") or has_any(args, "--dry-run")):
        v.deny("`git clean -f` deletes untracked files permanently. Inspect with `git clean -n` and ask the human.")
    if sub in ("filter-branch", "filter-repo"):
        v.deny("History rewriting with `git %s` is not allowed." % sub)
    if sub == "reflog" and args[:1] in (["expire"], ["delete"]):
        v.deny("Deleting reflog entries removes the way back from mistakes.")
    if sub == "gc" and has_any(args, "--prune"):
        v.deny("`git gc --prune` deletes unreachable objects permanently.")
    if sub == "update-ref":
        if has_short(args, "d") or has_any(args, "--delete"):
            v.deny("`git update-ref -d` deletes a reference directly.")
        else:
            v.ask("`git update-ref` moves a reference directly, bypassing normal history.")

    if sub == "checkout" and ("--" in args or "." in args or has_short(args, "f") or has_any(args, "--force") or has_short(args, "B")):
        v.ask("This `git checkout` form discards uncommitted changes or resets a branch.")
    if sub == "restore" and not ((has_any(args, "--staged") or has_short(args, "S")) and not (has_any(args, "--worktree") or has_short(args, "W"))):
        v.ask("`git restore` discards uncommitted changes in the working tree.")
    if sub == "switch" and (has_short(args, "C") or has_short(args, "f") or has_any(args, "--force", "--force-create", "--discard-changes")):
        v.ask("This `git switch` form discards changes or resets a branch.")
    if sub == "branch":
        names = positionals(args)
        deleting = has_short(args, "D") or has_short(args, "d") or has_any(args, "--delete")
        if deleting and any(is_protected(nm) for nm in names):
            v.deny("Deleting a protected branch is not allowed.")
        elif has_short(args, "D") or has_short(args, "M") or has_short(args, "f") or has_any(args, "--force"):
            v.ask("This forces a branch deletion, rename, or move and can lose commits.")
    if sub == "tag":
        names = positionals(args, ("-m", "-F", "--message", "--file", "-u", "--local-user", "--sort", "--format", "--contains", "--points-at", "--merged", "--no-merged", "-n"))
        listing = not names or has_short(args, "l") or has_short(args, "v") or has_any(args, "--list", "--verify", "--contains", "--points-at")
        if has_short(args, "f") or has_any(args, "--force"):
            v.deny("Moving an existing tag is not allowed. Published tags are permanent.")
        elif has_short(args, "d") or has_any(args, "--delete"):
            v.ask("Deleting a tag needs approval. A published tag must never be deleted.")
        elif not listing:
            v.ask("Creating a version tag is a release action and is done by a human.")
    if sub == "stash" and args[:1] in (["drop"], ["clear"]):
        v.ask("This permanently discards stashed work.")
    if sub == "worktree" and args[:1] == ["remove"] and (has_short(args, "f") or has_any(args, "--force")):
        v.ask("Forcing a worktree removal discards its uncommitted changes. Inspect it first.")
    if sub == "config" and (has_any(args, "--global", "--system") or any("hookspath" in a.lower() for a in args)):
        v.ask("This changes Git configuration outside the repository, or the hooks path.")
    if sub == "remote" and args[:1] in (["add"], ["set-url"], ["remove"], ["rm"], ["rename"]):
        v.ask("This changes where the repository pushes to and fetches from.")
    if sub == "add" and any(is_secret_path(a) for a in positionals(args)):
        v.deny("This would stage a file that conventionally holds credentials.")


def check_gh(argv, v):
    args = argv[1:]
    words = positionals(args, ("-R", "--repo"))
    pair = words[:2]
    if pair == ["pr", "merge"]:
        v.ask("Merging a pull request needs explicit human approval.")
    elif pair == ["pr", "review"] and has_any(args, "--approve", "-a"):
        v.ask("Approving a pull request is a human decision.")
    elif pair[:1] == ["release"] and pair[1:] not in (["list"], ["view"], ["download"]):
        v.ask("Publishing or changing a release is a human action.")
    elif pair[:1] == ["workflow"] and pair[1:] in (["run"], ["enable"], ["disable"]):
        v.ask("Triggering or toggling a workflow can deploy or publish. It needs approval.")
    elif pair[:1] == ["repo"] and pair[1:] in (["delete"], ["edit"], ["rename"], ["archive"], ["unarchive"], ["create"], ["sync"]):
        v.ask("This changes repository settings or existence.")
    elif pair[:1] in (["secret"], ["variable"]) and pair[1:] in (["set"], ["delete"], ["remove"]):
        v.ask("Credential and configuration changes need approval.")
    elif pair[:1] == ["ruleset"] or pair[:1] == ["auth"] and pair[1:] != ["status"]:
        v.ask("This touches authentication or branch protection.")
    elif pair[:1] == ["api"]:
        method = ""
        for i, a in enumerate(args):
            if a in ("-X", "--method") and i + 1 < len(args):
                method = args[i + 1].upper()
            elif a.startswith("--method="):
                method = a.split("=", 1)[1].upper()
            elif a.startswith("-X") and len(a) > 2:
                method = a[2:].upper()
        has_body = has_any(args, "-f", "-F", "--field", "--raw-field", "--input")
        if method not in ("", "GET") or (has_body and method != "GET"):
            v.ask("This GitHub API call changes state on GitHub. Merges, approvals, releases, and settings changes are human actions.")


def check_go(argv, v):
    args = argv[1:]
    sub = args[0] if args else ""
    rest = args[1:]
    if sub == "env" and (has_short(rest, "w") or has_short(rest, "u")):
        v.deny("`go env -w` changes the Go configuration for every build on this machine.")
    if sub == "get":
        v.ask("`go get` adds or changes a dependency. New dependencies need human approval first (see go-dependency-management).")
    if sub == "install" and any("@" in a for a in rest):
        v.ask("`go install pkg@version` downloads and builds external code. Tool dependencies need approval.")
    if sub == "run" and any("@" in a and not a.startswith("-") for a in rest[:2]):
        v.ask("`go run pkg@version` downloads and runs external code.")
    if sub == "mod":
        modsub = rest[0] if rest else ""
        if modsub == "init":
            v.ask("Creating `go.mod` is a separately approved step.")
        elif modsub == "vendor":
            v.ask("Vendoring is an architecture decision and needs an ADR.")
        elif modsub == "edit" and not has_any(rest, "-json", "-print", "-fmt"):
            v.ask("`go mod edit` changes the module definition. Module changes need approval.")
    if sub == "work" and rest[:1] in (["init"], ["use"], ["edit"]):
        v.ask("Changing the Go workspace changes what every build resolves.")
    if any(a.startswith(("-exec", "-toolexec", "-vettool")) for a in rest):
        v.ask("This flag makes the Go tool run another program.")


def check_rm(argv, v):
    args = argv[1:]
    recursive = has_short(args, "r") or has_short(args, "R") or has_any(args, "--recursive")
    if not recursive:
        return
    for target in positionals(args):
        t = target.rstrip("/")
        if t in ("", "~", "$HOME", "${HOME}", ".", "..", "*", "/*", "~/*") or t == ".git" or t.endswith("/.git"):
            v.deny("Recursive removal of `%s` is not allowed." % target)
            return
    v.ask("Recursive deletion is destructive. Confirm the exact target with the human.")


def check_command(argv, assignments, wrappers, raw, cwd, v):
    if any(w in ("sudo", "doas") for w in wrappers):
        v.ask("Running a command as another user needs approval.")
    for a in assignments:
        name, _, value = a.partition("=")
        if (name == "GOSUMDB" and value.strip("\"'") == "off") or name in ("GONOSUMDB", "GOINSECURE", "GONOSUMCHECK"):
            v.deny("`%s` weakens Go module verification." % name)
        if name == "GOFLAGS" and "-mod=mod" in value:
            v.deny("`GOFLAGS=-mod=mod` lets a build rewrite go.mod.")
    if not argv:
        return
    cmd, args = argv[0], argv[1:]

    if cmd == "export":
        for a in args:
            name, _, value = a.partition("=")
            if (name == "GOSUMDB" and value.strip("\"'") == "off") or name in ("GONOSUMDB", "GOINSECURE"):
                v.deny("`%s` weakens Go module verification." % name)
        return
    if cmd == "git":
        check_git(argv, cwd, v)
    elif cmd == "gh":
        check_gh(argv, v)
    elif cmd == "go":
        check_go(argv, v)
    elif cmd == "rm":
        check_rm(argv, v)
    elif cmd == "claude":
        if has_any(args, "--dangerously-skip-permissions", "--allow-dangerously-skip-permissions") or "bypassPermissions" in " ".join(args):
            v.deny("Running Claude Code with permission checks bypassed is not allowed in this repository.")
    elif cmd in ("su",):
        v.ask("Running a command as another user needs approval.")
    elif cmd == "find" and (has_any(args, "-delete") or ("-exec" in args and "rm" in args) or ("-execdir" in args and "rm" in args)):
        v.ask("`find` with deletion is destructive. Confirm the exact target with the human.")
    elif cmd in ("shred", "wipefs", "fdisk", "parted") or cmd.startswith("mkfs"):
        v.ask("`%s` destroys data." % cmd)
    elif cmd == "dd" and any(a.startswith("of=") for a in args):
        if any(a.startswith("of=/dev/") for a in args):
            v.deny("Writing to a device with `dd` is not allowed.")
        else:
            v.ask("`dd` overwrites its output file.")
    elif cmd in ("chmod", "chown") and (has_short(args, "R") or has_any(args, "--recursive")):
        v.ask("A recursive permission or ownership change is hard to undo.")
    elif cmd == "docker" or cmd == "podman":
        words = positionals(args)
        if words[:1] in (["push"], ["login"], ["logout"]) or "prune" in words[:3]:
            v.ask("This `%s` command publishes an image, changes credentials, or deletes data." % cmd)
    elif cmd in PACKAGE_MANAGERS:
        words = positionals(args)
        if any(w in ("install", "add", "remove", "uninstall", "purge", "upgrade", "i") for w in words[:2]):
            v.ask("Installing or removing system or language packages needs approval.")

    if cmd in DEPLOY_TOOLS:
        words = positionals(args)
        local_only = (
            (words[:1] and words[0] in DEPLOY_LOCAL.get(cmd, set()))
            or has_any(args, "--help", "-h", "--version")
            or (cmd == "rsync" and not any(":" in w for w in words))
        )
        if local_only:
            pass
        elif PRODUCTION.search(raw):
            v.deny("Agents never deploy to or operate on production. A human runs this through the organization's approved process.")
        else:
            v.ask("`%s` reaches shared infrastructure. Deployment and infrastructure changes need explicit human approval for this action." % cmd)
    if cmd in DB_TOOLS:
        if has_any(args, "--help", "--version") or args == ["version"]:
            pass
        elif PRODUCTION.search(raw):
            v.deny("Agents never connect to or migrate a production database. A human runs this after approval.")
        elif DESTRUCTIVE_SQL.search(raw) or cmd == "dropdb":
            v.ask("This runs destructive SQL. Dropping, truncating, or deleting data needs explicit human approval.")
        else:
            v.ask("`%s` connects to or migrates a database. Confirm it targets a disposable local or test database." % cmd)

    # Reading credential files through the shell.
    if cmd in FILE_READERS:
        candidates = positionals(args)
        if cmd in PATTERN_FIRST and not has_any(args, "-e", "-f", "--regexp", "--file"):
            candidates = candidates[1:]
        for a in list(candidates) + [x.split("=", 1)[1] for x in args if x.startswith("-") and "=" in x]:
            a = a.lstrip("@<")
            if is_secret_path(a):
                v.deny("`%s` names a file that conventionally holds credentials. Agents do not read secret files." % a)
                break

    # Changing agent configuration or automation through the shell.
    writer = cmd in FILE_WRITERS or (cmd in ("sed", "perl") and has_short(args, "i")) or (cmd == "git" and git_parse(argv)[0] in ("rm", "mv"))
    if writer and any(SENSITIVE_PATH.search(a) for a in args):
        v.ask("This changes agent configuration or automation (`.claude/`, `.github/`, Git hooks). Sensitive infrastructure changes need approval.")


PIPE_TO_SHELL = re.compile(r"\b(curl|wget)\b[^|;&\n]*\|\s*(sudo\s+)?(ba|z|da|k)?sh\b")
SHELL_FROM_NET = re.compile(r"\b(ba|z|da|k)?sh\s+<\(\s*(curl|wget)\b")
REDIRECT_SENSITIVE = re.compile(r">>?\s*[\"']?[^\s\"';|&]*(\.claude/|\.github/|\.mcp\.json|\.git/(hooks|config))")


def analyze(script, cwd, v, depth=0):
    if depth > MAX_DEPTH:
        return
    for command in split_commands(script):
        argv, assignments, wrappers = normalize(tokenize(command))
        if argv and argv[0] in SHELLS:
            for i, a in enumerate(argv[1:], start=1):
                if re.fullmatch(r"-[A-Za-z]*c[A-Za-z]*", a) and i + 1 < len(argv):
                    analyze(argv[i + 1], cwd, v, depth + 1)
                    break
        if argv and argv[0] == "eval":
            analyze(" ".join(argv[1:]), cwd, v, depth + 1)
        check_command(argv, assignments, wrappers, command, cwd, v)


def check_bash(payload):
    v = Verdict()
    command = (payload.get("tool_input") or {}).get("command")
    if not isinstance(command, str) or not command.strip():
        return v
    cwd = payload.get("cwd") or os.getcwd()
    if PIPE_TO_SHELL.search(command) or SHELL_FROM_NET.search(command):
        v.deny("Piping a download into a shell runs code nobody has inspected. Download it, read it, then ask the human.")
    if REDIRECT_SENSITIVE.search(command):
        v.ask("This writes to agent configuration or automation (`.claude/`, `.github/`, Git hooks). Sensitive infrastructure changes need approval.")
    analyze(command, cwd, v)
    return v


# --------------------------------------------------------------------------
# File rules
# --------------------------------------------------------------------------

INFRA_FILE = re.compile(
    r"(^|/)(Dockerfile[^/]*|docker-compose[^/]*\.ya?ml|compose\.ya?ml|[^/]+\.tf|[^/]+\.tfvars|Chart\.yaml)$"
    r"|(^|/)(deploy|deployment|deployments|k8s|kubernetes|helm|charts|terraform|infra|infrastructure)/"
)


def strings_in(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            for s in strings_in(item):
                yield s
    elif isinstance(value, list):
        for item in value:
            for s in strings_in(item):
                yield s


def find_secrets(text):
    """Return the kinds of high-confidence secret found in text."""
    return [kind for kind, pattern in HIGH_CONFIDENCE_SECRETS if pattern.search(text)]


def check_files(payload):
    v = Verdict()
    tool_input = payload.get("tool_input") or {}
    path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    if not isinstance(path, str) or not path:
        return v
    cwd = payload.get("cwd") or os.getcwd()
    root = os.environ.get("CLAUDE_PROJECT_DIR") or cwd
    absolute = os.path.normpath(os.path.join(cwd, path))
    rel = os.path.relpath(absolute, root).replace(os.sep, "/")
    inside = not rel.startswith("../") and rel != ".."

    if is_secret_path(rel) or is_secret_path(absolute):
        v.deny("`%s` conventionally holds credentials. Agents do not create or edit secret files." % rel)
    if inside and (rel == ".git" or rel.startswith(".git/")):
        v.deny("Editing Git internals directly is not allowed.")
    if inside and rel == "go.sum":
        v.deny("`go.sum` is maintained by the Go tool and is never edited by hand.")

    if inside:
        if rel.startswith(".claude/") or rel in (".mcp.json", "AGENTS.md", "CLAUDE.md"):
            v.ask("`%s` defines what agents may do. Changes to the engineering system need human approval." % rel)
        elif rel.startswith(".github/") or rel.endswith("CODEOWNERS"):
            v.ask("`%s` is CI or repository automation. Sensitive infrastructure changes need human approval." % rel)
        elif rel in ("go.mod", "go.work") or rel.endswith("/go.mod"):
            v.ask("`%s` defines the module and its dependencies. Module changes need human approval." % rel)
        elif rel == "LICENSE" or rel.startswith("LICENSE."):
            v.ask("Changing the license is a human decision.")
        elif INFRA_FILE.search(rel):
            v.ask("`%s` is deployment or infrastructure configuration. Sensitive infrastructure changes need human approval." % rel)

    written = "\n".join(s for key, val in tool_input.items() if key not in ("file_path", "notebook_path", "old_string") for s in strings_in(val))
    kinds = find_secrets(written)
    if kinds:
        v.deny("The content contains what looks like a %s. Secrets are never written to the repository; load them from the environment at run time." % kinds[0])
    else:
        for m in GENERIC_SECRET.finditer(written):
            if not PLACEHOLDER.search(m.group(2)):
                v.ask("The content assigns a literal value to `%s`. Confirm it is not a real credential." % m.group(1))
                break

    if inside and (rel.startswith("docs/plans/") or rel.startswith("docs/adr/")) and APPROVAL_MARK.search(written):
        v.ask("This records a human approval in `%s`. Approval is recorded only when the human has stated it in this conversation; never on an agent's own judgment." % rel)
    return v


# --------------------------------------------------------------------------
# Secret scan
# --------------------------------------------------------------------------

def scan(paths):
    if not paths:
        try:
            listed = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True)
        except (OSError, subprocess.SubprocessError) as err:
            print("guard scan: cannot list tracked files: %s" % err, file=sys.stderr)
            return 2
        paths = [p for p in listed.stdout.decode("utf-8", "replace").split("\0") if p]
    findings = 0
    for path in paths:
        if is_secret_path(path):
            print("%s: file name conventionally holds credentials" % path)
            findings += 1
            continue
        try:
            with open(path, "rb") as handle:
                data = handle.read(2 * 1024 * 1024)
        except OSError:
            continue
        if b"\0" in data[:8192]:
            continue
        for number, line in enumerate(data.decode("utf-8", "replace").splitlines(), start=1):
            for kind in find_secrets(line):
                print("%s:%d: %s" % (path, number, kind))  # never print the value
                findings += 1
    if findings:
        print("guard scan: %d possible secret(s) found" % findings, file=sys.stderr)
        return 1
    print("guard scan: no secrets found in %d file(s)" % len(paths))
    return 0


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def respond(v):
    if v.level == NONE:
        return
    if v.level == DENY:
        decision = "deny"
        text = "Blocked by repository policy. " + " ".join(v.reasons) + (
            " Do not retry this in another form or work around the guard. If it blocks legitimate work, stop and ask the human."
            " Policy: docs/engineering/security.md."
        )
    else:
        decision = "ask"
        text = "Human approval required. " + " ".join(v.reasons) + " Policy: docs/engineering/security.md."
    json.dump(
        {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": text}},
        sys.stdout,
    )
    sys.stdout.write("\n")


def main(argv):
    mode = argv[1] if len(argv) > 1 else ""
    if mode == "scan":
        return scan(argv[2:])
    if mode not in ("bash", "files"):
        print("usage: guard.py bash|files < hook-input.json | guard.py scan [path ...]", file=sys.stderr)
        return 2
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError("hook input is not a JSON object")
        respond(check_bash(payload) if mode == "bash" else check_files(payload))
    except Exception as err:  # fail closed: an unreadable request is not approved
        print("guard.py could not evaluate this tool call and blocked it: %s" % err, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
