"""Install generated policies without replacing an adopter's local edits."""

import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import tomllib

from diagnostics import doctor
from review import run_metrics, run_review
from policy import AXES, PROVIDERS, ROLES, render, route, selected_providers, table, validate, wizard

VERSION = "1.2.0"
CONFIG = ".dual-agent.toml"
LOCK = ".dual-agent.lock"
MANAGED = {"AGENTS.md"} | {
    f"{folder}/{role}.md" for folder in ("agent-roles", ".claude/agents") for role in ROLES
}


MANAGED.update(f"agent-workflow/{name}.md" for name in ("routing", "review", "merge"))
MANAGED.update(f"agent-workflow/providers/{name}.md" for name in PROVIDERS.values())


def read(root, name):
    path = root
    for part in Path(name).parts:
        path /= part
        if path.is_symlink():
            raise ValueError(f"refusing to follow symlink: {path}")
    return path.read_bytes() if path.exists() else None


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest(files):
    state = {"version": VERSION, "files": {name: digest(data) for name, data in files.items()}}
    return (json.dumps(state, indent=2, sort_keys=True) + "\n").encode()


def load_state(data):
    if data is None:
        return {}
    state = json.loads(data)
    if not isinstance(state, dict) or not isinstance(state.get("files"), dict):
        raise ValueError(f"invalid {LOCK}")
    version = state.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("invalid installed version")
    if tuple(map(int, version.split("."))) > tuple(map(int, VERSION.split("."))):
        raise ValueError("upgrade daw before updating a newer installation")
    if state["files"].keys() - MANAGED or "AGENTS.md" not in state["files"]:
        raise ValueError("unexpected or missing file in installation manifest")
    for checksum in state["files"].values():
        if not isinstance(checksum, str) or not re.fullmatch("[0-9a-f]{64}", checksum):
            raise ValueError("invalid checksum in installation manifest")
    return state["files"]


def write(path, content):
    if content is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
        tmp = Path(output.name)
        try:
            output.write(content)
            output.close()
            tmp.chmod(0o644)
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def apply_changes(root, changes):
    completed = []
    # Serialize updates. Recheck the preview before each replacement.
    guard = root / ".dual-agent.installing"
    guard.touch(exist_ok=False)
    try:
        for name, previous, desired in changes:
            if read(root, name) != previous:
                raise ValueError(f"{name} changed during setup. Retry the preview.")
            write(root / name, desired)
            completed.append((name, previous, desired))
    except BaseException:
        for name, previous, desired in reversed(completed):
            if read(root, name) == desired:
                write(root / name, previous)
        raise
    finally:
        guard.unlink()


def plan(root, files, installed, show_diff):
    changes = []
    conflicts = []
    for name, desired in files.items():
        current = read(root, name)
        if current == desired:
            continue
        if name in MANAGED and current is not None and installed.get(name) != digest(current):
            conflicts.append(name)
            action = "conflict"
        elif desired is None:
            action = "remove"
        elif current is None:
            action = "create"
        else:
            action = "update"
        print(f"{action:9} {name}")
        if show_diff:
            before = (current or b"").decode(errors="replace").splitlines(keepends=True)
            after = (desired or b"").decode().splitlines(keepends=True)
            sys.stdout.writelines(difflib.unified_diff(before, after, "a/" + name, "b/" + name))
        changes.append((name, current, desired))
    return changes, conflicts


def run(args):
    if args.command == "metrics":
        run_metrics(args)
        return 0
    if args.command in ("route", "verify"):
        root = Path.cwd()
    else:
        root = Path(args.target or ".").resolve(strict=True)
    if not root.is_dir():
        raise ValueError("choose the target project's worktree root")
    original = read(root, CONFIG)
    if original is None and (args.command != "init" or args.yes):
        raise ValueError(f"missing {CONFIG}. Run daw init interactively.")
    raw = wizard(args.legacy) if original is None else original
    config = tomllib.loads(raw.decode())
    validate(config)
    if args.command == "verify":
        run_review(args, config)
        return 0
    if args.command == "route":
        result = route(config, args.target or "", args.author, args.unavailable, not args.no_spec,
                       args.previous_reviewer, args.fixed_axis, args.orchestrator_polish)
        print(json.dumps(result, indent=2))
        return 0
    models = config["models"]
    if args.command == "init":
        print("| Work | Model | Effort | Reviewer | Review effort |")
        print(table(models))
    providers = selected_providers(config)
    if "claude" in providers:
        pointer = read(root, "CLAUDE.md")
        if pointer is not None and not re.search(rb"^@AGENTS\.md\s*$", pointer, re.MULTILINE):
            raise ValueError("conflict: CLAUDE.md needs a standalone @AGENTS.md import")
    if "antigravity" in providers and (root / "GEMINI.md").exists():
        print("review    GEMINI.md also applies in Antigravity")
    previous = read(root, LOCK)
    installed = load_state(previous)
    if previous is None and args.command == "update":
        raise ValueError("run daw init before update")
    files = render(config)
    lock = manifest(files)
    for name in sorted(installed.keys() - files.keys()):
        files[name] = None
    files[CONFIG] = raw
    files[LOCK] = lock
    print(f"Preview in {root}")
    changes, conflicts = plan(root, files, installed, args.command == "diff")
    if args.command == "doctor":
        return 0 if doctor(root, config, not changes) else 1
    if conflicts:
        raise ValueError("local edits conflict. Merge manually: " + ", ".join(conflicts))
    if not changes:
        print("All files match.")
        return 0
    if args.command == "diff":
        return 1
    if not args.yes and input("Apply these changes? [y/N] ").strip().lower() not in ("y", "yes"):
        print("No files written.")
        return 0
    if read(root, CONFIG) != original or read(root, LOCK) != previous:
        raise ValueError("configuration changed during setup. Retry the preview.")
    apply_changes(root, changes)
    print(f"Installed dual-agent-workflow {VERSION}.")
    doctor(root, config, True)
    return 0


def main(argv=None, *, legacy=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("command", choices=["init", "diff", "update", "doctor", "route", "verify", "metrics"])
    parser.add_argument("--head")
    parser.add_argument("--issue", type=int, action="append", default=[])
    parser.add_argument("--closed-issue", type=int, action="append", help="closed follow-up for metrics")
    parser.add_argument("--approved-sha")
    parser.add_argument("--github", action="store_true")
    parser.set_defaults(legacy=legacy)
    parser.add_argument("target", nargs="?", help="project directory, work type for route, or review file/directory")
    parser.add_argument("--previous-reviewer", help="last reviewer alias for a delta round")
    parser.add_argument("--fixed-axis", choices=AXES, action="append", default=[],
                        help="axis with a pending blocking fix to verify in a delta")
    parser.add_argument("--orchestrator-polish", action="store_true",
                        help="preview a sole orchestrator's comment delta reviewed by the Engineer vendor")
    parser.add_argument("--author", action="append", default=[])
    parser.add_argument("--unavailable", action="append", default=[])
    parser.add_argument("--no-spec", action="store_true")
    parser.add_argument("--yes", action="store_true", help="apply a saved configuration without prompting")
    try:
        sys.exit(run(parser.parse_args(argv)))
    except (EOFError, KeyboardInterrupt):
        sys.exit("Setup interrupted.")
    except (OSError, ValueError) as error:
        print(f"daw: {error}", file=sys.stderr)
        sys.exit(1 if legacy else 2)
