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
         "findings": [{"id": "F1", "axis": "spec", "resolution": "fixed"}]},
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
