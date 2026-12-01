"""Standalone Reporter CLI: query the Log Server and optionally export results."""
import argparse
from pathlib import Path
from src.reporter import fetch_snapshot, build_reference_model, analyze_snapshot
from src.export import safe_csv
from src.detection import evaluate

def main():
    parser = argparse.ArgumentParser(description="Analyze the local Log Server snapshot")
    parser.add_argument("--export", action="store_true", help="Save local exports/log_report.csv")
    args = parser.parse_args()
    try:
        source = fetch_snapshot()
        result = analyze_snapshot(source, build_reference_model())
    except (ValueError, TypeError, OverflowError) as exc:
        parser.exit(1, f"Reporter failed: {exc}\n")
    print(f"Raw events: {len(source)}; windows: {len(result)}; alerts: {int(result.hybrid_alert.sum())}")
    print(result.severity.value_counts().to_string())
    if "label" in result:
        try:
            print(evaluate(result).to_string(index=False))
        except ValueError:
            print("Evaluation requires both valid label classes.")
    if args.export:
        path = Path("exports/log_report.csv")
        try:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(safe_csv(result))
        except OSError:
            parser.exit(1, "Unable to write local report.\n")
        print(f"Saved {path}")

if __name__ == "__main__":
    main()
