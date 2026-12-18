import json
import sys
from pathlib import Path

from traceguard.live_adapter import evaluate_live_report


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/evaluate_live_report.py <live-report.json>")
    report_path = Path(sys.argv[1])
    report = json.loads(report_path.read_text(encoding="utf-8"))
    evaluation = evaluate_live_report(report)
    output_path = report_path.with_name(f"evaluation-{report.get('run_id', 'latest')}.json")
    output_path.write_text(json.dumps(evaluation, indent=2), encoding="utf-8")
    print("EVALUATION_REPORT:", output_path.resolve())
    print("METRICS:", json.dumps(evaluation["metrics"], sort_keys=True))
    for item in evaluation["evaluations"]:
        print(
            f"{item['label']}: {item['verdict']} "
            f"(evidence_complete={item['evidence_complete']})"
        )


if __name__ == "__main__":
    main()
