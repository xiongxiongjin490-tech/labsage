"""生成三类示例实验数据（可复现，seed=42）。

运行：python scripts/gen_sample_data.py
输出到 labsage/data/：
  sample_iv.csv        物理：伏安特性（欧姆定律，线性）
  sample_rt.csv        物理：电阻-温度特性（线性）
  sample_transfer.csv  电路/数电：传输特性（近二次）
"""
from pathlib import Path

import numpy as np

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
rng = np.random.default_rng(42)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # 1. 伏安特性：R = 100 Ω，I(mA) = U(V)/100*1000 = 10·U
    u = np.linspace(1, 10, 15)
    i = 10 * u + rng.normal(0, 0.6, size=u.size)
    np.savetxt(DATA_DIR / "sample_iv.csv",
               np.column_stack([u, i]), delimiter=",",
               header="U(V),I(mA)", comments="", fmt="%.4f")

    # 2. 电阻-温度特性：R = R0(1+αT)，R0=100 Ω，α=0.004 /℃
    t = np.linspace(0, 100, 12)
    r = 100 * (1 + 0.004 * t) + rng.normal(0, 0.8, size=t.size)
    np.savetxt(DATA_DIR / "sample_rt.csv",
               np.column_stack([t, r]), delimiter=",",
               header="T(℃),R(Ω)", comments="", fmt="%.4f")

    # 3. 传输特性（近二次）：Vo = 0.3·Vi² - 0.5·Vi + 0.5
    vi = np.linspace(0, 5, 14)
    vo = 0.3 * vi**2 - 0.5 * vi + 0.5 + rng.normal(0, 0.15, size=vi.size)
    np.savetxt(DATA_DIR / "sample_transfer.csv",
               np.column_stack([vi, vo]), delimiter=",",
               header="Vi(V),Vo(V)", comments="", fmt="%.4f")

    print(f"示例数据已生成到 {DATA_DIR}")


if __name__ == "__main__":
    main()
