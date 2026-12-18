"""Project choices and policy generation. Project commands are always treated as text."""

import json
from pathlib import Path
import re

SOURCE = Path(__file__).resolve().parent
MODELS = {
    "astra": ("OpenAI", "gpt-6.3-astra"),
    "sol": ("OpenAI", "gpt-6.2-sol"),
    "opus": ("Anthropic", "claude-opus-5-5[1m]"),
    "neon": ("Google", "gemini-4-neon"),
}
# key, label, default model, effort, default reviewer, review effort
ROUTES = (
    ("orchestrator", "Orchestration", "opus", "xhigh", None, None),
    ("architect", "Planning", "opus", "xhigh", None, None),
    ("frontend", "Frontend", "opus", "xhigh", "astra", "high"),
    ("high_stakes", "High-stakes backend", "astra", "high", "opus", "xhigh"),
    ("backend", "Routine backend", "astra", "high", "opus", "high"),
    ("mechanical", "Mechanical", "astra", "low", "opus", "high"),
)
ROLES = ("architect", "engineer", "reviewer")


def vendor(name):
    if name not in MODELS:
        raise ValueError(f"unknown model {name!r}. Choose from {', '.join(MODELS)}")
    return MODELS[name][0]


def ask(label):
    while True:
        value = input(f"{label}: ").strip()
        if value and "{{" not in value and "}}" not in value:
            return value
        print("Enter a value without template placeholders.")


def choose(label, default, author=None):
    choices = [name for name in MODELS if not author or vendor(name) != vendor(author)]
    if default not in choices:
        default = "astra" if "astra" in choices else "opus"
    while True:
        name = input(f"{label} ({'/'.join(choices)}) [{default}]: ").strip().lower() or default
        if name in choices:
            return name
        print("Choose a listed model. Reviewers must come from a different vendor.")


def wizard():
    workflow = {
        "high_stakes": ask("High-stakes backend area"),
        "tracker": ask("Issue tracker and access method"),
        "base_branch": "main",
    }
    gates = {"test": ask("Full test command")}
    integration = ask("Integration command (type none if there is no separate tier)")
    if integration.lower() != "none":
        gates["integration"] = integration
    gates["lint"] = ask("Lint command")
    print("Choose models by name. Press Enter to accept each default.")
    for name, (provider, model) in MODELS.items():
        print(f"  {name:6} {provider} {model}")
    models = {}
    for key, label, default, _, reviewer, _ in ROUTES:
        models[key] = choose(label, default)
        if reviewer:
            models[key + "_reviewer"] = choose(label + " reviewer", reviewer, models[key])
    lines = ["schema = 1"]
    for name, settings in (("workflow", workflow), ("gates", gates), ("models", models)):
        lines.extend(["", f"[{name}]"])
        lines.extend(f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in settings.items())
    return ("\n".join(lines) + "\n").encode()


def validate(config):
    if type(config.get("schema")) is not int or config["schema"] != 1:
        raise ValueError("expected configuration schema = 1")
    model_keys = {key for key, *_ in ROUTES}
    model_keys.update(key + "_reviewer" for key, _, _, _, reviewer, _ in ROUTES if reviewer)
    fields = {
        "workflow": {"high_stakes", "tracker", "base_branch"},
        "gates": {"test", "integration", "lint"},
        "models": model_keys,
    }
    unknown = config.keys() - fields.keys() - {"schema"}
    if unknown:
        raise ValueError(f"unknown settings: {sorted(unknown)}")
    for section, keys in fields.items():
        data = config.setdefault(section, {})
        if not isinstance(data, dict) or data.keys() - keys:
            raise ValueError(f"invalid settings in [{section}]. Expected {sorted(keys)}")
        for key, value in data.items():
            if (not isinstance(value, str) or not value.strip() or len(value.splitlines()) != 1
                    or "{{" in value or "}}" in value):
                raise ValueError(f"expected single-line text for {section}.{key}")
    workflow = config["workflow"]
    workflow.setdefault("base_branch", "main")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", workflow["base_branch"]):
        raise ValueError("invalid base_branch")
    for section, keys in (("workflow", ("high_stakes", "tracker")), ("gates", ("test", "lint"))):
        for key in keys:
            if key not in config[section]:
                raise ValueError(f"missing {section}.{key}")
    models = config["models"]
    for key, _, default, _, reviewer, _ in ROUTES:
        author = models.setdefault(key, default)
        vendor(author)
        if reviewer:
            review = models.setdefault(key + "_reviewer", reviewer)
            if vendor(review) == vendor(author):
                raise ValueError(f"{key} reviewer must use a different vendor")


def table(models):
    rows = []
    for key, label, _, effort, reviewer, review_effort in ROUTES:
        model = MODELS[models[key]][1]
        review = budget = "—"
        if reviewer:
            review = f"`{MODELS[models[key + '_reviewer']][1]}`"
            budget = f"`{review_effort}`"
        rows.append(f"| {label} | `{model}` | `{effort}` | {review} | {budget} |")
    return "\n".join(rows)


def render(config):
    workflow, gates, models = config["workflow"], config["gates"], config["models"]
    text = (SOURCE / "AGENTS.template.md").read_text(encoding="utf-8")
    start = text.index("| Orchestration |")
    end = text.index("\n\n", start)
    text = text[:start] + table(models) + text[end:]
    branch = workflow["base_branch"]
    text = text.replace("origin/main", "origin/" + branch).replace("`main`", f"`{branch}`")
    if "integration" not in gates:
        text = text.replace("- Integration: `{{INTEGRATION_CMD}}`\n", "")
    values = {"HIGH_STAKES_DOMAIN": workflow["high_stakes"], "TASK_TRACKER": workflow["tracker"]}
    values.update({name.upper() + "_CMD": command for name, command in gates.items()})
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    if "{{" in text:
        raise ValueError("unresolved placeholder in policy")
    folders = ["agent-roles"]
    if "opus" in models.values():
        folders.append(".claude/agents")
    files = {}
    for folder in folders:
        for role in ROLES:
            name = f"{folder}/{role}.md"
            files[name] = (SOURCE / "templates" / name).read_bytes()
    files["AGENTS.md"] = text.encode()
    return files
