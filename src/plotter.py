"""Plot the fitted result."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # Headless backend for environments without a display
import matplotlib.pyplot as plt
import numpy as np

# Font and minus-sign rendering (English UI; DejaVu Sans is enough, keep CJK as fallback)
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Noto Sans CJK SC"]
plt.rcParams["axes.unicode_minus"] = False


def plot_fit(df, fit_result: dict, labels: dict, out_path: str | Path) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    x, y = df["x"].to_numpy(), df["y"].to_numpy()
    chosen = fit_result["chosen"]

    fig, ax = plt.subplots(figsize=(7.2, 4.8), dpi=150)
    ax.scatter(x, y, color="#2b6cb0", s=36, zorder=3, label="Lab data")
    ax.plot(
        fit_result["x_grid"],
        fit_result["y_grid"],
        color="#e07a5f",
        linewidth=2,
        zorder=2,
        label="Fit curve",
    )

    x_label = labels.get("x_name") or "x"
    y_label = labels.get("y_name") or "y"
    if labels.get("unit_x"):
        x_label += f" ({labels['unit_x']})"
    if labels.get("unit_y"):
        y_label += f" ({labels['unit_y']})"
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.set_title(labels.get("experiment") or "Lab data fit")

    info = f"{chosen['equation']}\nR² = {chosen['r2']:.4f}    RMSE = {chosen['rmse']:.4g}"
    ax.text(
        0.03, 0.97, info,
        transform=ax.transAxes, va="top", ha="left",
        fontsize=10, bbox=dict(boxstyle="round,pad=0.4", fc="#f7fafc", ec="#cbd5e0"),
    )
    ax.legend(loc="lower right")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)
    return out_path
