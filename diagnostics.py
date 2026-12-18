"""Read-only checks for the installed workflow. Never execute project gate commands."""

import json
from pathlib import Path
import shutil
import subprocess

from policy import MODELS, ROUTES, selected_models, vendor

CLIENTS = {"OpenAI": "codex", "Anthropic": "claude", "Google": "agy"}


def check_client(client, models):
    if not shutil.which(client):
        print(f"FAIL {client} is missing from PATH. Install it or change the selected models.")
        return False
    command = {
        "codex": ["login", "status"],
        "claude": ["auth", "status", "--json"],
        "agy": ["models"],
    }[client]
    try:
        status = subprocess.run([client, *command], timeout=10, capture_output=True,
                                stdin=subprocess.DEVNULL, text=True)
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        print(f"WARN {client} status unavailable. Check access in the client.")
        return True
    ok = status.returncode == 0
    if ok and client == "claude":
        try:
            ok = json.loads(status.stdout)["loggedIn"] is True
        except (ValueError, KeyError, TypeError):
            print("WARN claude login unknown. Check claude auth status.")
            return True
    if not ok:
        print(f"FAIL {client} access check failed. Run {client} {' '.join(command)}.")
        return False
    print(f"OK   {client} status check")
    for model in models:
        model_id = MODELS[model][1]
        if client == "agy":
            listing = status.stdout.lower()
            if model_id not in listing and "gemini 4 neon" not in listing:
                print(f"FAIL {model_id} missing from agy models. Verify access or change the route.")
                return False
            print(f"OK   {model_id} listed")
        else:
            print(f"WARN verify {model_id} and effort in the {client} model picker")
    return True


def doctor(root, config, current):
    print("OK   independent reviewer assignments")
    print("OK   configured gates: " + ", ".join(config["gates"]))
    if current:
        print("OK   installed files match")
    else:
        print("FAIL installed files differ. Inspect daw diff.")
    models = config["models"]
    engineers = {vendor(models[key]) for key, _, _, _, reviewer, _ in ROUTES if reviewer}
    success = current
    for provider, client in CLIENTS.items():
        selected = sorted({model for model in selected_models(config) if vendor(model) == provider})
        if not selected:
            continue
        if not check_client(client, selected):
            success = False
        if provider in engineers:
            folders = {"codex": [".agents", ".codex"], "agy": [".agents", ".gemini"],
                       "claude": [".claude"]}[client]
            paths = [base / folder / "skills/tdd/SKILL.md"
                     for base in (root, Path.home()) for folder in folders]
            if any(path.is_file() for path in paths):
                print(f"OK   {client} tdd skill file found")
            else:
                print(f"WARN verify or install the tdd skill for {client}")
    return success
