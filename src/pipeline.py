"""LabSage main pipeline: load -> clean -> fit -> plot -> LLM interpretation."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import numpy as np

from . import data_loader, fitter, plotter
from .config import BASE_DIR, get_api_key, load_config
from .llm_client import LabSageLLM

OUTPUT_DIR = BASE_DIR / "output"
LATEST_JSON = OUTPUT_DIR / "latest.json"


def _to_serializable(obj):
    """Convert NumPy types to JSON-serializable Python types."""
    if isinstance(obj, dict):
        return {k: _to_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_serializable(v) for v in obj]
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    return obj


def run(csv_path: str, config_path: str | None = None, labels: dict | None = None) -> dict:
    cfg = load_config(config_path)

    df_raw = data_loader.load_table(csv_path)
    df, clean_report = data_loader.clean(df_raw, cfg)

    # Auto-detected axis labels act as defaults; any labels supplied by the
    # caller (e.g. the web form) override them.
    detected = clean_report.get("detected", {})
    defaults = {
        "x_name": detected.get("x_name", ""),
        "unit_x": detected.get("unit_x", ""),
        "y_name": detected.get("y_name", ""),
        "unit_y": detected.get("unit_y", ""),
    }
    cfg["labels"].update({k: v for k, v in defaults.items() if v})
    if labels:
        cfg["labels"].update({k: v for k, v in labels.items() if v})

    x = df["x"].to_numpy(dtype=float)
    y = df["y"].to_numpy(dtype=float)
    fit_result = fitter.fit(x, y, cfg)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    fig_path = plotter.plot_fit(df, fit_result, cfg["labels"], OUTPUT_DIR / f"fig_{stamp}.png")

    llm = LabSageLLM(cfg, get_api_key(cfg))
    analysis = llm.analyze(fit_result, clean_report, cfg["labels"])

    chosen = fit_result["chosen"]
    labels = cfg["labels"]
    context = (
        f"Experiment: {labels.get('experiment') or 'Untitled experiment'}; "
        f"Fit: {chosen['equation']}, where y = {labels.get('y_name') or 'y'} "
        f"({labels.get('unit_y') or 'unit unknown'}) is regressed on "
        f"x = {labels.get('x_name') or 'x'} ({labels.get('unit_x') or 'unit unknown'}); "
        f"R²={chosen['r2']:.4f}; RMSE={chosen['rmse']:.4g}; "
        f"samples={fit_result['n_points']}."
    )

    result = {
        "meta": {
            "source_file": str(csv_path),
            "timestamp": stamp,
            "model": cfg["model"]["model_name"],
            "llm_mode": analysis["mode"],
        },
        "labels": cfg["labels"],
        "clean_report": clean_report,
        "fit": {
            "chosen": chosen,
            "candidates": fit_result["candidates"],
            "n_points": fit_result["n_points"],
        },
        "figure_path": str(fig_path),
        "analysis": analysis["text"],
        "context": context,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    LATEST_JSON.write_text(
        json.dumps(_to_serializable(result), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return result


def ask(question: str, config_path: str | None = None) -> str:
    """Answer a follow-up question based on the most recent run."""
    if not LATEST_JSON.exists():
        return "No experiment result is available yet. Please run `run` first."
    latest = json.loads(LATEST_JSON.read_text(encoding="utf-8"))
    cfg = load_config(config_path)
    llm = LabSageLLM(cfg, get_api_key(cfg))
    return llm.answer(question, latest.get("context", ""))
