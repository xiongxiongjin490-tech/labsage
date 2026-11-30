"""曲线拟合与误差指标计算。

拟合、R²、RMSE 全部由 numpy/scipy 完成并给出确定性数值；
大模型不参与计算，只解读这里产出的结果。
"""
from __future__ import annotations

import numpy as np


def _fmt(v: float) -> str:
    """把系数格式化为简洁字符串。"""
    if abs(v) < 1e-4:
        v = 0.0
    return f"{v:.4g}"


def _equation(degree: int, coef: np.ndarray) -> str:
    """coef 为 polyfit 由高次到低次的系数。"""
    if degree == 1:
        k, b = coef
        sign = "+" if b >= 0 else "−"
        return f"y = {_fmt(k)}·x {sign} {_fmt(abs(b))}"
    a, b, c = coef
    parts = [f"{_fmt(a)}·x²"]
    parts.append(("+" if b >= 0 else "−") + f" {_fmt(abs(b))}·x")
    parts.append(("+" if c >= 0 else "−") + f" {_fmt(abs(c))}")
    return "y = " + " ".join(parts)


def _r2(y: np.ndarray, yhat: np.ndarray) -> float:
    ss_res = float(np.sum((y - yhat) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    if ss_tot == 0:
        return float("nan")
    return 1 - ss_res / ss_tot


def fit(x: np.ndarray, y: np.ndarray, cfg: dict) -> dict:
    """在一次到 max_degree 多项式中选择最合适的拟合。"""
    fit_cfg = cfg.get("fit", {})
    max_degree = int(fit_cfg.get("max_degree", 2))
    r2_good = float(fit_cfg.get("linear_r2_good", 0.95))
    improve_th = float(fit_cfg.get("r2_improve_threshold", 0.02))

    candidates: list[dict] = []
    for degree in range(1, max_degree + 1):
        coef = np.polyfit(x, y, degree)
        yhat = np.polyval(coef, x)
        candidates.append(
            {
                "degree": degree,
                "coef": coef.tolist(),
                "equation": _equation(degree, coef),
                "r2": _r2(y, yhat),
                "rmse": float(np.sqrt(np.mean((y - yhat) ** 2))),
            }
        )

    linear = candidates[0]
    best = max(candidates, key=lambda c: c["r2"])

    # 若线性已足够好，且二次提升不明显，优先保留线性（物理含义更清晰）
    chosen = linear
    if not (linear["r2"] >= r2_good and best["r2"] - linear["r2"] < improve_th):
        chosen = best

    # 用于绘图的平滑曲线
    x_grid = np.linspace(float(x.min()), float(x.max()), 200)
    y_grid = np.polyval(np.array(chosen["coef"]), x_grid)

    return {
        "chosen": chosen,
        "candidates": candidates,
        "x_grid": x_grid.tolist(),
        "y_grid": y_grid.tolist(),
        "n_points": int(len(x)),
    }
