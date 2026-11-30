# LabSage · A Data-Analysis Agent for STEM Lab Courses

> Entry: Hong Kong AI Agent Challenge ("Agents in Action")
> Team: NantongX | Reference No.: OC-SS-1036 | Track: Open Challenge – Student Stream
> Member: Pan Qihang (Automation, team lead) | Advisor: none
> Repository: https://github.com/xiongxiongjin490-tech/labsage

For university physics, circuit and digital-electronics lab courses: upload raw lab
data, and the agent automatically cleans it, fits curves, plots results, runs error
analysis, interprets conclusions, and supports follow-up Q&A based on the current run.

## Quick Start

### Online demo (reviewers)
- Live demo: <https://labsage.onrender.com> (free instance; first visit may cold-start and take ~50s).
- Without uploading any file, pick a built-in sample on the page and click **Load sample** to see the full flow.

### Run locally in one click
- **Windows:** double-click `start.bat`. It creates the virtual environment, installs
  dependencies on the first run, starts the server and opens the browser.
- **macOS / Linux:** run `bash start.sh` from the project folder.

Then open <http://127.0.0.1:5000> (the script opens it automatically).

## Features
- **Tolerant table input.** Reads CSV / XLSX; sniffs encoding (UTF-8, GBK, Latin-1)
  and delimiter (comma, semicolon, tab, whitespace); skips leading title/note rows;
  parses units embedded in headers such as `I(mA)`, `Current/mA` or `T(degC)`.
- **Automatic column recognition.** Matches headers against English/Chinese keywords
  (voltage, current, resistance, temperature, input/output, time, …) to assign the
  independent (x) and dependent (y) columns; falls back to the first two numeric
  columns. Detected names and units are pre-filled in the form and can be edited.
- **One-click samples.** Three built-in teaching datasets are available from the
  dropdown, so the demo works without preparing a file.
- **Dropdown presets.** Common experiment names, axis variables and units are
  selectable from a list; free text is still allowed for custom cases.
- **Transparent cleaning.** The result panel shows the recognised columns, valid
  sample count, duplicates removed, missing values removed and outliers flagged.
- **Deterministic computation, model-only interpretation.** Cleaning, fitting,
  R² and RMSE are computed by pandas / NumPy / SciPy; the LLM only explains results
  and answers questions, which avoids numeric hallucination.
- **Offline fallback.** Without an API key the pipeline still runs on a built-in
  template, so the demo skeleton never breaks.

## Design Principles
- **Computation is done by code; the model only interprets.** The LLM translates
  results into conclusions, lists likely error sources and answers questions.
- **Swappable model.** Model name, endpoint and key are all in config; switching
  models only changes the config.
- **Runs offline.** Missing the key falls back to template mode.

## Repository Layout
```
labsage/
├── start.bat            # Windows one-click launcher
├── start.sh             # macOS / Linux one-click launcher
├── main.py              # Command-line entry point
├── config.example.json  # Config template (copy to config.json to edit)
├── .env.example         # API key template (copy to .env)
├── requirements.txt
├── Procfile / runtime.txt
├── data/                # Sample lab data (synthetic, reproducible)
├── output/              # Generated fit figures and latest.json (not committed)
├── scripts/gen_sample_data.py
├── web/
│   ├── app.py           # Flask backend
│   └── templates/index.html
└── src/
    ├── config.py        # Config / environment variable loading
    ├── data_loader.py   # Encoding/delimiter sniffing, column & unit detection, cleaning
    ├── fitter.py        # Polynomial fitting, R², RMSE
    ├── plotter.py       # Plotting
    ├── llm_client.py    # LLM client (Doubao-Seed-2.0-mini, with offline fallback)
    └── pipeline.py      # Main orchestration
```

## Configuration

### Install dependencies (only needed if you do not use the launcher)
```bash
cd labsage
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### Configure the LLM (Volcengine Ark · Doubao-Seed-2.0-mini)
1. Enable Doubao-Seed-2.0-mini and create an API key in the Volcengine Ark console:
   <https://console.volcengine.com/ark>
2. Copy the env template and fill in the key:
   ```bash
   cp .env.example .env
   # Edit .env and set ARK_API_KEY=your_key
   ```
3. Config lives in `config.json` (copied from `config.example.json`):
   - `model.model_name`: `doubao-seed-2-0-mini-260428`
   - `model.base_url`: `https://ark.cn-beijing.volces.com/api/v3/chat/completions`
   - Leaving the key empty runs offline template mode.

## Run

### Web UI (recommended for the demo)
```bash
python web/app.py
# Open http://127.0.0.1:5000 in a browser
```
The page supports: uploading CSV/XLSX or picking a built-in sample, selecting or
editing experiment name and axis units, viewing the fit plot, metrics and cleaning
report, reading the interpretation, and multi-turn Q&A.

### Command line
```bash
# Generate sample data (already provided in the repo; optional)
python scripts/gen_sample_data.py

# Run a full analysis
python main.py run data/sample_iv.csv \
    --experiment "I-V characteristic (R ≈ 100 ohm)" \
    --x-name "Voltage" --unit-x "V" \
    --y-name "Current" --unit-y "mA"

# Ask a question based on the most recent result
python main.py ask "What does the slope of this curve represent?"
```

## Sample Datasets
| File | Experiment type | Expected fit |
|---|---|---|
| `data/sample_iv.csv` | I-V characteristic (Ohm's law) | Linear, slope ≈ 1/R |
| `data/sample_rt.csv` | Resistance-temperature characteristic | Linear, slope ≈ R₀α |
| `data/sample_transfer.csv` | Transfer characteristic | Near-quadratic polynomial |

## Originality & Resource Disclosure (for the submission deck)
- **LLM**: Doubao-Seed-2.0-mini on Volcengine Ark; Model ID
  `doubao-seed-2-0-mini-260428`, endpoint `ark.cn-beijing.volces.com/api/v3`.
- **Open-source libraries**: Python 3.12, pandas, NumPy, SciPy, Matplotlib,
  Requests (see `requirements.txt` for versions).
- **Data**: Samples are program-generated teaching data; any real course data used
  later will be public teaching or anonymized data only.
- **Pre-existing**: data-processing prototype, campus score calculator; **added
  during the competition**: Agent orchestration, tool-chain integration, conclusion
  interpretation and Q&A.

## Online Hosting Notes
The live demo is deployed on Render (Free instance, Frankfurt): source from this repo,
build `pip install -r requirements.txt`, start `gunicorn web.app:app --workers 1
--timeout 60`, health check `/healthz`. The `ARK_API_KEY` is stored as a Render
environment variable (not committed to the repo or exposed to the frontend). Static-only
hosting (e.g. GitHub Pages) cannot run the Flask backend, fitting or key management.
Free instances spin down after inactivity; the first request after idle may take ~50s.

## To Be Added
- Real lab data samples and user-testing records;
- Final version numbers for the model and open-source libraries.
