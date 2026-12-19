"""Validate a structured summary of the orchestrator's review reports."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys

from limits import SEVERITIES, settings, thresholds
from polish import check_polish
from policy import AXES, route

SHA = re.compile("[a-f0-9]{40}")
TRUSTED = {"OWNER", "MEMBER", "COLLABORATOR"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strings(data, key, required=False):
    values = data.get(key, [])
    require(isinstance(values, list) and all(isinstance(v, str) and v.strip() for v in values),
            f"invalid {key} list")
    require(len(set(values)) == len(values) and (values or not required), f"missing or duplicate {key}")
    return values


def has_text(data, key):
    return isinstance(data.get(key), str) and bool(data[key].strip())


def disposition(finding, limits, approved, issue_exists, delta):
    name = finding["id"]
    severity = finding.get("severity")
    score = finding.get("confidence")
    require(severity in SEVERITIES, f"invalid severity for {name}")
    require(type(score) is int and 0 <= score <= 100, f"invalid confidence for {name}")
    require(has_text(finding, "evidence"), f"missing evidence for {name}")
    risk = finding.get("risk", "ordinary")
    require(risk in ("ordinary", "security", "data_loss", "financial"), f"invalid risk for {name}")
    scope = finding.get("scope")
    require(scope in ("introduced", "exposed", "pre-existing"), f"invalid scope for {name}")
    level = SEVERITIES.index(severity)
    credible = score >= thresholds(limits).get(severity, 101)
    if risk != "ordinary" and not credible:
        require(has_text(finding, "verification"), f"verify {risk} risk for {name} before disposition")
    relevant = scope == "introduced" or (scope == "exposed" and severity == "blocker")
    if delta and not relevant:
        require(finding.get("resolution") == "dismissed", f"outside delta: dismiss {name} with a reason")
    blocking = relevant and credible and level >= SEVERITIES.index(limits["minimum_blocking_severity"])
    decision = finding.get("resolution")
    if decision == "fixed":
        axis = finding["axis"] if blocking else "correctness"
        require(finding.get("verified_by", axis) == axis, f"invalid verified_by for {name}")
        return axis if blocking else None
    require(has_text(finding, "reason"), f"missing disposition reason for {name}")
    if decision in ("dismissed", "false-positive", "rejected"):
        if blocking:
            require(has_text(finding, "counterevidence"), f"disprove blocking finding {name} or resolve it")
    elif decision == "accepted":
        require(limits["allow_risk_acceptance"], "risk acceptance disabled")
        require(not blocking or approved, f"human approval required to accept {name}")
    elif decision == "deferred":
        eligible = level >= SEVERITIES.index(limits["minimum_issue_severity"])
        if severity == "minor":
            eligible = limits["file_minor_findings"] and approved
        require(credible and eligible, f"issue threshold or approval missing for {name}")
        require(not blocking or approved, f"human approval required to defer {name}")
        issue = finding.get("issue")
        require(type(issue) is int and issue > 0 and issue_exists(issue), f"missing issue for {name}")
    else:
        raise ValueError(f"unresolved finding {name}")


def verify(record, config, head, issue_exists, approved):
    require(isinstance(record, dict), "expected review object")
    require(isinstance(head, str) and SHA.fullmatch(head), "expected a full head SHA")
    work = record.get("work")
    require(isinstance(work, str) and work + "_reviewer" in config["models"], "invalid work type")
    authors = strings(record, "authors", required=True)
    require(config["models"][work] in authors, "configured Engineer missing from authors")
    rounds = record.get("rounds")
    require(isinstance(rounds, list) and rounds, "missing review rounds")
    has_spec = record.get("has_spec", True)
    require(type(has_spec) is bool, "has_spec must be boolean")
    limits = settings(config, work)
    maximum = limits["maximum_rounds"]
    require(len(rounds) <= maximum, "review limit exceeded. Escalate to a human")
    require(all(isinstance(item, dict) for item in rounds), "invalid round")
    # Every ordinary round excludes the same PR-wide set, including later code authors.
    # Only a proven, sole-orchestrator comment can use the reverse route.
    swaps = set()
    if any("authors" in item for item in rounds):
        by_round = [strings(item, "authors", required=True) for item in rounds]
        require(config["models"][work] in by_round[0], "configured Engineer missing from full authors")
        require(set(authors) == set().union(*by_round), "round authors must match PR authors")
        orchestrator = config["models"]["orchestrator"]
        if orchestrator != config["models"][work]:
            swaps = {i for i, item in enumerate(rounds, 1)
                     if item.get("polish_only") and item["authors"] == [orchestrator]}
            authors = set().union(*(names for i, names in enumerate(by_round, 1) if i not in swaps))
    previous = previous_reviewer = None
    seen = set()
    findings = set()
    pending = {}  # ID -> blocking axis, or None for advisory fixes checked by correctness.
    for index, item in enumerate(rounds, 1):
        sha = item.get("sha")
        require(isinstance(sha, str) and SHA.fullmatch(sha), "invalid review SHA")
        require(item.get("mode") == ("full" if index == 1 else "delta"), f"wrong mode in round {index}")
        require(item.get("previous") == previous, f"broken SHA chain in round {index}")
        require(isinstance(item.get("findings"), list), "missing findings list")
        require(type(item.get("empty_delta", False)) is bool, "empty_delta must be boolean")
        if item.get("empty_delta") is True:
            require(sha == previous and not pending and not item["findings"]
                    and index <= limits["minimum_rounds"], "invalid unchanged-head confirmation")
        else:
            require(sha not in seen, "duplicate review SHA")
        seen.add(sha)
        require(type(item.get("polish_only", False)) is bool, "polish_only must be boolean")
        swap = index in swaps
        if item.get("polish_only"):
            require(previous, "polish requires a delta")
            check_polish(previous, sha, comments_only=swap)
        fixed_axes = {axis for axis in pending.values() if axis}
        selection = route(config, work, () if swap else authors, strings(item, "unavailable"), has_spec,
                          previous_reviewer, fixed_axes, swap)
        require(item.get("reviewer") == selection["reviewer"], "reviewer conflicts with project route")
        if selection["skipped"]:
            require(item.get("skipped") == selection["skipped"], "missing fallback reasons")
        previous, previous_reviewer = sha, item["reviewer"]
        axes = set(strings(item, "axes", required=True))
        required = set(selection["axes"])
        require(required <= axes <= set(AXES), f"invalid or missing axes in round {index}")
        verified = set(strings(item, "verified"))
        carry = set(strings(item, "unverified"))
        require(not verified.intersection(carry) and verified | carry == set(pending),
                f"missing or inconsistent fix verification in round {index}")
        pending = {name: pending[name] for name in carry}
        for finding in item["findings"]:
            require(isinstance(finding, dict), "invalid finding")
            name, axis = finding.get("id"), finding.get("axis")
            require(isinstance(name, str) and name.strip() and name not in findings, "invalid finding ID")
            require(isinstance(axis, str) and axis in axes, "finding on unreviewed axis")
            findings.add(name)
            try:
                verifier = disposition(finding, limits, approved, issue_exists, index > 1)
            except ValueError as error:
                if index == maximum:
                    raise ValueError(f"review limit reached. Escalate to a human: {error}") from error
                raise
            if finding["resolution"] == "fixed":
                pending[name] = verifier
    require(len(rounds) >= limits["minimum_rounds"], "minimum review rounds not met")
    if len(rounds) == maximum:
        require(not pending and previous == head, "review limit reached. Escalate to a human")
    require(not pending, "fixes require another review")
    require(previous == head, "last review does not match PR head")
    if limits["require_human_approval"]:
        require(approved, "missing human approval on the final SHA")
    print(f"verified {len(rounds)} review round(s) at {head}")


def api(path, pages=False):
    command = ["gh", "api", path]
    if pages:
        command.extend(["--paginate", "--slurp"])
    try:
        data = json.loads(subprocess.check_output(command, timeout=60))
    except (subprocess.SubprocessError, OSError) as error:
        raise ValueError(f"GitHub lookup failed: {path}") from error
    if pages:
        return [item for page in data for item in page]
    return data


def latest_record(comments):
    for comment in reversed(comments):
        if comment["author_association"] not in TRUSTED:
            continue
        body = comment["body"].replace("\r\n", "\n")
        if "```daw-review" in body:
            match = re.search(r"^```daw-review\n(.*?)\n```[ \t]*$", body, re.S | re.M)
            require(match, "malformed daw-review block")
            return json.loads(match.group(1))
    raise ValueError("no trusted daw-review comment found")


def has_approval(reviews, head, author):
    decisions = {}
    for review in reviews:
        user = review.get("user") or {}
        if (user.get("type") != "User" or user.get("login") == author
                or review["author_association"] not in TRUSTED):
            continue
        if review["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            decisions[user["login"]] = (review["state"], review["commit_id"])
    return ("APPROVED", head) in decisions.values()


def github_review(config):
    event = json.loads(Path(os.environ.get("GITHUB_EVENT_PATH", "")).read_text())
    pr = event["pull_request"]
    repo = "repos/" + os.environ["GITHUB_REPOSITORY"]
    number = pr["number"]
    head = pr["head"]["sha"]
    pull = f"{repo}/pulls/{number}"
    require(api(pull)["head"]["sha"] == head, "outdated workflow event")
    comments = api(f"{repo}/issues/{number}/comments?per_page=100", pages=True)
    reviews = api(f"{pull}/reviews?per_page=100", pages=True)

    closed = set()

    def issue_exists(issue):
        data = api(f"{repo}/issues/{issue}")
        if data.get("state") == "closed":
            closed.add(issue)
        return data["number"] == issue and "pull_request" not in data

    record = latest_record(comments)
    verify(record, config, head, issue_exists, has_approval(reviews, head, pr["user"]["login"]))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
            print("### Review metrics", file=summary)
            for key, value in metrics([record], closed).items():
                print(f"- {key}: {value}", file=summary)


def run_review(args, config):
    if args.github:
        github_review(config)
        return
    require(args.target and args.head, "use daw verify RECORD --head SHA or daw verify --github")
    text = sys.stdin.read() if args.target == "-" else Path(args.target).read_text(encoding="utf-8")
    verify(json.loads(text), config, args.head, lambda number: number in args.issue,
           args.approved_sha == args.head)


def metrics(records, closed, github=False):
    require(records, "supply one JSON record per PR")
    total_rounds = total_findings = dismissed = 0
    linked, created = set(), set()
    for record in records:
        require(isinstance(record, dict) and isinstance(record.get("rounds"), list)
                and record["rounds"], "missing review rounds")
        total_rounds += len(record["rounds"])
        for item in record["rounds"]:
            require(isinstance(item, dict) and isinstance(item.get("findings"), list), "invalid round")
            for finding in item["findings"]:
                require(isinstance(finding, dict), "invalid finding")
                total_findings += 1
                decision = finding.get("resolution")
                if decision in ("dismissed", "false-positive", "rejected"):
                    dismissed += 1
                if decision == "deferred":
                    issue = finding.get("issue")
                    require(type(issue) is int and issue > 0, "missing deferred issue number")
                    linked.add(issue)
                    if finding.get("issue_created") is True:
                        created.add(issue)
    if github:
        closed = {number for number in linked
                  if api("repos/{owner}/{repo}/issues/" + str(number))["state"] == "closed"}
    return {
        "pull_requests": len(records),
        "findings": total_findings,
        "findings_per_pr": total_findings / len(records),
        "dismissal_rate": dismissed / total_findings if total_findings else 0,
        "rounds_per_pr": total_rounds / len(records),
        "issues_linked": len(linked),
        "issues_created": len(created),
        "issues_closed": len(linked.intersection(closed)) if closed is not None else None,
    }


def run_metrics(args):
    require(args.target, "use daw metrics RECORD_OR_DIRECTORY")
    path = Path(args.target)
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    records = [json.loads(file.read_text(encoding="utf-8")) for file in files]
    print(json.dumps(metrics(records, args.closed_issue, args.github), indent=2))
