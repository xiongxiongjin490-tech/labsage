"""LabSage 命令行入口。

用法：
  python main.py run data/sample_iv.csv --experiment "伏安特性" \
      --x-name "电压" --unit-x "V" --y-name "电流" --unit-y "mA"
  python main.py ask "这条曲线的斜率代表什么？"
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
    parser = argparse.ArgumentParser(description="LabSage 理工科实验数据智能体")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="跑一次完整分析流程")
    p_run.add_argument("csv", help="实验数据文件路径（CSV/XLSX）")
    p_run.add_argument("--experiment", default="")
    p_run.add_argument("--x-name", default="")
    p_run.add_argument("--y-name", default="")
    p_run.add_argument("--unit-x", default="")
    p_run.add_argument("--unit-y", default="")

    p_ask = sub.add_parser("ask", help="基于最近一次结果答疑")
    p_ask.add_argument("question", help="你的问题")

    args = parser.parse_args()

    if args.command == "run":
        result = pipeline.run(args.csv, labels=_build_labels(args))
        print("=" * 60)
        print(f"实验：{result['labels'].get('experiment') or '未命名实验'}")
        print(f"样本：原始 {result['clean_report']['rows_raw']} 条 → "
              f"有效 {result['clean_report']['rows_clean']} 条；"
              f"异常点 {len(result['clean_report'].get('outliers', []))} 个")
        chosen = result["fit"]["chosen"]
        print(f"拟合：{chosen['equation']}")
        print(f"R² = {chosen['r2']:.4f}    RMSE = {chosen['rmse']:.4g}")
        print(f"图：{result['figure_path']}")
        print("-" * 60)
        print(f"解读（{result['meta']['llm_mode']}）：")
        print(result["analysis"])
    else:
        print(pipeline.ask(args.question))


if __name__ == "__main__":
    main()
