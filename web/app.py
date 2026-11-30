"""LabSage Web 后端：上传实验数据 → 清洗/拟合/出图/解读 → 在线答疑。

运行：
  cd labsage
  python web/app.py
  浏览器打开 http://127.0.0.1:5000
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename

# 把 labsage 根目录加入导入路径
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import pipeline  # noqa: E402

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB
ALLOWED_SUFFIX = {".csv", ".xlsx", ".xls"}
UPLOAD_DIR = ROOT / "output" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def _allowed(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_SUFFIX


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/run", methods=["POST"])
def api_run():
    if "file" not in request.files:
        return jsonify({"error": "未检测到上传文件"}), 400
    file = request.files["file"]
    if not file.filename or not _allowed(file.filename):
        return jsonify({"error": "仅支持 CSV / XLSX 文件"}), 400

    labels = {
        "experiment": request.form.get("experiment", ""),
        "x_name": request.form.get("x_name", ""),
        "y_name": request.form.get("y_name", ""),
        "unit_x": request.form.get("unit_x", ""),
        "unit_y": request.form.get("unit_y", ""),
    }

    safe_name = secure_filename(file.filename)
    tmp_path = Path(tempfile.mkdtemp(dir=UPLOAD_DIR)) / safe_name
    file.save(tmp_path)

    try:
        result = pipeline.run(str(tmp_path), labels=labels)
    except Exception as e:  # 数据格式/计算错误统一回传前端
        return jsonify({"error": f"分析失败：{e}"}), 500

    chosen = result["fit"]["chosen"]
    return jsonify({
        "labels": result["labels"],
        "clean_report": result["clean_report"],
        "fit": {
            "equation": chosen["equation"],
            "r2": chosen["r2"],
            "rmse": chosen["rmse"],
            "degree": chosen["degree"],
            "n_points": result["fit"]["n_points"],
        },
        "figure_url": "/output/" + Path(result["figure_path"]).name,
        "analysis": result["analysis"],
        "llm_mode": result["meta"]["llm_mode"],
        "context": result["context"],
    })


@app.route("/api/ask", methods=["POST"])
def api_ask():
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "问题为空"}), 400
    answer = pipeline.ask(question)
    return jsonify({"answer": answer})


@app.route("/output/<path:filename>")
def output_file(filename):
    return send_from_directory(ROOT / "output", filename)


@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    # 本地默认 127.0.0.1:5000；托管平台通过 HOST/PORT 环境变量注入
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    app.run(host=host, port=port, debug=False)
