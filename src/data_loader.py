"""Lab data loading and cleaning.

Reads CSV / XLSX, detects the independent (x) and dependent (y) columns,
deduplicates, coerces to numeric, drops missing values, and flags outliers
with the IQR rule. All statistical decisions are made here; the LLM only
interprets results and does not compute anything.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def load_table(path: str | Path) -> pd.DataFrame:
    """Read a table file based on its suffix."""
    path = Path(path)
    if path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        df = pd.read_csv(path)
    return df


def _detect_columns(df: pd.DataFrame, cfg: dict) -> tuple[str, str]:
    """Return (x column name, y column name). Config takes priority; otherwise
    fall back to the first two numeric columns."""
    x_col = cfg.get("columns", {}).get("x") or ""
    y_col = cfg.get("columns", {}).get("y") or ""
    if x_col and y_col and x_col in df.columns and y_col in df.columns:
        return x_col, y_col

    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    if len(numeric_cols) >= 2:
        return numeric_cols[0], numeric_cols[1]
    if len(df.columns) >= 2:
        return df.columns[0], df.columns[1]
    raise ValueError("Not enough data columns to identify independent and dependent variables.")


def clean(df: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, dict]:
    """Clean the data and return (cleaned DataFrame, cleaning report)."""
    report: dict = {"rows_raw": len(df)}
    x_col, y_col = _detect_columns(df, cfg)
    report["x_col"], report["y_col"] = x_col, y_col

    work = df[[x_col, y_col]].copy()
    work.columns = ["x", "y"]

    # Remove duplicate rows
    if cfg.get("clean", {}).get("drop_duplicates", True):
        before = len(work)
        work = work.drop_duplicates()
        report["duplicates_removed"] = before - len(work)

    # Coerce to numeric; non-convertible values become missing
    work["x"] = pd.to_numeric(work["x"], errors="coerce")
    work["y"] = pd.to_numeric(work["y"], errors="coerce")
    before = len(work)
    work = work.dropna(subset=["x", "y"])
    report["missing_removed"] = before - len(work)

    # IQR outlier flagging (flag only by default, to avoid deleting real
    # experimental turning points)
    report["outliers"] = []
    if cfg.get("clean", {}).get("flag_outlier", True):
        q1, q3 = work["y"].quantile([0.25, 0.75])
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        mask = (work["y"] < lo) | (work["y"] > hi)
        report["outliers"] = work.index[mask].tolist()
        report["outlier_bounds"] = [round(float(lo), 4), round(float(hi), 4)]

    report["rows_clean"] = len(work)
    work = work.reset_index(drop=True)
    return work, report
