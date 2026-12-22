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
                           ("sha", "3" * 40), ("reviewer", "astra")):
            with self.subTest(field=field):
                record = copy.deepcopy(RECORD)
                record["rounds"][-1][field] = bad
                self.verify(record, expected=2)

    def test_advisory_fixes_go_to_correctness(self):
        for severity, score in (("nit", 100), ("minor", 100), ("major", 84), ("blocker", 79)):
            with self.subTest(severity=severity):
                record = copy.deepcopy(RECORD)
                first, delta = record["rounds"]
                first["findings"][0].update(severity=severity, confidence=score, verified_by="correctness")
                delta["axes"] = ["correctness"]
                self.verify(record)
                delta["verified"] = []
                self.assertIn("verification", self.verify(record, expected=2))

    def test_verifier_axis_is_derived(self):
        for severity, score, wrong in (("major", 85, "correctness"), ("blocker", 80, "correctness"),
                                       ("minor", 100, "spec")):
            with self.subTest(severity=severity):
                record = copy.deepcopy(RECORD)
                finding = record["rounds"][0]["findings"][0]
                finding.update(severity=severity, confidence=score, verified_by=wrong)
                self.assertIn("verified_by", self.verify(record, expected=2))
                del finding["verified_by"]
                record["rounds"][1]["axes"] = ["correctness"]
                self.verify(record, expected=0 if severity == "minor" else 2)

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
            other = copy.deepcopy(RECORD)
            other["rounds"][0]["findings"][0].update(resolution="dismissed", severity="minor", reason="optional")
            other["rounds"][1]["verified"] = []
            (Path(folder) / "2.json").write_text(json.dumps(other))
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


class PolishTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        import tomllib
        from policy import validate

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        self.config = tomllib.loads((SOURCE / ".dual-agent.toml").read_text())
        validate(self.config)

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def commit(self, filename, text):
        (self.root / filename).write_text(text)
        self.git("add", filename)
        self.git("commit", "-qm", "test")
        return self.git("rev-parse", "HEAD")

    def record(self, before="# Old note\nx = 1\n", after="# New note\nx = 1\n", path="sample.py"):
        record = copy.deepcopy(RECORD)
        first, delta = record["rounds"]
        first.update(sha=self.commit(path, before), findings=[])
        delta.update(sha=self.commit(path, after), previous=first["sha"], polish_only=True,
                     axes=["correctness"], verified=[])
        return record

    def verify(self, record):
        import os
        from unittest.mock import patch
        from review import verify
        with patch.dict(os.environ, GIT_DIR=str(self.root / ".git")):
            verify(record, self.config, record["rounds"][-1]["sha"], lambda _: False, True)

    def test_polish_checks_the_commit(self):
        self.verify(self.record())
        self.verify(self.record("Old note.\n", "New note.\n", "guide.md"))
        self.verify(self.record("def test_old(): pass\n", "def test_new(): pass\n", "test_sample.py"))
        for before, after, path in (
            ("x = 1\n", "x = 2\n", "sample.py"),
            ('s = """\n# text\n"""\n', 's = """\n# value\n"""\n', "sample.py"),
            ("# Old note\n", "# type: ignore\n", "sample.py"),
            ("# text\n", "# value\n", "config.yml"),
            ("~~~\nold\n~~~\n", "~~~\nnew\n~~~\n", "guide.md"),
            ("def test_a(): pass\n", "def test_b(): fail()\n", "test_sample.py"),
            ("def test_a(): pass\ndef test_b(): pass\n", "def test_b(): pass\ndef test_b(): pass\n", "test_sample.py"),
        ):
            with self.subTest(change=after):
                record = self.record(before, after, path)
                with self.assertRaisesRegex(ValueError, "polish"):
                    self.verify(record)

    def test_polish_range(self):
        record = self.record()
        first, delta = record["rounds"]
        for label in ("yes", 1):
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, "polish"):
                self.verify(dict(record, rounds=[first, dict(delta, polish_only=label)]))
        for variant in (dict(first, polish_only=True), dict(first, sha=FIRST)):
            with self.subTest(first=variant), self.assertRaisesRegex(ValueError, "polish"):
                self.verify(dict(record, rounds=[variant, dict(delta, previous=variant["sha"])]))
        split = self.commit("sample.py", "# Third note\nx = 1\n")
        with self.assertRaisesRegex(ValueError, "polish"):
            self.verify(dict(record, rounds=[first, dict(delta, sha=split)]))
        (self.root / "sample.py").chmod(0o755)
        delta.update(previous=split, sha=self.commit("sample.py", "# Fourth note\nx = 1\n"))
        first.update(sha=split)
        with self.assertRaisesRegex(ValueError, "polish"):
            self.verify(record)

    def test_round_authors(self):
        record = self.record()
        first, delta = record["rounds"]
        for initial, later in ((["astra"], None), (None, ["astra"]), ([], ["astra"]),
                               (["neon"], ["astra"]), (["astra"], ["astra", "neon"])):
            with self.subTest(initial=initial, later=later):
                for item, names in ((first, initial), (delta, later)):
                    item.pop("authors", None)
                    if names is not None:
                        item["authors"] = names
                with self.assertRaisesRegex(ValueError, "authors"):
                    self.verify(record)
        first.update(authors=["astra"])
        delta.update(authors=["astra"])
        record.update(authors=["astra", "neon"])
        with self.assertRaisesRegex(ValueError, "authors"):
            self.verify(record)

    def swapped(self, *args):
        record = self.record(*args)
        record["authors"].append("opus")
        first, delta = record["rounds"]
        first.update(authors=["astra"])
        delta.update(authors=["opus"], reviewer="astra")
        return record

    def test_orchestrator_comment(self):
        record = self.swapped()
        first, delta = record["rounds"]
        first["findings"] = copy.deepcopy(RECORD["rounds"][0]["findings"])
        first["findings"][0].update(severity="nit", verified_by="correctness")
        delta.update(verified=["F1"])
        self.verify(record)
        delta["reviewer"] = "opus"
        with self.assertRaisesRegex(ValueError, "reviewer"):
            self.verify(record)
        delta.update(reviewer="astra", polish_only=False)
        with self.assertRaisesRegex(ValueError, "independent"):
            self.verify(record)
        delta.update(polish_only=True, authors=["opus", "astra"])
        with self.assertRaisesRegex(ValueError, "independent"):
            self.verify(record)

    def test_swap_boundaries(self):
        for work, profile, pending in (("high_stakes", "standard", False), ("backend", "strict", False),
                                       ("backend", "standard", True)):
            with self.subTest(work=work, profile=profile, blocker=pending):
                record = self.swapped()
                record["work"] = work
                self.config["workflow"]["profile"] = profile
                first, delta = record["rounds"]
                first["axes"].append("standards")
                if pending:
                    first["findings"] = [dict(RECORD["rounds"][0]["findings"][0], axis="correctness")]
                    delta.update(verified=["F1"])
                with self.assertRaisesRegex(ValueError, "orchestrator polish"):
                    self.verify(record)
        for before, after, path in (
            ("Old note.\n", "New note.\n", "guide.md"),
            ("def test_old(): pass\n", "def test_new(): pass\n", "test_sample.py"),
            ("x = 1\n", "x = 2\n", "sample.py"),
        ):
            with self.subTest(path=path):
                record = self.swapped(before, after, path)
                with self.assertRaisesRegex(ValueError, "polish"):
                    self.verify(record)

    def test_later_code_keeps_original_independence(self):
        record = self.swapped()
        previous = record["rounds"][-1]["sha"]
        third = dict(record["rounds"][-1], previous=previous, polish_only=False, reviewer="opus",
                     sha=self.commit("sample.py", "# New note\nx = 2\n"))
        record["rounds"].append(third)
        with self.assertRaisesRegex(ValueError, "independent"):
            self.verify(record)
        third.update(authors=["astra"])
        self.verify(record)
        third.update(reviewer="astra")
        with self.assertRaisesRegex(ValueError, "reviewer"):
            self.verify(record)

    def test_polish_cannot_clear_blocking_axis(self):
        record = self.record()
        first, delta = record["rounds"]
        first["findings"] = RECORD["rounds"][0]["findings"]
        delta.update(verified=["F1"])
        with self.assertRaisesRegex(ValueError, "axes"):
            self.verify(record)
        delta["axes"].append("spec")
        self.verify(record)

    def test_directives_and_mixed_changes(self):
        for text in ("# nosec\n", "# noqa\n", "# pragma\n"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "polish"):
                self.verify(self.swapped("# Old note\n", text))
        record = self.swapped()
        first, delta = record["rounds"]
        self.git("reset", "--soft", first["sha"])
        delta["sha"] = self.commit("other.py", "x = 1\n")
        with self.assertRaisesRegex(ValueError, "polish"):
            self.verify(record)

    def test_full_authors_and_same_vendor(self):
        record = self.record()
        first, delta = record["rounds"]
        record["authors"].append("neon")
        first.update(authors=["neon"])
        delta.update(authors=["astra"])
        with self.assertRaisesRegex(ValueError, "full authors"):
            self.verify(record)
        record["work"] = "frontend"
        record["authors"] = ["opus", "sonnet"]
        first.update(authors=["opus"], reviewer="astra")
        delta.update(authors=["sonnet"], reviewer="opus")
        self.config["models"]["orchestrator"] = "sonnet"
        with self.assertRaisesRegex(ValueError, "independent"):
            self.verify(record)

    def test_test_name_keeps_signature_and_trailing_comment(self):
        self.verify(self.record("def test_old(test_data): pass  # note\n",
                                "def test_new(test_data): pass  # note\n", "test_sample.py"))

    def test_python_source_encoding(self):
        record = self.swapped("# coding: unicode_escape\n# Old note\n",
                              "# coding: unicode_escape\n# New note\n")
        with self.assertRaisesRegex(ValueError, "polish"):
            self.verify(record)
