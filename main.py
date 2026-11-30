"""LabSage command-line entry point.

Usage:
  python main.py run data/sample_iv.csv --experiment "I-V characteristic" \
      --x-name "Voltage" --unit-x "V" --y-name "Current" --unit-y "mA"
  python main.py ask "What does the slope of this curve represent?"
"""
from __future__ import annotations

import argparse

from src import pipeline


def _build_labels(args) -> dict:
    return {
        "experiment": args.experiment or "",
        "x_name": args.x_name or "",
        "y_name": args.y_name or "",
        "unit_x": args.unit_x or "",
        "unit_y": args.unit_y or "",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="LabSage: a data-analysis agent for STEM lab courses")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Run the full analysis pipeline once")
    p_run.add_argument("csv", help="Lab data file path (CSV/XLSX)")
    p_run.add_argument("--experiment", default="")
    p_run.add_argument("--x-name", default="")
    p_run.add_argument("--y-name", default="")
    p_run.add_argument("--unit-x", default="")
    p_run.add_argument("--unit-y", default="")

    p_ask = sub.add_parser("ask", help="Ask a question based on the most recent result")
    p_ask.add_argument("question", help="Your question")

    args = parser.parse_args()

    if args.command == "run":
        result = pipeline.run(args.csv, labels=_build_labels(args))
        print("=" * 60)
        print(f"Experiment: {result['labels'].get('experiment') or 'Untitled experiment'}")
        print(f"Samples: raw {result['clean_report']['rows_raw']} -> "
              f"valid {result['clean_report']['rows_clean']}; "
              f"outliers flagged {len(result['clean_report'].get('outliers', []))}")
        chosen = result["fit"]["chosen"]
        print(f"Fit: {chosen['equation']}")
        print(f"R² = {chosen['r2']:.4f}    RMSE = {chosen['rmse']:.4g}")
        print(f"Figure: {result['figure_path']}")
        print("-" * 60)
        print(f"Interpretation ({result['meta']['llm_mode']}):")
        print(result["analysis"])
    else:
        print(pipeline.ask(args.question))


if __name__ == "__main__":
    main()
