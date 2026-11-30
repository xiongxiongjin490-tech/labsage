"""Generate three reproducible sample lab datasets (seed=42).

Run: python scripts/gen_sample_data.py
Output to labsage/data/:
  sample_iv.csv        Physics: I-V characteristic (Ohm's law, linear)
  sample_rt.csv        Physics: resistance-temperature characteristic (linear)
  sample_transfer.csv  Circuits / digital electronics: transfer characteristic (near-quadratic)
"""
from pathlib import Path

import numpy as np

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
rng = np.random.default_rng(42)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # 1. I-V characteristic: R = 100 ohm, I(mA) = U(V)/100*1000 = 10*U
    u = np.linspace(1, 10, 15)
    i = 10 * u + rng.normal(0, 0.6, size=u.size)
    np.savetxt(DATA_DIR / "sample_iv.csv",
               np.column_stack([u, i]), delimiter=",",
               header="U(V),I(mA)", comments="", fmt="%.4f")

    # 2. Resistance-temperature: R = R0(1+alpha*T), R0=100 ohm, alpha=0.004 /degC
    t = np.linspace(0, 100, 12)
    r = 100 * (1 + 0.004 * t) + rng.normal(0, 0.8, size=t.size)
    np.savetxt(DATA_DIR / "sample_rt.csv",
               np.column_stack([t, r]), delimiter=",",
               header="T(degC),R(ohm)", comments="", fmt="%.4f")

    # 3. Transfer characteristic (near-quadratic): Vo = 0.3*Vi^2 - 0.5*Vi + 0.5
    vi = np.linspace(0, 5, 14)
    vo = 0.3 * vi**2 - 0.5 * vi + 0.5 + rng.normal(0, 0.15, size=vi.size)
    np.savetxt(DATA_DIR / "sample_transfer.csv",
               np.column_stack([vi, vo]), delimiter=",",
               header="Vi(V),Vo(V)", comments="", fmt="%.4f")

    print(f"Sample data generated into {DATA_DIR}")


if __name__ == "__main__":
    main()
