"""Project choices and policy generation. Project commands are always treated as text."""

import json
from pathlib import Path
import re
import sys

from limits import policy_table, settings, wizard_review

SOURCE = Path(__file__).resolve().parent
MODELS = {
    "astra": ("OpenAI", "gpt-6.3-astra"),
    "opus": ("Anthropic", "claude-opus-5-6"),
    "sonnet": ("Anthropic", "claude-sonnet-5-6"),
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


def wizard(legacy=False):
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
    if not legacy:
        workflow["base_branch"] = input("Base branch [main]: ").strip() or "main"
        workflow["profile"] = input("Profile (lightweight/standard/strict) [standard]: ").strip() or "standard"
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
    if not legacy:
        lines.extend(["", "[fallbacks]"])
        for key, label, _, _, reviewer, _ in ROUTES:
            if reviewer:
                value = input(f"{label} fallback reviewers in order (comma-separated, Enter for none): ")
                if value.strip():
                    choices = [name.strip().lower() for name in value.split(",")]
                    for choice in choices:
                        vendor(choice)
                    lines.append(f"{key} = " + json.dumps(choices))
        lines.extend(wizard_review(workflow["profile"]))
    return ("\n".join(lines) + "\n").encode()


def validate(config):
    if type(config.get("schema")) is not int or config["schema"] != 1:
        raise ValueError("expected configuration schema = 1")
    model_keys = {key for key, *_ in ROUTES}
    model_keys.update(key + "_reviewer" for key, _, _, _, reviewer, _ in ROUTES if reviewer)
    fields = {
        "workflow": {"high_stakes", "tracker", "base_branch", "profile"},
        "gates": {"test", "integration", "lint"},
        "models": model_keys,
    }
    unknown = config.keys() - fields.keys() - {"schema", "fallbacks", "review"}
    if unknown:
        raise ValueError(f"unknown settings: {sorted(unknown)}")
    for section, keys in fields.items():
        data = config.setdefault(section, {})
        if not isinstance(data, dict) or data.keys() - keys:
            raise ValueError(f"invalid settings in [{section}]. Expected {sorted(keys)}")
        for key, value in data.items():
            if (not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value
                    or "{{" in value or "}}" in value):
                raise ValueError(f"expected single-line text for {section}.{key}")
    workflow = config["workflow"]
    workflow.setdefault("base_branch", "main")
    if workflow.setdefault("profile", "standard") not in PROFILES:
        raise ValueError("unknown workflow profile")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", workflow["base_branch"]):
        raise ValueError("invalid base_branch")
    for section, keys in (("workflow", ("high_stakes", "tracker")), ("gates", ("test", "lint"))):
        for key in keys:
            if key not in config[section]:
                raise ValueError(f"missing {section}.{key}")
    settings(config, "backend")
    settings(config, "high_stakes")
    models = config["models"]
    original = models.copy()
    for key, name in original.items():
        if name == "sol":
            models[key] = "astra"
    migrated = models != original
    for key, _, default, _, reviewer, _ in ROUTES:
        author = models.setdefault(key, default)
        vendor(author)
        if reviewer:
            review = models.setdefault(key + "_reviewer", reviewer)
            if vendor(review) == vendor(author):
                raise ValueError(f"{key} reviewer must use a different vendor")

    fallbacks = config.setdefault("fallbacks", {})
    if not isinstance(fallbacks, dict):
        raise ValueError("expected [fallbacks] table")
    for key, choices in fallbacks.items():
        if key + "_reviewer" not in models or not isinstance(choices, list):
            raise ValueError(f"invalid reviewer list for {key}")
        primary = models[key + "_reviewer"]
        seen = {original.get(key + "_reviewer", primary)}
        normalized = []
        for choice in choices:
            if not isinstance(choice, str):
                raise ValueError(f"invalid reviewer list for {key}")
            if choice in seen:
                raise ValueError(f"duplicate reviewer for {key}")
            seen.add(choice)
            if choice == "sol":
                choice = "astra"
                migrated = True
            if vendor(choice) == vendor(models[key]):
                raise ValueError(f"{key} fallback must use a different vendor")
            # Two different legacy choices can now select the same reviewer.
            if choice != primary and choice not in normalized:
                normalized.append(choice)
        fallbacks[key] = normalized
    if migrated:
        print("WARN legacy sol settings use astra. Update model and fallback names in .dual-agent.toml.",
              file=sys.stderr)


PROFILES = {
    "lightweight": "Use correctness for ordinary work. The Architect is optional for ordinary work.",
    "standard": "Use correctness and spec for ordinary work with a spec or issue, otherwise correctness.",
    "strict": "Use all three axes and human approval on the final SHA for every change. Plan all features.",
}
PROVIDERS = {"Anthropic": "claude", "OpenAI": "codex", "Google": "antigravity"}
AXES = ["correctness", "spec", "standards"]


def selected_models(config):
    names = set(config["models"].values())
    for choices in config["fallbacks"].values():
        names.update(choices)
    return names


def selected_providers(config):
    return {PROVIDERS[vendor(name)] for name in selected_models(config)}


def claude_role_models(config):
    """Pin a role with one Claude model. Mixed roles need an explicit model at dispatch."""
    models = config["models"]
    assignments = {"architect": {models["architect"]}, "engineer": set(), "reviewer": set()}
    for key, _, _, _, reviewer, _ in ROUTES:
        if reviewer:
            assignments["engineer"].add(models[key])
            assignments["reviewer"].add(models[key + "_reviewer"])
            assignments["reviewer"].update(config["fallbacks"].get(key, []))
            # Ordinary orchestrator comment edits reverse the Engineer and Reviewer roles.
            if (key != "high_stakes" and config["workflow"]["profile"] != "strict"
                    and vendor(models["orchestrator"]) != vendor(models[key])):
                assignments["reviewer"].add(models[key])
    result = {}
    for role, names in assignments.items():
        ids = [MODELS[name][1] for name in names if vendor(name) == "Anthropic"]
        result[f"CLAUDE_{role.upper()}_MODEL"] = ids[0] if len(ids) == 1 else "inherit"
    return result


def route(config, work, authors=(), unavailable=(), has_spec=True, previous_reviewer=None,
          fixed_axes=(), orchestrator_polish=False):
    models = config["models"]
    if work + "_reviewer" not in models:
        raise ValueError(f"unknown work type: {work}")
    for name in unavailable:
        vendor(name)
    if orchestrator_polish:
        if (not previous_reviewer or authors or fixed_axes or work == "high_stakes"
                or config["workflow"]["profile"] == "strict"):
            raise ValueError("orchestrator polish requires an ordinary delta without coauthors or blocking fixes")
        authors = [models["orchestrator"]]
    else:
        authors = sorted(set(authors) | {models[work]})
    excluded = {vendor(author) for author in authors}
    skipped = {}
    primary = models[work + "_reviewer"]
    review = settings(config, work)
    choices = [primary, *config["fallbacks"].get(work, [])]
    if orchestrator_polish:
        choices = [models[work]]
    eligible = [name for name in choices if vendor(name) not in excluded and name not in unavailable]
    if previous_reviewer is not None:
        vendor(previous_reviewer)
    elif fixed_axes:
        raise ValueError("use --previous-reviewer for delta reviews")
    avoid = vendor(previous_reviewer) if previous_reviewer and review["prefer_distinct_reviewers"] else None
    rotate = avoid and any(vendor(name) != avoid for name in eligible)
    for candidate in choices:
        if vendor(candidate) in excluded:
            skipped[candidate] = "author vendor"
        elif candidate in unavailable:
            skipped[candidate] = "unavailable"
        elif rotate and vendor(candidate) == avoid:
            skipped[candidate] = "previous reviewer vendor"
        else:
            break
    else:
        raise ValueError("no independent reviewer available. Stop and select a different vendor.")
    profile = config["workflow"]["profile"]
    gated = profile == "strict" or work == "high_stakes"
    axes = ["correctness"]
    if previous_reviewer:
        axes.extend(axis for axis in AXES[1:] if axis in fixed_axes)
    elif gated:
        axes = AXES
    elif profile == "standard" and work != "mechanical" and has_spec:
        axes.append("spec")
    return {"work": work, "authors": authors, "reviewer": candidate, "skipped": skipped,
            "mode": "delta" if previous_reviewer else "full", "polish_only": orchestrator_polish,
            "axes": axes, "human_approval": review["require_human_approval"], "review": review}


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
    providers = sorted(selected_providers(config))
    profile = workflow["profile"]
    rules = f"**{profile}**. " + PROFILES[profile] + """
High-stakes work always requires an Architect, all three axes and final-SHA human approval.
For other work outside strict mode, use correctness for mechanical changes. Skip reviews for standalone
zero-logic boilerplate, docs and comments. Always review deltas on reviewed PRs.
Record the exemption in the PR in place of review rounds and SHA checks. CI still applies."""
    fallback_lines = ["**Reviewer fallback order** after the primary reviewer:"]
    for key, label, _, _, reviewer, _ in ROUTES:
        if reviewer:
            order = [MODELS[name][1] for name in config["fallbacks"].get(key, [])]
            fallback_lines.append(f"- {label}: " + (" → ".join(order) or "none"))
    fallback_lines.append("""
Apply the reviewer rotation in `agent-workflow/review.md` and record skipped models and reasons.
Apply the author exclusions below. Stop if the list is exhausted. Use `daw route WORK` when available,
with repeated `--author MODEL` and `--unavailable MODEL` options for additional authors and outages.
Use model names astra, opus, sonnet or neon. The work keys are frontend, high_stakes, backend and mechanical.""")
    values = {
        "HIGH_STAKES_DOMAIN": workflow["high_stakes"], "TASK_TRACKER": workflow["tracker"],
        "REVIEW_SETTINGS": policy_table(config), "PROFILE": profile, "PROFILE_RULES": rules, "ROUTES": table(models),
        "PROVIDERS": ", ".join(f"`agent-workflow/providers/{name}.md`" for name in providers),
        "FALLBACKS": "\n".join(fallback_lines),
    }
    values.update({name.upper() + "_CMD": command for name, command in gates.items()})
    branch = workflow["base_branch"]
    paths = [f"agent-roles/{role}.md" for role in ROLES]
    if "claude" in providers:
        values.update(claude_role_models(config))
        paths.extend(f".claude/agents/{role}.md" for role in ROLES)
    paths.extend(f"agent-workflow/{name}.md" for name in ("routing", "review", "merge"))
    paths.extend(f"agent-workflow/providers/{name}.md" for name in providers)
    files = {}
    for name in [*paths, "AGENTS.md"]:
        path = SOURCE / "AGENTS.template.md" if name == "AGENTS.md" else SOURCE / "templates" / name
        text = path.read_text(encoding="utf-8")
        text = text.replace("origin/main", "origin/" + branch).replace("`main`", f"`{branch}`")
        if "integration" not in gates:
            text = text.replace("- Integration: `{{INTEGRATION_CMD}}`\n", "")
        for key, value in values.items():
            text = text.replace("{{" + key + "}}", value)
        if "{{" in text:
            raise ValueError(f"unresolved placeholder in {name}")
        files[name] = text.encode()
    return files
