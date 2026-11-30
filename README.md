# LabSage · A Data-Analysis Agent for STEM Lab Courses (Prototype)

> Entry: Hong Kong AI Agent Challenge ("Agents in Action")
> Team: NantongX | Reference No.: OC-SS-1036 | Track: Open Challenge – Student Stream
> Member: Pan Qihang (Automation, team lead) | Advisor: none
> Repository: https://github.com/xiongxiongjin490-tech/labsage

For university physics, circuit and digital-electronics lab courses: upload raw lab data, and the agent automatically cleans it, fits curves, plots results, runs error analysis, interprets conclusions, and supports follow-up Q&A based on the current run.

## Design Principles
- **Computation is done by code; the model only interprets.** Cleaning, fitting, R² and RMSE are all computed deterministically by pandas / NumPy / SciPy. The LLM only translates results into conclusions, explains likely error sources and answers questions, to avoid numeric hallucination.
- **Swappable model.** Model name, endpoint and key are all in config; switching models only changes the config.
- **Runs offline.** Without an API key it falls back to template mode, so the pipeline never breaks and the demo skeleton can be built first.

## Repository Layout
```
labsage/
├── main.py              # Command-line entry point
├── config.example.json  # Config template (copy to config.json to edit)
├── .env.example         # API key template (copy to .env)
├── requirements.txt
├── data/                # Sample lab data (synthetic, reproducible)
├── output/              # Generated fit figures and latest.json
├── scripts/gen_sample_data.py
├── web/
│   ├── app.py           # Flask backend
│   └── templates/index.html
└── src/
    ├── config.py        # Config / environment variable loading
    ├── data_loader.py   # Reading, cleaning, outlier flagging
    ├── fitter.py        # Polynomial fitting, R², RMSE
    ├── plotter.py       # Plotting
    ├── llm_client.py    # LLM client (Doubao-Seed-2.0-mini, with offline fallback)
    └── pipeline.py      # Main orchestration
```

## Installation
```bash
cd labsage
pip install -r requirements.txt
```

## Configure the LLM (Volcengine Ark · Doubao-Seed-2.0-mini)
1. Enable Doubao-Seed-2.0-mini and create an API key in the Volcengine Ark console: https://console.volcengine.com/ark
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

### Option 1: Web UI (recommended for the demo)
```bash
cd labsage
python web/app.py
# Open http://127.0.0.1:5000 in a browser
```
The page supports: uploading CSV/XLSX, entering the experiment name and axis units, viewing the fit plot and metrics, reading the interpretation, and multi-turn Q&A.

### Option 2: Command line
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
- **LLM**: Doubao-Seed-2.0-mini on Volcengine Ark; Model ID `doubao-seed-2-0-mini-260428`, endpoint `ark.cn-beijing.volces.com/api/v3`.
- **Open-source libraries**: Python 3.12, pandas, NumPy, SciPy, Matplotlib, Requests (see `requirements.txt` for versions).
- **Data**: Samples are program-generated teaching data; any real course data used later will be public teaching or anonymized data only.
- **Pre-existing**: data-processing prototype, campus score calculator; **added during the competition**: Agent orchestration, tool-chain integration, conclusion interpretation and Q&A.

## Online Demo
- This repo is a Flask backend plus a single-page frontend. It must be deployed on a Python-capable hosting platform, with the `ARK_API_KEY` environment variable configured in the platform dashboard (the key is not committed to the repo or exposed to the frontend).
- The online Demo link will be filled in after hosting deployment.

## To Be Added
- Real lab data samples and user-testing records;
- Online Demo hosting link;
- Final version numbers for the model and open-source libraries.
