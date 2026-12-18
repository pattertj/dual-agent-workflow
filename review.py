"""Validate a structured summary of the orchestrator's review reports."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys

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
    previous = None
    seen = set()
    findings = set()
    pending = {}
    for index, item in enumerate(rounds, 1):
        require(isinstance(item, dict), "invalid round")
        sha = item.get("sha")
        require(isinstance(sha, str) and SHA.fullmatch(sha) and sha not in seen, "invalid review SHA")
        seen.add(sha)
        require(item.get("mode") == ("full" if index == 1 else "delta"), f"wrong mode in round {index}")
        require(item.get("previous") == previous, f"broken SHA chain in round {index}")
        previous = sha
        selection = route(config, work, authors, strings(item, "unavailable"), has_spec)
        require(item.get("reviewer") == selection["reviewer"], "reviewer conflicts with project route")
        if selection["skipped"]:
            require(item.get("skipped") == selection["skipped"], "missing fallback reasons")
        axes = set(strings(item, "axes", required=True))
        required = set(selection["axes"]) if index == 1 else {"correctness", *pending.values()}
        require(required <= axes <= set(AXES), f"invalid or missing axes in round {index}")
        require(set(strings(item, "verified")) == set(pending), f"unverified fixes in round {index}")
        pending = {}
        require(isinstance(item.get("findings"), list), "missing findings list")
        for finding in item["findings"]:
            require(isinstance(finding, dict), "invalid finding")
            name, axis = finding.get("id"), finding.get("axis")
            require(isinstance(name, str) and name.strip() and name not in findings, "invalid finding ID")
            require(isinstance(axis, str) and axis in axes, "finding on unreviewed axis")
            findings.add(name)
            resolution = finding.get("resolution")
            if resolution == "fixed":
                pending[name] = axis
            elif resolution == "deferred":
                issue = finding.get("issue")
                require(type(issue) is int and issue > 0 and issue_exists(issue), f"missing issue for {name}")
            else:
                reason = finding.get("reason")
                require(resolution in ("false-positive", "rejected") and isinstance(reason, str)
                        and reason.strip(), f"unresolved finding {name}")
    require(not pending, "fixes require another review")
    require(previous == head, "last review does not match PR head")
    if selection["human_approval"]:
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

    def issue_exists(issue):
        data = api(f"{repo}/issues/{issue}")
        return data["number"] == issue and "pull_request" not in data

    verify(latest_record(comments), config, head, issue_exists,
           has_approval(reviews, head, pr["user"]["login"]))


def run_review(args, config):
    if args.github:
        github_review(config)
        return
    require(args.target and args.head, "use daw verify RECORD --head SHA or daw verify --github")
    text = sys.stdin.read() if args.target == "-" else Path(args.target).read_text(encoding="utf-8")
    verify(json.loads(text), config, args.head, lambda number: number in args.issue,
           args.approved_sha == args.head)
