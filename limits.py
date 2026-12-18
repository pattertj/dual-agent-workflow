"""Resolve and validate review settings for ordinary and high-stakes assignments."""

import json

# Confidence for a major finding, minimum rounds, maximum rounds.
DEFAULTS = {
    "lightweight": (90, 1, 2),
    "standard": (85, 1, 3),
    "strict": (80, 2, 4),
    "high_stakes": (80, 2, 5),
}
SEVERITIES = ("nit", "minor", "major", "blocker")


def settings(config, work):
    profile = config["workflow"]["profile"]
    high = work == "high_stakes"
    floor, minimum, maximum = DEFAULTS["high_stakes" if high else profile]
    values = {
        "confidence_floor": floor,
        "minimum_rounds": minimum,
        "maximum_rounds": maximum,
        "minimum_blocking_severity": "major",
        "minimum_issue_severity": "major",
        "file_minor_findings": False,
        "allow_risk_acceptance": True,
        "prefer_distinct_reviewers": high or profile == "strict",
        "require_human_approval": high or profile == "strict",
    }
    overrides = config.get("review", {})
    if not isinstance(overrides, dict) or not isinstance(overrides.get("high_stakes", {}), dict):
        raise ValueError("expected [review] and [review.high_stakes] tables")
    common = {key: value for key, value in overrides.items() if key != "high_stakes"}
    if high:
        # The high-stakes budget and approval requirements have independent defaults.
        for key in ("minimum_rounds", "maximum_rounds", "confidence_floor",
                    "prefer_distinct_reviewers", "require_human_approval"):
            common.pop(key, None)
        common.update(overrides.get("high_stakes", {}))
    for key, value in common.items():
        if key not in values or type(value) is not type(values[key]):
            raise ValueError(f"invalid review setting: {key}")
        values[key] = value
    if not 0 <= values["confidence_floor"] <= 100:
        raise ValueError("confidence_floor must be 0–100")
    if not 1 <= values["minimum_rounds"] <= values["maximum_rounds"]:
        raise ValueError("expected 1 <= minimum_rounds <= maximum_rounds")
    for key in ("minimum_blocking_severity", "minimum_issue_severity"):
        if values[key] not in ("major", "blocker"):
            raise ValueError(f"{key} must be major or blocker")
    if (high or profile == "strict") and not values["require_human_approval"]:
        raise ValueError("strict and high-stakes work require human approval")
    return values


def thresholds(values):
    floor = values["confidence_floor"]
    return {"blocker": min(80, floor), "major": floor, "minor": max(95, floor)}


def policy_table(config):
    ordinary = settings(config, "backend")
    high = settings(config, "high_stakes")
    rows = ["| Setting | Ordinary | High-stakes |", "|---|---|---|"]
    for key in ordinary:
        rows.append(f"| {key} | {ordinary[key]} | {high[key]} |")
    for severity, score in thresholds(ordinary).items():
        rows.append(f"| {severity} threshold | {score} | {thresholds(high)[severity]} |")
    return "\n".join(rows)


def wizard_review(profile):
    config = {"workflow": {"profile": profile}}
    if profile not in DEFAULTS or profile == "high_stakes":
        raise ValueError("unknown workflow profile")
    print(policy_table(config))
    print("Only round 1 is full. Every later review covers the delta.")
    if input("Customize review settings? [y/N] ").strip().lower() not in ("y", "yes"):
        return []
    lines = []
    config["review"] = {}
    for work, section in (("backend", "review"), ("high_stakes", "review.high_stakes")):
        print(f"[{section}] Press Enter to keep each default.")
        lines.extend(["", f"[{section}]"])
        for key, default in settings(config, work).items():
            raw = input(f"{key} [{default}]: ").strip().lower()
            if not raw:
                continue
            value = raw if isinstance(default, str) else json.loads(raw)
            if type(value) is not type(default):
                raise ValueError(f"invalid value for {key}")
            lines.append(f"{key} = {json.dumps(value)}")
            if work == "backend":
                config["review"][key] = value
    return lines
