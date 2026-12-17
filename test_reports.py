#!/usr/bin/env python3
"""Summarise fresh Surefire/Failsafe XML and compare test identity/outcome multisets."""
import argparse
import collections
import json
import pathlib
import sys
import xml.etree.ElementTree as ET

STATUSES = ("passed", "failed", "error", "skipped", "flaky")
REPORT_DIRS = ("surefire-reports", "failsafe-reports")


def tag(element):
    return element.tag.rsplit("}", 1)[-1]


def key_string(parts):
    return json.dumps(parts, ensure_ascii=False, separators=(",", ":"))


def test_status(case):
    signals = {tag(child) for child in case}
    if "error" in signals:
        return "error"
    if "failure" in signals:
        return "failed"
    if "skipped" in signals:
        return "skipped"
    if signals & {"flakyFailure", "flakyError", "rerunFailure", "rerunError"}:
        return "flaky"
    return "passed"


def snapshot(args):
    root = pathlib.Path(args.root).resolve()
    if not root.is_dir():
        raise ValueError(f"Not a directory: {root}")
    paths = set()
    for path in root.rglob("TEST-*.xml"):
        if path.parent.name in REPORT_DIRS and path.parent.parent.name == "target":
            paths.add(path.resolve())
    for report_dir in args.report_dir:
        directory = (root / report_dir).resolve()
        if not directory.is_dir():
            raise ValueError(f"Report directory not found: {directory}")
        paths.update(path.resolve() for path in directory.glob("TEST-*.xml"))
    included, stale, problems = [], [], []
    identities = collections.defaultdict(collections.Counter)
    counts = collections.Counter()
    class_durations = collections.defaultdict(float)
    for path in sorted(paths):
        try:
            label = str(path.relative_to(root))
        except ValueError:
            label = str(path)
        if args.since is not None and path.stat().st_mtime < args.since:
            stale.append(label)
            continue
        try:
            doc = ET.parse(path).getroot()
            if tag(doc) not in {"testsuite", "testsuites"}:
                raise ValueError("Unexpected report root")
            if path.parent.name in REPORT_DIRS and path.parent.parent.name == "target":
                module = str(path.parent.parent.parent.relative_to(root))
                runner = path.parent.name
            else:
                module = str(path.parent.relative_to(root)) if path.is_relative_to(root) else str(path.parent)
                runner = "custom-report-dir"
            included.append(label)
            for case in doc.iter():
                if tag(case) != "testcase":
                    continue
                cls = case.get("classname")
                name = case.get("name")
                if not cls or not name:
                    problems.append(f"{label}: testcase missing classname or name")
                    continue
                status = test_status(case)
                identity = key_string([module, runner, cls, name])
                identities[identity][status] += 1
                counts[status] += 1
                try:
                    duration = float(case.get("time", "0"))
                    if not (0 <= duration < float("inf")):
                        raise ValueError()
                    class_durations[key_string([module, runner, cls])] += duration
                except ValueError:
                    problems.append(f"{label}: invalid testcase duration")
        except (ET.ParseError, OSError, ValueError) as exc:
            problems.append(f"{label}: {exc}")
    total = sum(counts.values())
    if total == 0:
        problems.append("No executed or skipped testcase elements found; snapshot is invalid.")
    payload = {
        "format": 1,
        "report_files": included,
        "ignored_stale_files": stale,
        "since_epoch": args.since,
        "freshness_note": "Timestamp filter only; reports must come from the intended run."
        if args.since is not None else "Freshness not checked; use a fresh report directory or --since.",
        "problems": problems,
        "counts": {**{status: counts[status] for status in STATUSES}, "total": total},
        "identities": dict(sorted((key, dict(counter)) for key, counter in identities.items())),
        "duplicate_identity_count": sum(sum(counter.values()) > 1 for counter in identities.values()),
        "sum_testcase_seconds_not_wall_time": round(sum(class_durations.values()), 6),
        "slowest_classes": [
            {"module_runner_class": json.loads(key), "sum_testcase_seconds": round(value, 6)}
            for key, value in sorted(class_durations.items(), key=lambda item: (-item[1], item[0]))[:20]
        ],
    }
    output = pathlib.Path(args.out)
    if output.exists():
        raise ValueError(f"Output already exists: {output}; choose a new file")
    with output.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")
    print(json.dumps({key: value for key, value in payload.items() if key != "identities"}, indent=2))
    return 2 if problems else 0


def compare(args):
    baseline = json.loads(pathlib.Path(args.baseline).read_text(encoding="utf-8"))
    candidate = json.loads(pathlib.Path(args.candidate).read_text(encoding="utf-8"))
    for label, data in (("baseline", baseline), ("candidate", candidate)):
        if data.get("format") != 1 or data.get("problems") or not data.get("identities"):
            raise ValueError(f"{label} snapshot is invalid or incomplete")
    a, b = baseline["identities"], candidate["identities"]
    added = sorted(b.keys() - a.keys())
    removed = sorted(a.keys() - b.keys())
    changed = [
        {"identity": json.loads(key), "baseline": a[key], "candidate": b[key]}
        for key in sorted(a.keys() & b.keys()) if a[key] != b[key]
    ]
    result = {
        "baseline_counts": baseline["counts"],
        "candidate_counts": candidate["counts"],
        "identity_outcome_multisets_match": not (added or removed or changed),
        "candidate_failed_error_or_flaky": sum(candidate["counts"][s] for s in ("failed", "error", "flaky")),
        "added_identities": [json.loads(key) for key in added],
        "removed_identities": [json.loads(key) for key in removed],
        "changed_identity_outcomes_or_multiplicity": changed,
        "note": "Identity/outcome comparison only. Verify freshness, coverage, assertions, execution contract, teardown, artifacts and all required gates separately.",
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if added or removed or changed or result["candidate_failed_error_or_flaky"] else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    snap = commands.add_parser("snapshot", help="Capture report identities and timings")
    snap.add_argument("root", help="Repository root")
    snap.add_argument("--report-dir", action="append", default=[], help="Additional report directory, relative to repo or absolute; repeat as needed")
    snap.add_argument("--since", type=float, help="Ignore files last modified before this epoch timestamp")
    snap.add_argument("--out", required=True, help="New JSON output file")
    diff = commands.add_parser("compare", help="Compare two snapshots")
    diff.add_argument("baseline")
    diff.add_argument("candidate")
    args = parser.parse_args()
    try:
        return snapshot(args) if args.command == "snapshot" else compare(args)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
