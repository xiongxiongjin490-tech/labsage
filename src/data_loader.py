"""Lab data loading and cleaning.

Reads CSV / XLSX with tolerant encoding and delimiter detection, identifies
the independent (x) and dependent (y) columns from keywords or column order,
parses units embedded in headers (e.g. ``I(mA)``), deduplicates, coerces to
numeric, drops missing values, and flags outliers with the IQR rule.

All statistical decisions are made here; the LLM only interprets results and
does not compute anything.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd


# Keyword tables for recognising the x / y role of a column header.
# Matched case-insensitively against the normalised header text.
X_KEYWORDS = [
    "voltage", "volt", "vi", "vin", "input", "time", "t",
    "frequency", "freq", "自变量", "电压", "时间", "输入",
]
Y_KEYWORDS = [
    "current", "resistance", "res", "vo", "vout", "output",
    "temperature", "temp", "因变量", "电流", "电阻", "输出", "温度",
]

# Short symbol -> human-readable axis name, for nicer plot labels.
ALIAS = {
    "u": "Voltage", "v": "Voltage", "vi": "Voltage", "vin": "Voltage",
    "i": "Current",
    "r": "Resistance", "res": "Resistance", "resistance": "Resistance",
    "t": "Temperature", "temp": "Temperature", "temperature": "Temperature",
    "vo": "Output voltage", "vout": "Output voltage", "output": "Output voltage",
}

# Chinese header -> English axis name (the submission UI/output are English).
CN_ALIAS = {
    "电压": "Voltage", "电流": "Current", "电阻": "Resistance",
    "温度": "Temperature", "时间": "Time", "输入": "Input voltage",
    "输出": "Output voltage",
}

_ENCODINGS = ("utf-8-sig", "utf-8", "gbk", "latin1")
_UNIT_RE = re.compile(r"[\(\[\{\/,]\s*([^\)\]\}\/]+)\s*[\)\]\}]?")


def _norm(text: str) -> str:
    """Lower-case and strip non-alphanumeric / CJK characters for matching."""
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]", "", str(text).lower())


def _split_header(col: str) -> tuple[str, str]:
    """Split a header like ``I(mA)`` / ``Current/mA`` into (name, unit)."""
    s = str(col).strip()
    m = _UNIT_RE.search(s)
    unit = ""
    name = s
    if m:
        candidate = m.group(1).strip()
        # The captured unit should be short and mostly symbol-like.
        if len(candidate) <= 12 and not re.search(r"[一-鿿]{2,}", candidate):
            unit = candidate
            name = (s[:m.start()] + s[m.end():]).strip(" /,_-")
    return name, unit


def _split_row(line: str, delim: str) -> list[str]:
    if delim == r"\s+":
        return line.split()
    return [c.strip() for c in line.split(delim)]


def _numeric_ratio(cells: list[str]) -> float:
    if not cells:
        return 0.0
    ok = 0
    for c in cells:
        try:
            float(str(c).strip())
            ok += 1
        except ValueError:
            pass
    return ok / len(cells)


def _read_csv_smart(path: Path) -> pd.DataFrame:
    """Read a CSV with encoding, delimiter and leading-title-row sniffing."""
    raw = path.read_bytes()
    text = None
    last_err: Exception | None = None
    for enc in _ENCODINGS:
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError as e:
            last_err = e
    if text is None:
        raise ValueError(f"Cannot decode the CSV file: {last_err}")

    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise ValueError("The file is empty.")

    # Sniff the delimiter from the most common non-space candidate, falling
    # back to whitespace when every sample row splits into >=2 even chunks.
    delim = ","
    for cand in (";", "\t", ","):
        if any(cand in ln for ln in lines[:5]):
            delim = cand
            break
    else:
        counts = [len(ln.split()) for ln in lines[:5]]
        if counts and min(counts) >= 2 and len(set(counts)) == 1:
            delim = r"\s+"

    rows = [_split_row(ln, delim) for ln in lines]

    # Locate the header: the first row with >=2 cells whose following rows are
    # mostly numeric. This skips leading title / note rows.
    header_idx = 0
    for i, row in enumerate(rows):
        following = rows[i + 1:i + 4]
        if len(row) >= 2 and following and all(_numeric_ratio(r) >= 0.8 for r in following):
            header_idx = i
            break

    columns = [c.strip() for c in rows[header_idx]]
    data = rows[header_idx + 1:]
    return pd.DataFrame(data, columns=columns)


def load_table(path: str | Path) -> pd.DataFrame:
    """Read a table file based on its suffix."""
    path = Path(path)
    if path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(path)
    return _read_csv_smart(path)


def _role_score(header_norm: str, keywords: list[str]) -> int:
    """Count how many keywords match the normalised header."""
    return sum(1 for kw in keywords if kw in header_norm)


def _detect_columns(df: pd.DataFrame, cfg: dict) -> dict:
    """Identify x/y columns and parse labels.

    Returns a dict with raw column names and inferred axis labels. Explicit
    config columns win; otherwise keyword matching on headers; otherwise the
    first two numeric columns; otherwise the first two columns.
    """
    explicit_x = cfg.get("columns", {}).get("x") or ""
    explicit_y = cfg.get("columns", {}).get("y") or ""

    parsed = {str(c): _split_header(c) for c in df.columns}
    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    pool = numeric_cols or list(df.columns)

    x_col = y_col = ""
    if explicit_x and explicit_y and explicit_x in df.columns and explicit_y in df.columns:
        x_col, y_col = explicit_x, explicit_y
    else:
        scored_x = sorted(
            pool, key=lambda c: _role_score(_norm(c), X_KEYWORDS), reverse=True
        )
        scored_y = sorted(
            pool, key=lambda c: _role_score(_norm(c), Y_KEYWORDS), reverse=True
        )
        if scored_x:
            x_col = scored_x[0]
        if scored_y:
            y_col = next((c for c in scored_y if c != x_col), "")
        if not y_col and len(pool) >= 2:
            y_col = next((c for c in pool if c != x_col), pool[1])
        if not x_col and pool:
            x_col = pool[0]

    if not x_col or not y_col:
        raise ValueError("Not enough data columns to identify independent and dependent variables.")

    def _english(name: str) -> str:
        if _norm(name) in ALIAS:
            return ALIAS[_norm(name)]
        return CN_ALIAS.get(name, name)

    x_name, unit_x = parsed.get(x_col, (str(x_col), ""))
    y_name, unit_y = parsed.get(y_col, (str(y_col), ""))
    x_name = _english(x_name)
    y_name = _english(y_name)

    return {
        "x_col": str(x_col),
        "y_col": str(y_col),
        "x_name": x_name,
        "y_name": y_name,
        "unit_x": unit_x,
        "unit_y": unit_y,
        "raw_columns": [str(c) for c in df.columns],
    }


def clean(df: pd.DataFrame, cfg: dict) -> tuple[pd.DataFrame, dict]:
    """Clean the data and return (cleaned DataFrame, cleaning report)."""
    report: dict = {"rows_raw": len(df)}
    detected = _detect_columns(df, cfg)
    x_col, y_col = detected["x_col"], detected["y_col"]
    report["x_col"], report["y_col"] = x_col, y_col
    report["detected"] = detected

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
    if cfg.get("clean", {}).get("flag_outlier", True) and len(work) >= 4:
        q1, q3 = work["y"].quantile([0.25, 0.75])
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        mask = (work["y"] < lo) | (work["y"] > hi)
        report["outliers"] = work.index[mask].tolist()
        report["outlier_bounds"] = [round(float(lo), 4), round(float(hi), 4)]

    report["rows_clean"] = len(work)
    work = work.reset_index(drop=True)
    return work, report
