"""LabSage web backend: upload lab data -> clean / fit / plot / interpret -> Q&A.

Run:
  cd labsage
  python web/app.py
  Open http://127.0.0.1:5000 in a browser.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename

# Add the labsage root to the import path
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
    file = request.files.get("file")
    sample = request.form.get("sample", "").strip()

    if file and file.filename:
        if not _allowed(file.filename):
            return jsonify({"error": "Only CSV / XLSX files are supported"}), 400
        safe_name = secure_filename(file.filename)
        tmp_path = Path(tempfile.mkdtemp(dir=UPLOAD_DIR)) / safe_name
        file.save(tmp_path)
    elif sample:
        # Built-in sample dataset, so reviewers can try the demo without a file.
        safe_name = secure_filename(sample)
        tmp_path = ROOT / "data" / safe_name
        if not tmp_path.exists() or not _allowed(safe_name):
            return jsonify({"error": "Sample dataset not found"}), 400
    else:
        return jsonify({"error": "No uploaded file detected"}), 400

    labels = {
        "experiment": request.form.get("experiment", ""),
        "x_name": request.form.get("x_name", ""),
        "y_name": request.form.get("y_name", ""),
        "unit_x": request.form.get("unit_x", ""),
        "unit_y": request.form.get("unit_y", ""),
    }

    try:
        result = pipeline.run(str(tmp_path), labels=labels)
    except Exception as e:  # Surface data-format / computation errors to the frontend
        return jsonify({"error": f"Analysis failed: {e}"}), 500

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
        return jsonify({"error": "Question is empty"}), 400
    answer = pipeline.ask(question)
    return jsonify({"answer": answer})


@app.route("/output/<path:filename>")
def output_file(filename):
    return send_from_directory(ROOT / "output", filename)


@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    # Default 127.0.0.1:5000 locally; hosting platforms inject HOST/PORT env vars.
    # Set DEBUG=1 to enable auto-reload for local debugging (never enable in production).
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("DEBUG", "") == "1"
    app.run(host=host, port=port, debug=debug)
