#!/usr/bin/env python3
"""sr.py - deterministic helper for the security-review skill.

The agent writes findings as JSON (see references/findings-schema.md). This script does
everything that should not depend on a model: checks the evidence rule and the cited
line numbers, fingerprints findings, applies accepted-risk entries, compares with a
baseline, and produces SARIF, a GitHub review payload and a CI exit code.

Standard library only. Python 3.8+.

Commands
  validate  FINDINGS [--root DIR]
  check     FINDINGS [--root DIR] [--accepted FILE] [--baseline FILE] [--out FILE]
  baseline-save FINDINGS [--baseline FILE]
  accept    FINGERPRINT --reason TEXT [--expires YYYY-MM-DD | --days N] [--by NAME] [--accepted FILE]
  sarif     CHECKED [--include-nmv] [--out FILE]
  comments  CHECKED --diff FILE [--sha SHA] [--out FILE]
  gate      CHECKED [--fail-on critical|high|medium] [--min-confidence high|medium] [--new-only]
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys

SCHEMA_VERSION = 1
MAIN = "main"
NMV = "needs_manual_verification"
SEVERITIES = ["medium", "high", "critical"]  # ascending
CONFIDENCES = ["low", "medium", "high"]  # ascending
KNOWN_CLASSES = {
    "broken-access-control", "injection", "ssrf", "mass-assignment", "race-condition",
    "fail-open", "secrets", "supply-chain", "misconfiguration", "crypto", "xss",
    "deserialization", "prompt-injection", "path-traversal", "authentication", "other",
}
DEFAULT_DIR = ".security-review"
UNPROVEN_RE = re.compile(r"\b(unproven|could not verify|cannot verify|not verified|unable to verify)\b", re.I)


# ----------------------------------------------------------------------------- helpers
def norm(text):
    return re.sub(r"\s+", " ", str(text)).strip()


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def today():
    return dt.date.today()


def fingerprint(finding):
    """Stable across line shifts: class + file + normalised quoted code."""
    loc = finding.get("location") or {}
    key = "|".join([
        str(finding.get("class", "other")),
        str(loc.get("file", "")).replace("\\", "/"),
        norm(loc.get("quote", "")),
    ])
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:16]


def sev_rank(s):
    return SEVERITIES.index(s) if s in SEVERITIES else -1


def conf_rank(c):
    return CONFIDENCES.index(c) if c in CONFIDENCES else -1


def neutralize(text, limit=1500):
    """Model-written text goes into PR comments: stop @mentions and cap the length."""
    text = str(text).replace("@", "@\u200b")
    return text if len(text) <= limit else text[: limit - 3] + "..."


# ----------------------------------------------------------------------------- validate
def validate(data, root=None):
    errors, warnings = [], []

    def err(fid, msg):
        errors.append("%s: %s" % (fid, msg))

    def warn(fid, msg):
        warnings.append("%s: %s" % (fid, msg))

    if not isinstance(data, dict):
        return ["top level must be an object"], []
    if data.get("version") != SCHEMA_VERSION:
        errors.append("version must be %d" % SCHEMA_VERSION)
    if data.get("mode") not in ("diff", "full"):
        errors.append("mode must be 'diff' or 'full'")
    findings = data.get("findings")
    if not isinstance(findings, list):
        errors.append("findings must be a list")
        return errors, warnings

    seen = set()
    for i, f in enumerate(findings):
        fid = str(f.get("id", "#%d" % i)) if isinstance(f, dict) else "#%d" % i
        if not isinstance(f, dict):
            err(fid, "finding must be an object")
            continue
        if fid in seen:
            err(fid, "duplicate id")
        seen.add(fid)
        if not f.get("title"):
            err(fid, "title is required")
        bucket = f.get("bucket")
        if bucket not in (MAIN, NMV):
            err(fid, "bucket must be '%s' or '%s'" % (MAIN, NMV))
            continue
        if f.get("class") not in KNOWN_CLASSES:
            warn(fid, "class %r is not in the known list; use 'other' or add it" % f.get("class"))
        if f.get("confidence") not in CONFIDENCES:
            err(fid, "confidence must be one of %s" % CONFIDENCES)

        loc = f.get("location") or {}
        if bucket == MAIN:
            if f.get("severity") not in SEVERITIES:
                err(fid, "severity must be one of %s in the main list" % SEVERITIES)
            if f.get("confidence") == "low":
                err(fid, "low confidence belongs in needs_manual_verification, not the main list")
            for field in ("data_path", "exploit", "fix"):
                if not norm(f.get(field, "")):
                    err(fid, "evidence rule: '%s' is required in the main list" % field)
            for field in ("exploit", "data_path"):
                if UNPROVEN_RE.search(str(f.get(field, ""))):
                    warn(fid, "'%s' says something is unproven; consider moving this to needs_manual_verification" % field)
            for field in ("file", "quote"):
                if not norm(loc.get(field, "")):
                    err(fid, "evidence rule: location.%s is required in the main list" % field)
            if not isinstance(loc.get("start_line"), int) or loc.get("start_line", 0) < 1:
                err(fid, "location.start_line must be an integer >= 1")
        else:
            if not norm(f.get("why_unproven", "")):
                err(fid, "why_unproven is required in needs_manual_verification")

        # verify cited lines against the real file
        if root and norm(loc.get("file", "")) and norm(loc.get("quote", "")) and isinstance(loc.get("start_line"), int):
            path = os.path.join(root, loc["file"])
            if not os.path.isfile(path):
                err(fid, "file not found under root: %s" % loc["file"])
                continue
            with open(path, encoding="utf-8", errors="replace") as fh:
                lines = fh.read().splitlines()
            start = loc["start_line"]
            end = loc.get("end_line", start)
            if not isinstance(end, int) or end < start:
                err(fid, "location.end_line must be an integer >= start_line")
                continue
            window = norm(" ".join(lines[start - 1:end]))
            quote = norm(loc["quote"])
            if quote not in window:
                first = norm(str(loc["quote"]).splitlines()[0]) if str(loc["quote"]).strip() else ""
                hits = [n + 1 for n, ln in enumerate(lines) if first and first in norm(ln)]
                hint = (" The first line of the quote is on line(s) %s." % ", ".join(map(str, hits[:5]))) if hits else " The quote was not found in the file."
                err(fid, "quote is not at %s:%d-%d.%s" % (loc["file"], start, end, hint))
    return errors, warnings


# ----------------------------------------------------------------------------- triage
def load_accepted(path):
    if not path or not os.path.isfile(path):
        return {}
    data = load_json(path)
    out = {}
    for e in data.get("accepted", []):
        if e.get("fingerprint"):
            out[e["fingerprint"]] = e
    return out


def accepted_status(entry):
    """Return 'accepted' or 'acceptance_expired'."""
    exp = entry.get("expires")
    if exp:
        try:
            if today() > dt.date.fromisoformat(exp):
                return "acceptance_expired"
        except ValueError:
            return "acceptance_expired"
    return "accepted"


def check(data, root, accepted_path, baseline_path):
    errors, warnings = validate(data, root)
    accepted = load_accepted(accepted_path)
    base = load_json(baseline_path) if baseline_path and os.path.isfile(baseline_path) else None
    base_fps = set(base.get("fingerprints", [])) if base else None

    current = set()
    for f in data.get("findings", []):
        if not isinstance(f, dict):
            continue
        fp = fingerprint(f)
        f["fingerprint"] = fp
        current.add(fp)
        entry = accepted.get(fp)
        f["status"] = accepted_status(entry) if entry else "open"
        if entry:
            f["accepted"] = {k: entry.get(k) for k in ("reason", "expires", "accepted_by")}
        f["baseline"] = None if base_fps is None else ("existing" if fp in base_fps else "new")

    fixed = []
    if base_fps is not None and data.get("mode") == "full":
        fixed = sorted(base_fps - current)  # only meaningful for a full audit
    main = [f for f in data.get("findings", []) if f.get("bucket") == MAIN]
    data["summary"] = {
        "main": len(main),
        "main_open": sum(1 for f in main if f["status"] != "accepted"),
        "main_accepted": sum(1 for f in main if f["status"] == "accepted"),
        "acceptance_expired": sum(1 for f in main if f["status"] == "acceptance_expired"),
        "needs_manual_verification": sum(1 for f in data["findings"] if f.get("bucket") == NMV),
        "new_since_baseline": None if base_fps is None else sum(1 for f in main if f["baseline"] == "new"),
        "fixed_since_baseline": None if base_fps is None or data.get("mode") != "full" else fixed,
        "validation_errors": errors,
        "validation_warnings": warnings,
    }
    return data, errors, warnings


# ----------------------------------------------------------------------------- SARIF
SARIF_LEVEL = {"critical": "error", "high": "error", "medium": "warning"}
SARIF_SCORE = {"critical": "9.5", "high": "8.0", "medium": "5.5"}


def to_sarif(data, include_nmv=False):
    rules, results = {}, []
    for f in data.get("findings", []):
        if f.get("status") == "accepted":
            continue
        is_main = f.get("bucket") == MAIN
        if not is_main and not include_nmv:
            continue
        loc = f.get("location") or {}
        cls = f.get("class", "other")
        sev = f.get("severity") if is_main else None
        rid = "security-review/%s" % cls
        score = SARIF_SCORE.get(sev, "3.0")
        rule = rules.setdefault(rid, {
            "id": rid,
            "name": cls,
            "shortDescription": {"text": cls},
            "properties": {"security-severity": score},
        })
        if float(score) > float(rule["properties"]["security-severity"]):
            rule["properties"]["security-severity"] = score
        text = f.get("title", "")
        if is_main and f.get("exploit"):
            text += " - " + norm(f["exploit"])[:300]
        if not is_main:
            text += " (needs manual verification: %s)" % norm(f.get("why_unproven", ""))[:200]
        res = {
            "ruleId": rid,
            "level": SARIF_LEVEL.get(sev, "note"),
            "message": {"text": text},
            "partialFingerprints": {"securityReview/v1": f.get("fingerprint", fingerprint(f))},
            "properties": {
                "confidence": f.get("confidence"),
                "bucket": f.get("bucket"),
                "security-severity": SARIF_SCORE.get(sev, "3.0"),
                "baseline": f.get("baseline"),
            },
        }
        if loc.get("file"):
            region = {"startLine": loc.get("start_line", 1)}
            if isinstance(loc.get("end_line"), int):
                region["endLine"] = loc["end_line"]
            res["locations"] = [{"physicalLocation": {
                "artifactLocation": {"uri": str(loc["file"]).replace("\\", "/")},
                "region": region}}]
        results.append(res)
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "security-review-skill", "informationUri": "https://github.com/MahmoudAlmasi/security-review-skill",
                                "rules": list(rules.values())}},
            "results": results,
        }],
    }


# ----------------------------------------------------------------------------- PR comments
def diff_lines(diff_text):
    """Map of file -> set of new-file line numbers that a PR review may comment on (RIGHT side).

    Uses the hunk header counts to know where each hunk ends, so lines of the next
    file header can never be mistaken for code.
    """
    result, cur = {}, None
    old_left = new_left = 0
    new_ln = 0
    for line in diff_text.splitlines():
        if old_left <= 0 and new_left <= 0:
            if line.startswith("+++ "):
                p = line[4:].strip()
                cur = None if p == "/dev/null" else (p[2:] if p.startswith("b/") else p)
                if cur:
                    result.setdefault(cur, set())
                continue
            m = re.match(r"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
            if m and cur:
                old_left = int(m.group(1)) if m.group(1) is not None else 1
                new_ln = int(m.group(2))
                new_left = int(m.group(3)) if m.group(3) is not None else 1
            continue
        if line.startswith("\\"):
            continue
        if line.startswith("-"):
            old_left -= 1
        elif line.startswith("+"):
            new_left -= 1
            result[cur].add(new_ln)
            new_ln += 1
        else:
            old_left -= 1
            new_left -= 1
            result[cur].add(new_ln)
            new_ln += 1
    return result


def comment_body(f):
    sev = (f.get("severity") or "").upper()
    parts = ["**%s - %s** (confidence: %s)" % (sev, neutralize(f.get("title", ""), 200), f.get("confidence"))]
    if f.get("exploit"):
        parts.append("**Exploit:** " + neutralize(f["exploit"]))
    if f.get("fix"):
        parts.append("**Fix:** " + neutralize(f["fix"]))
    if f.get("test"):
        parts.append("**Test:** " + neutralize(f["test"], 600))
    parts.append("`%s` - to accept this risk: `python3 sr.py accept %s --reason \"...\"`" % (
        f.get("fingerprint", "")[:16], f.get("fingerprint", "")))
    return "\n\n".join(parts)


def to_review(data, diff_text, sha=None):
    commentable = diff_lines(diff_text)
    inline, outside = [], []
    for f in data.get("findings", []):
        if f.get("bucket") != MAIN or f.get("status") == "accepted":
            continue
        loc = f.get("location") or {}
        path, line = str(loc.get("file", "")).replace("\\", "/"), loc.get("start_line")
        if path in commentable and line in commentable[path]:
            inline.append({"path": path, "line": line, "side": "RIGHT", "body": comment_body(f)})
        else:
            outside.append(f)
    s = data.get("summary", {})
    body = ["## Security review", ""]
    body.append("Main findings open: **%s**; accepted risks: %s; needs manual verification: %s." % (
        s.get("main_open", 0), s.get("main_accepted", 0), s.get("needs_manual_verification", 0)))
    if outside:
        body += ["", "Findings outside the changed lines:"]
        for f in outside:
            loc = f.get("location") or {}
            body.append("- **%s** %s - `%s:%s` (confidence: %s)" % (
                (f.get("severity") or "").upper(), neutralize(f.get("title", ""), 200),
                loc.get("file"), loc.get("start_line"), f.get("confidence")))
    if not inline and not outside:
        body += ["", "No provable findings in the changed code."]
    body += ["", "_Automated review; a clean result is not proof of safety._"]
    review = {"event": "COMMENT", "body": "\n".join(body), "comments": inline}
    if sha:
        review["commit_id"] = sha
    return review


# ----------------------------------------------------------------------------- gate
def gate(data, fail_on, min_conf, new_only):
    blockers = []
    for f in data.get("findings", []):
        if f.get("bucket") != MAIN or f.get("status") == "accepted":
            continue
        if sev_rank(f.get("severity")) < sev_rank(fail_on):
            continue
        if conf_rank(f.get("confidence")) < conf_rank(min_conf):
            continue
        if new_only and f.get("baseline") == "existing":
            continue
        blockers.append(f)
    return blockers


# ----------------------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(prog="sr.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("validate"); p.add_argument("findings"); p.add_argument("--root")
    p = sub.add_parser("check"); p.add_argument("findings"); p.add_argument("--root")
    p.add_argument("--accepted", default=os.path.join(DEFAULT_DIR, "accepted.json"))
    p.add_argument("--baseline", default=os.path.join(DEFAULT_DIR, "baseline.json"))
    p.add_argument("--out", default=os.path.join(DEFAULT_DIR, "findings.checked.json"))
    p = sub.add_parser("baseline-save"); p.add_argument("findings")
    p.add_argument("--baseline", default=os.path.join(DEFAULT_DIR, "baseline.json"))
    p = sub.add_parser("accept"); p.add_argument("fingerprint"); p.add_argument("--reason", required=True)
    p.add_argument("--expires"); p.add_argument("--days", type=int, default=90); p.add_argument("--by", default="")
    p.add_argument("--accepted", default=os.path.join(DEFAULT_DIR, "accepted.json"))
    p = sub.add_parser("sarif"); p.add_argument("checked"); p.add_argument("--include-nmv", action="store_true"); p.add_argument("--out")
    p = sub.add_parser("comments"); p.add_argument("checked"); p.add_argument("--diff", required=True); p.add_argument("--sha"); p.add_argument("--out")
    p = sub.add_parser("gate"); p.add_argument("checked")
    p.add_argument("--fail-on", default="high", choices=SEVERITIES)
    p.add_argument("--min-confidence", default="medium", choices=["medium", "high"])
    p.add_argument("--new-only", action="store_true")
    a = ap.parse_args(argv)

    def emit(text, out=None):
        if out:
            d = os.path.dirname(out)
            if d:
                os.makedirs(d, exist_ok=True)
            with open(out, "w", encoding="utf-8") as fh:
                fh.write(text)
        else:
            sys.stdout.write(text)

    if a.cmd == "validate":
        errors, warnings = validate(load_json(a.findings), a.root)
        for w in warnings:
            print("warning:", w)
        for e in errors:
            print("error:", e)
        print("valid" if not errors else "INVALID (%d error%s)" % (len(errors), "" if len(errors) == 1 else "s"))
        return 1 if errors else 0

    if a.cmd == "check":
        data, errors, warnings = check(load_json(a.findings), a.root, a.accepted, a.baseline)
        save_json(a.out, data)
        s = data["summary"]
        for w in warnings:
            print("warning:", w)
        for e in errors:
            print("error:", e)
        print("main: %d (open %d, accepted %d, acceptance expired %d); needs manual verification: %d" % (
            s["main"], s["main_open"], s["main_accepted"], s["acceptance_expired"], s["needs_manual_verification"]))
        if s["new_since_baseline"] is not None:
            print("new since baseline: %d" % s["new_since_baseline"])
        if s["fixed_since_baseline"]:
            print("fixed since baseline: %d" % len(s["fixed_since_baseline"]))
        print("written:", a.out)
        return 1 if errors else 0

    if a.cmd == "baseline-save":
        data = load_json(a.findings)
        fps = sorted({fingerprint(f) for f in data.get("findings", []) if isinstance(f, dict)})
        save_json(a.baseline, {"version": SCHEMA_VERSION, "created": today().isoformat(), "fingerprints": fps})
        print("baseline saved: %d fingerprints -> %s" % (len(fps), a.baseline))
        return 0

    if a.cmd == "accept":
        expires = a.expires or (today() + dt.timedelta(days=a.days)).isoformat()
        try:
            dt.date.fromisoformat(expires)
        except ValueError:
            print("error: --expires must be YYYY-MM-DD")
            return 2
        data = load_json(a.accepted) if os.path.isfile(a.accepted) else {"version": SCHEMA_VERSION, "accepted": []}
        data["accepted"] = [e for e in data["accepted"] if e.get("fingerprint") != a.fingerprint]
        data["accepted"].append({"fingerprint": a.fingerprint, "reason": a.reason, "expires": expires, "accepted_by": a.by})
        save_json(a.accepted, data)
        print("accepted %s until %s -> %s" % (a.fingerprint, expires, a.accepted))
        return 0

    if a.cmd == "sarif":
        emit(json.dumps(to_sarif(load_json(a.checked), a.include_nmv), indent=2) + "\n", a.out)
        return 0

    if a.cmd == "comments":
        with open(a.diff, encoding="utf-8", errors="replace") as fh:
            review = to_review(load_json(a.checked), fh.read(), a.sha)
        emit(json.dumps(review, indent=2, ensure_ascii=False) + "\n", a.out)
        return 0

    if a.cmd == "gate":
        blockers = gate(load_json(a.checked), a.fail_on, a.min_confidence, a.new_only)
        for f in blockers:
            loc = f.get("location") or {}
            print("blocking: [%s/%s] %s (%s:%s)" % (f.get("severity"), f.get("confidence"), f.get("title"), loc.get("file"), loc.get("start_line")))
        print("gate: FAIL (%d blocking)" % len(blockers) if blockers else "gate: pass")
        return 1 if blockers else 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
