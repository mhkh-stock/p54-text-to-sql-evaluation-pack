"""Rebuild everything deterministically, then verify (P54 SAMPLE).

Order: generate SAMPLE data -> build SQLite DB -> evaluate all SQL ->
summary/CSVs/SQL files/charts -> workbook -> PDF -> checks -> record
the check count in the summary -> checks again (now also verifying the
recorded count). Safe to re-run; outputs are overwritten identically.
"""
import json
from pathlib import Path

import build_outputs
import build_report
import build_workbook
import checks
import generate_data

ROOT = Path(__file__).resolve().parent.parent


def main():
    print("data:", generate_data.generate())
    summary, _ = build_outputs.build()
    print("workbook:", build_workbook.build().name)
    print("report:", build_report.build().name)
    passed, total, failures = checks.run_checks()
    print(f"checks: {passed}/{total}")
    for f in failures:
        print("FAIL:", f)
    if failures:
        raise SystemExit(1)
    summary_path = ROOT / "outputs" / "evaluation_summary_SAMPLE.json"
    summary = json.loads(summary_path.read_text())
    summary["verification_checks"] = total
    summary_path.write_text(json.dumps(summary, indent=2) + "\n")
    # Report embeds summary numbers; rebuild so it stays in sync, then
    # final verification including the recorded check count.
    build_report.build()
    passed, total, failures = checks.run_checks()
    print(f"final checks: {passed}/{total}")
    for f in failures:
        print("FAIL:", f)
    if failures:
        raise SystemExit(1)
    print(f"accuracy {summary['execution_accuracy_before_pct']}% -> "
          f"{summary['execution_accuracy_after_pct']}% "
          f"({summary['candidate_pass_before']}/{summary['questions']} -> "
          f"{summary['corrected_pass_after']}/{summary['questions']})")


if __name__ == "__main__":
    main()
