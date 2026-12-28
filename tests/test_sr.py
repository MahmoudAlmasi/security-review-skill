import contextlib
import datetime as dt
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "skills", "security-review", "scripts"))
import sr  # noqa: E402

CASE_DIR = os.path.join(ROOT, "evals", "cases", "planted-idor", "B_planted")
SSRF_DIR = os.path.join(ROOT, "evals", "cases", "ssrf-preview", "planted")

IDOR_QUOTE = "const note = notes.get(id);\n    if (!note) return null;\n    return note;"


def finding(**kw):
    f = {
        "id": "F1", "title": "IDOR on /notes/:id", "bucket": "main", "severity": "high",
        "confidence": "high", "class": "broken-access-control",
        "location": {"file": "src/app.js", "start_line": 50, "end_line": 52, "quote": IDOR_QUOTE},
        "data_path": "path id -> getNoteForUser -> response",
        "exploit": "Bob sends GET /notes/1 with his token and receives Alice's note.",
        "fix": "compare note.ownerId with the caller",
        "test": "user B gets 403/404",
    }
    f.update(kw)
    return f


def doc(*findings, mode="full"):
    return {"version": 1, "mode": mode, "scope": "test", "tools_run": [], "findings": list(findings)}


def run_cli(args, cwd=None):
    out = io.StringIO()
    old = os.getcwd()
    if cwd:
        os.chdir(cwd)
    try:
        with contextlib.redirect_stdout(out):
            code = sr.main(args)
    finally:
        os.chdir(old)
    return code, out.getvalue()


class ValidateTests(unittest.TestCase):
    def test_good_finding_against_real_file(self):
        errors, warnings = sr.validate(doc(finding()), root=CASE_DIR)
        self.assertEqual(errors, [])

    def test_wrong_line_numbers_are_caught_with_hint(self):
        f = finding(location={"file": "src/app.js", "start_line": 31, "end_line": 31,
                              "quote": "const upstream = await fetchImpl(target.href);"})
        errors, _ = sr.validate(doc(f), root=SSRF_DIR)
        self.assertEqual(len(errors), 1)
        self.assertIn("27", errors[0])  # the line it is really on

    def test_missing_evidence_fields(self):
        f = finding(exploit="", fix="")
        errors, _ = sr.validate(doc(f))
        self.assertTrue(any("exploit" in e for e in errors))
        self.assertTrue(any("fix" in e for e in errors))

    def test_low_confidence_not_allowed_in_main(self):
        errors, _ = sr.validate(doc(finding(confidence="low")))
        self.assertTrue(any("low confidence" in e for e in errors))

    def test_nmv_needs_reason_and_may_be_low(self):
        nmv = {"id": "N1", "title": "no rate limit", "bucket": "needs_manual_verification", "confidence": "low",
               "class": "misconfiguration", "location": {"file": "src/app.js", "start_line": 1, "quote": "x"}}
        errors, _ = sr.validate(doc(nmv))
        self.assertTrue(any("why_unproven" in e for e in errors))
        nmv["why_unproven"] = "depends on a proxy"
        self.assertEqual(sr.validate(doc(nmv))[0], [])

    def test_unproven_wording_in_main_warns(self):
        _, warnings = sr.validate(doc(finding(exploit="Impact is unproven because the registry could not be checked.")))
        self.assertTrue(any("unproven" in w for w in warnings))

    def test_duplicate_ids_and_bad_mode(self):
        d = doc(finding(), finding())
        d["mode"] = "weird"
        errors, _ = sr.validate(d)
        self.assertTrue(any("duplicate" in e for e in errors))
        self.assertTrue(any("mode" in e for e in errors))


class FingerprintTests(unittest.TestCase):
    def test_stable_across_line_shift_and_whitespace(self):
        a = finding()
        b = finding(location={"file": "src/app.js", "start_line": 90, "end_line": 92,
                              "quote": "const   note = notes.get(id);\n\tif (!note) return null;\n  return note;"})
        self.assertEqual(sr.fingerprint(a), sr.fingerprint(b))

    def test_changes_with_file_class_or_code(self):
        base = sr.fingerprint(finding())
        self.assertNotEqual(base, sr.fingerprint(finding(**{"class": "ssrf"})))
        other_file = finding()
        other_file["location"] = dict(other_file["location"], file="src/other.js")
        self.assertNotEqual(base, sr.fingerprint(other_file))
        other_code = finding()
        other_code["location"] = dict(other_code["location"], quote="return notes.get(id);")
        self.assertNotEqual(base, sr.fingerprint(other_code))


class TriageAndBaselineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.fp = sr.fingerprint(finding())

    def write(self, name, data):
        p = os.path.join(self.tmp, name)
        sr.save_json(p, data)
        return p

    def test_accepted_and_expired(self):
        future = (dt.date.today() + dt.timedelta(days=30)).isoformat()
        past = (dt.date.today() - dt.timedelta(days=1)).isoformat()
        for exp, status in ((future, "accepted"), (past, "acceptance_expired")):
            acc = self.write("acc.json", {"version": 1, "accepted": [{"fingerprint": self.fp, "reason": "r", "expires": exp}]})
            data, _, _ = sr.check(doc(finding()), None, acc, None)
            self.assertEqual(data["findings"][0]["status"], status)
        self.assertEqual(data["summary"]["acceptance_expired"], 1)

    def test_baseline_new_existing_fixed(self):
        base = self.write("base.json", {"version": 1, "fingerprints": [self.fp, "deadbeefdeadbeef"]})
        other = finding(id="F2", title="other", location={"file": "src/x.js", "start_line": 3, "end_line": 3, "quote": "eval(x)"})
        data, _, _ = sr.check(doc(finding(), other), None, None, base)
        by_id = {f["id"]: f for f in data["findings"]}
        self.assertEqual(by_id["F1"]["baseline"], "existing")
        self.assertEqual(by_id["F2"]["baseline"], "new")
        self.assertEqual(data["summary"]["new_since_baseline"], 1)
        self.assertEqual(data["summary"]["fixed_since_baseline"], ["deadbeefdeadbeef"])

    def test_fixed_is_not_claimed_in_diff_mode(self):
        base = self.write("base.json", {"version": 1, "fingerprints": ["deadbeefdeadbeef"]})
        data, _, _ = sr.check(doc(finding(), mode="diff"), None, None, base)
        self.assertIsNone(data["summary"]["fixed_since_baseline"])


class OutputTests(unittest.TestCase):
    def checked(self, *fs, **kw):
        data, _, _ = sr.check(doc(*fs, **kw), None, None, None)
        return data

    def test_sarif_shape_and_accepted_are_omitted(self):
        data = self.checked(finding(), finding(id="F2", severity="medium", title="m", **{"class": "ssrf"}))
        data["findings"][1]["status"] = "accepted"
        s = sr.to_sarif(data)
        self.assertEqual(s["version"], "2.1.0")
        results = s["runs"][0]["results"]
        self.assertEqual(len(results), 1)
        r = results[0]
        self.assertEqual(r["level"], "error")
        self.assertEqual(r["locations"][0]["physicalLocation"]["region"]["startLine"], 50)
        self.assertEqual(r["partialFingerprints"]["securityReview/v1"], data["findings"][0]["fingerprint"])
        self.assertEqual(s["runs"][0]["tool"]["driver"]["rules"][0]["properties"]["security-severity"], "8.0")

    def test_sarif_nmv_only_when_asked(self):
        nmv = {"id": "N1", "title": "t", "bucket": "needs_manual_verification", "confidence": "low", "class": "other",
               "why_unproven": "w", "location": {"file": "a.js", "start_line": 1, "quote": "q"}}
        data = self.checked(nmv)
        self.assertEqual(sr.to_sarif(data)["runs"][0]["results"], [])
        res = sr.to_sarif(data, include_nmv=True)["runs"][0]["results"]
        self.assertEqual(res[0]["level"], "note")

    DIFF = (
        "diff --git a/src/app.js b/src/app.js\n--- a/src/app.js\n+++ b/src/app.js\n"
        "@@ -48,3 +48,5 @@ x\n context48\n-old\n+new49\n+new50\n+new51\n context52\n"
        "diff --git a/README.md b/README.md\n--- a/README.md\n+++ b/README.md\n@@ -1 +1,2 @@\n a\n+b\n"
    )

    def test_diff_lines(self):
        m = sr.diff_lines(self.DIFF)
        self.assertEqual(sorted(m["src/app.js"]), [48, 49, 50, 51, 52])
        self.assertEqual(sorted(m["README.md"]), [1, 2])

    def test_review_inline_vs_outside_and_mentions_neutralised(self):
        inside = finding(exploit="ping @everyone and @alice via this")
        outside = finding(id="F2", title="outside", location={"file": "src/app.js", "start_line": 200, "end_line": 200, "quote": "zzz"})
        data = self.checked(inside, outside, mode="diff")
        review = sr.to_review(data, self.DIFF, sha="abc123")
        self.assertEqual(review["commit_id"], "abc123")
        self.assertEqual(len(review["comments"]), 1)
        c = review["comments"][0]
        self.assertEqual((c["path"], c["line"], c["side"]), ("src/app.js", 50, "RIGHT"))
        self.assertNotIn("@everyone", c["body"])
        self.assertIn("outside", review["body"])

    def test_diff_lines_on_a_real_git_patch(self):
        patch = os.path.join(ROOT, "evals", "cases", "clean-pr-add-count", "change.patch")
        with open(patch) as fh:
            text = fh.read()
        added = [ln for ln in text.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
        lines = sr.diff_lines(text)["src/app.js"]
        # every added line is commentable, and the hunk's context is too
        self.assertGreaterEqual(len(lines), len(added))

    def test_review_for_clean_diff(self):
        review = sr.to_review(self.checked(mode="diff"), self.DIFF)
        self.assertIn("No provable findings", review["body"])
        self.assertEqual(review["comments"], [])

    def test_gate_thresholds(self):
        data = self.checked(finding(), finding(id="F2", severity="medium", confidence="medium",
                                               location={"file": "b.js", "start_line": 1, "end_line": 1, "quote": "q"}))
        self.assertEqual(len(sr.gate(data, "high", "medium", False)), 1)
        self.assertEqual(len(sr.gate(data, "medium", "medium", False)), 2)
        self.assertEqual(len(sr.gate(data, "medium", "high", False)), 1)
        data["findings"][0]["baseline"] = "existing"
        self.assertEqual(len(sr.gate(data, "high", "medium", True)), 0)
        data["findings"][0]["status"] = "accepted"
        self.assertEqual(len(sr.gate(data, "high", "medium", False)), 0)


class CliEndToEnd(unittest.TestCase):
    def test_check_accept_gate_flow(self):
        tmp = tempfile.mkdtemp()
        sr.save_json(os.path.join(tmp, "findings.json"), doc(finding()))
        code, out = run_cli(["check", "findings.json", "--root", CASE_DIR], cwd=tmp)
        self.assertEqual(code, 0, out)
        checked = os.path.join(tmp, ".security-review", "findings.checked.json")
        self.assertEqual(run_cli(["gate", checked], cwd=tmp)[0], 1)

        fp = sr.fingerprint(finding())
        self.assertEqual(run_cli(["accept", fp, "--reason", "internal tool, tracked in T-1"], cwd=tmp)[0], 0)
        self.assertEqual(run_cli(["check", "findings.json", "--root", CASE_DIR], cwd=tmp)[0], 0)
        code, out = run_cli(["gate", checked], cwd=tmp)
        self.assertEqual(code, 0, out)

        self.assertEqual(run_cli(["baseline-save", "findings.json"], cwd=tmp)[0], 0)
        code, out = run_cli(["check", "findings.json", "--root", CASE_DIR], cwd=tmp)
        self.assertIn("new since baseline: 0", out)

        self.assertEqual(run_cli(["sarif", checked, "--out", "r.sarif"], cwd=tmp)[0], 0)
        with open(os.path.join(tmp, "r.sarif")) as fh:
            self.assertEqual(json.load(fh)["runs"][0]["results"], [])

    def test_check_fails_on_bad_lines(self):
        tmp = tempfile.mkdtemp()
        bad = finding(location={"file": "src/app.js", "start_line": 10, "end_line": 10, "quote": IDOR_QUOTE})
        sr.save_json(os.path.join(tmp, "f.json"), doc(bad))
        code, out = run_cli(["check", "f.json", "--root", CASE_DIR], cwd=tmp)
        self.assertEqual(code, 1)
        self.assertIn("quote is not at", out)


if __name__ == "__main__":
    unittest.main()
