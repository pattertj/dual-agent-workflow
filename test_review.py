import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

SOURCE = Path(__file__).resolve().parent
FIRST = "1" * 40
HEAD = "2" * 40
RECORD = {
    "work": "backend", "authors": ["astra"],
    "rounds": [
        {"mode": "full", "sha": FIRST, "reviewer": "opus",
         "axes": ["correctness", "spec"],
         "findings": [{"id": "F1", "axis": "spec", "resolution": "fixed",
                       "severity": "major", "confidence": 95, "scope": "introduced",
                       "evidence": "required default missing"}]},
        {"mode": "delta", "previous": FIRST, "sha": HEAD, "reviewer": "opus",
         "axes": ["correctness", "spec"], "verified": ["F1"], "findings": []},
    ]
}


class ReviewTests(unittest.TestCase):
    def verify(self, record, *flags, expected=0):
        result = subprocess.run([sys.executable, "-B", SOURCE / "daw", "verify", "-", "--head", HEAD, *flags],
                                cwd=SOURCE, text=True, input=json.dumps(record), capture_output=True)
        self.assertEqual(result.returncode, expected, result.stderr)
        return result.stdout + result.stderr

    def test_full_and_delta(self):
        self.assertIn("verified", self.verify(RECORD))
        for field, bad in (("previous", HEAD), ("axes", ["correctness"]), ("verified", []),
                           ("sha", "3" * 40), ("reviewer", "sol")):
            with self.subTest(field=field):
                record = copy.deepcopy(RECORD)
                record["rounds"][-1][field] = bad
                self.verify(record, expected=2)

    def test_evidence_and_approval(self):
        record = json.loads((SOURCE / "examples/review.json").read_text())
        self.verify(record, expected=2)
        self.verify(record, "--issue", "42")
        record["work"] = "high_stakes"
        record["rounds"][0]["axes"].append("standards")
        self.verify(record, "--issue", "42", "--approved-sha", FIRST, expected=2)
        self.verify(record, "--issue", "42", "--approved-sha", HEAD)

    def test_trusted_github_records(self):
        from review import has_approval, latest_record

        comment = {"author_association": "OWNER", "body": "```daw-review\n" + json.dumps(RECORD) + "\n```"}
        self.assertEqual(latest_record([comment, dict(comment, author_association="NONE", body="")]), RECORD)
        approval = {"user": {"login": "reviewer", "type": "User"}, "author_association": "MEMBER",
                    "commit_id": HEAD, "state": "APPROVED"}
        self.assertTrue(has_approval([approval], HEAD, "engineer"))
        self.assertFalse(has_approval([approval], FIRST, "engineer"))
        self.assertFalse(has_approval([approval], HEAD, "reviewer"))
        self.assertFalse(has_approval([approval, dict(approval, state="DISMISSED")], HEAD, "engineer"))
        self.assertFalse(has_approval([dict(approval, user={"type": "Bot"})], HEAD, "engineer"))

    def test_github_uses_live_evidence(self):
        import os
        import tempfile
        import tomllib
        from unittest.mock import patch
        from policy import validate
        from review import github_review

        config = tomllib.loads((SOURCE / ".dual-agent.toml").read_text())
        validate(config)
        record = (SOURCE / "examples/review.json").read_text()
        comment = {"author_association": "OWNER", "body": "```daw-review\n" + record + "\n```"}
        pr = {"number": 5, "head": {"sha": HEAD}, "user": {"login": "author"}}
        with tempfile.TemporaryDirectory() as folder:
            event = Path(folder) / "event.json"
            event.write_text(json.dumps({"pull_request": pr}))
            with patch.dict(os.environ, GITHUB_EVENT_PATH=str(event), GITHUB_REPOSITORY="owner/project"):
                with patch("review.api", side_effect=[pr, [comment], [], {"number": 42}]):
                    github_review(config)
                with patch("review.api", side_effect=[pr, [comment], [], {"number": 42, "pull_request": {}}]):
                    with self.assertRaisesRegex(ValueError, "missing issue"):
                        github_review(config)
                with patch("review.api", return_value={"head": {"sha": FIRST}}):
                    with self.assertRaisesRegex(ValueError, "outdated"):
                        github_review(config)

    def test_round_limits_and_unchanged_head(self):
        record = copy.deepcopy(RECORD)
        record["work"] = "high_stakes"
        first, second = record["rounds"]
        first.update(sha=HEAD, axes=["correctness", "spec", "standards"], findings=[])
        record["rounds"] = [first]
        flags = ("--approved-sha", HEAD)
        self.verify(record, *flags, expected=2)
        second.update(previous=HEAD, empty_delta=True, verified=[], axes=["correctness"])
        record["rounds"].append(second)
        self.verify(record, *flags)
        second["mode"] = "full"
        self.verify(record, *flags, expected=2)
        second["mode"] = "delta"
        second["findings"] = [{"id": "F", "axis": "correctness", "resolution": "dismissed",
                               "severity": "nit", "confidence": 99, "evidence": "style", "reason": "taste"}]
        self.verify(record, *flags, expected=2)

    def test_minor_and_nit_never_force_an_issue(self):
        record = copy.deepcopy(RECORD)
        finding = {"id": "F2", "axis": "correctness", "severity": "minor", "confidence": 100,
                   "evidence": "unused import", "scope": "introduced", "resolution": "dismissed",
                   "reason": "advisory"}
        record["rounds"][-1]["findings"].append(finding)
        self.verify(record)
        finding.update(resolution="deferred", issue=42)
        self.verify(record, "--issue", "42", expected=2)
        finding["severity"] = "nit"
        self.verify(record, "--issue", "42", "--approved-sha", HEAD, expected=2)

    def test_score_and_sensitive_risk(self):
        record = copy.deepcopy(RECORD)
        finding = {"id": "F2", "axis": "correctness", "severity": "major", "scope": "introduced",
                   "confidence": 84, "resolution": "accepted", "reason": "small chance",
                   "evidence": "malformed optional value fails"}
        record["rounds"][1]["findings"].append(finding)
        self.verify(record)
        for score in (85, 101, -1, True, "90"):
            finding["confidence"] = score
            self.verify(record, expected=2)
        finding.update(confidence=70, risk="security", resolution="dismissed")
        self.verify(record, expected=2)
        finding["verification"] = "reproduced with invalid input and confirmed rejection"
        self.verify(record)

    def test_metric_totals_across_prs(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "1.json").write_text((SOURCE / "examples/review.json").read_text())
            (Path(folder) / "2.json").write_text(json.dumps(RECORD))
            result = subprocess.run([sys.executable, "-B", SOURCE / "daw", "metrics", folder,
                                     "--closed-issue", "42"], cwd=SOURCE, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["rounds_per_pr"], 2)
            self.assertEqual(report["findings_per_pr"], 2)
            self.assertEqual(report["dismissal_rate"], 0.25)
            self.assertEqual(report["issues_created"], 1)
            self.assertEqual(report["issues_closed"], 1)

    def test_failed_fix_and_escalation(self):
        record = copy.deepcopy(RECORD)
        retry = record["rounds"][1]
        retry.update(sha="3" * 40, verified=[], unverified=["F1"])
        final = dict(retry, previous=retry["sha"], sha=HEAD, verified=["F1"], unverified=[])
        record["rounds"].append(final)
        self.verify(record)
        final.update(verified=[], unverified=["F1"])
        self.assertIn("Escalate", self.verify(record, expected=2))
        record["rounds"].append(dict(final))
        self.assertIn("Escalate", self.verify(record, "--approved-sha", HEAD, expected=2))

    def test_blocker_disposition_boundaries(self):
        record = copy.deepcopy(RECORD)
        finding = {"id": "F2", "axis": "correctness", "severity": "blocker", "confidence": 80,
                   "scope": "exposed", "resolution": "deferred", "reason": "separate fix", "issue": 42,
                   "evidence": "new input path reaches a crash"}
        record["rounds"][1]["findings"].append(finding)
        self.verify(record, "--issue", "42", expected=2)
        self.verify(record, "--issue", "42", "--approved-sha", HEAD)
        finding.update(resolution="dismissed")
        self.verify(record, expected=2)
        finding["counterevidence"] = "caller rejects the input before dispatch"
        self.verify(record)
        finding.update(scope="pre-existing", resolution="fixed")
        self.assertIn("outside delta", self.verify(record, expected=2))

    def test_minor_filing_requires_opt_in_and_approval(self):
        from limits import settings
        from review import disposition
        config = {"workflow": {"profile": "standard"}, "review": {"file_minor_findings": True}}
        limits = settings(config, "backend")
        finding = {"id": "F3", "severity": "minor", "confidence": 95, "scope": "introduced",
                   "resolution": "deferred", "reason": "tracked cleanup", "issue": 7,
                   "evidence": "duplicated error text"}
        with self.assertRaises(ValueError):
            disposition(finding, limits, False, lambda n: n == 7, False)
        disposition(finding, limits, True, lambda n: n == 7, False)
        finding["confidence"] = 94
        with self.assertRaises(ValueError):
            disposition(finding, limits, True, lambda n: n == 7, False)
