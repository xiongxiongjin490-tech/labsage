"""实验数据读取与清洗。

职责：读入 CSV / XLSX，识别自变量列 x 与因变量列 y，去重、数值化、
处理缺失值，并用 IQR 规则标记（或剔除）异常值。所有统计性判断在这里完成，
大模型只负责解读，不做计算。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def load_table(path: str | Path) -> pd.DataFrame:
    """按后缀读取表格文件。"""
    path = Path(path)
    if path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        df = pd.read_csv(path)
    return df


def _detect_columns(df: pd.DataFrame, cfg: dict) -> tuple[str, str]:
    """返回 (x 列名, y 列名)。配置优先，否则取前两个数值列。"""
    x_col = cfg.get("columns", {}).get("x") or ""
    y_col = cfg.get("columns", {}).get("y") or ""
    if x_col and y_col and x_col in df.columns and y_col in df.columns:
        return x_col, y_col

    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    if len(numeric_cols) >= 2:
        return numeric_cols[0], numeric_cols[1]
    if len(df.columns) >= 2:
        return df.columns[0], df.columns[1]
    raise ValueError("数据列不足两列，无法识别自变量与因变量。")


def clean(df: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, dict]:
    """清洗数据并返回 (清洗后 DataFrame, 清洗报告)。"""
    report: dict = {"rows_raw": len(df)}
    x_col, y_col = _detect_columns(df, cfg)
    report["x_col"], report["y_col"] = x_col, y_col

    work = df[[x_col, y_col]].copy()
    work.columns = ["x", "y"]

    # 去重
    if cfg.get("clean", {}).get("drop_duplicates", True):
        before = len(work)
        work = work.drop_duplicates()
        report["duplicates_removed"] = before - len(work)

    # 数值化，无法转换的记为缺失
    work["x"] = pd.to_numeric(work["x"], errors="coerce")
    work["y"] = pd.to_numeric(work["y"], errors="coerce")
    before = len(work)
    work = work.dropna(subset=["x", "y"])
    report["missing_removed"] = before - len(work)

    # IQR 异常值标记（默认只标记不剔除，避免误删真实实验拐点）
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
