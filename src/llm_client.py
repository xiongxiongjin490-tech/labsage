"""LLM client: Doubao-Seed-2.0-mini (Volcengine Ark), provider-configurable.

- With API Key: online inference for result interpretation and Q&A.
- Without API Key: offline template mode so the pipeline never breaks.

All numeric computation is done by code; the model only interprets results
and answers questions. It must not recompute numbers.
Output language: English (for the English submission / demo video).
"""
from __future__ import annotations

import re
import time

import requests

SYSTEM_PROMPT = (
    "You are a rigorous teaching assistant for STEM lab courses, familiar with "
    "physics, circuits and digital electronics experiments. "
    "Answer in English. Base your answer only on the fitted results and data "
    "features provided; do not recompute numbers or invent values. "
    "The fit regresses the dependent variable y on the independent variable x; "
    "the slope is dy/dx, do not swap the axes. "
    "Be concise and use bullet points: explain the physical/engineering meaning "
    "of the fit, list likely error sources, and give improvement suggestions. "
    "Output plain text only: no markdown headings (#), no bold/asterisks, no LaTeX "
    "math delimiters; use plain short labels and lines starting with '-'. "
    "If the given information is insufficient, state what is missing."
)


def _clean_text(text: str) -> str:
    """Strip markdown/LaTeX markup so the plain text renders cleanly in the UI."""
    text = re.sub(r"^\s*#+\s*", "", text, flags=re.MULTILINE)  # heading hashes
    text = text.replace("\\(", "").replace("\\)", "")          # LaTeX delimiters
    text = text.replace("**", "")                              # bold markers
    text = re.sub(r"\^2", "²", text)                           # R^2 -> R²
    return text.strip()


class LabSageLLM:
    def __init__(self, cfg: dict, api_key: str):
        self.cfg = cfg["model"]
        self.api_key = api_key
        self.online = bool(api_key)

    # ---------- low-level request ----------
    def _chat(self, messages: list[dict]) -> str:
        payload = {
            "model": self.cfg["model_name"],
            "messages": messages,
            "temperature": self.cfg.get("temperature", 0.3),
            "max_tokens": self.cfg.get("max_tokens", 1024),
        }
        # Only providers that require the thinking field send it; the Ark
        # OpenAI-compatible endpoint omits it by default
        if self.cfg.get("send_thinking", True):
            payload["thinking"] = {"type": self.cfg.get("thinking", "disabled")}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        # 429 / 1305 mean platform overload: retry with limited exponential
        # backoff; if it still fails, fall back to the offline template upstream
        last_resp = None
        for attempt in range(3):
            resp = requests.post(
                self.cfg["base_url"], headers=headers, json=payload, timeout=30
            )
            if resp.status_code == 429:
                last_resp = resp
                time.sleep(2 * (attempt + 1))
                continue
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
        assert last_resp is not None
        last_resp.raise_for_status()

    # ---------- public API ----------
    def analyze(self, fit: dict, clean_report: dict, labels: dict) -> dict:
        chosen = fit["chosen"]
        user_content = (
            f"Experiment: {labels.get('experiment') or 'Untitled experiment'}\n"
            f"Independent variable: {labels.get('x_name') or 'x'} "
            f"({labels.get('unit_x') or 'unit unknown'}); "
            f"Dependent variable: {labels.get('y_name') or 'y'} "
            f"({labels.get('unit_y') or 'unit unknown'}); "
            f"Valid samples: {fit['n_points']}\n"
            f"Cleaning: duplicates removed {clean_report.get('duplicates_removed', 0)}, "
            f"missing removed {clean_report.get('missing_removed', 0)}, "
            f"outliers flagged {len(clean_report.get('outliers', []))}\n"
            f"Selected fit: {chosen['equation']}\n"
            f"R² = {chosen['r2']:.4f}; RMSE = {chosen['rmse']:.4g}\n"
            f"Candidate fits: "
            + "; ".join(f"deg {c['degree']}: R²={c['r2']:.4f}" for c in fit["candidates"])
            + "\nPlease give an interpretation, likely error sources and improvement suggestions."
        )
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

        if not self.online:
            return {"mode": "offline", "text": _clean_text(self._offline_analysis(chosen, fit))}
        try:
            return {"mode": "online", "text": _clean_text(self._chat(messages))}
        except Exception as e:
            return {"mode": "fallback", "text": _clean_text(f"(Online call failed: {e})\n" + self._offline_analysis(chosen, fit))}

    def answer(self, question: str, context: str) -> str:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Summary of this experiment:\n{context}"},
            {"role": "assistant", "content": "Understood the experiment results."},
            {"role": "user", "content": question},
        ]
        if not self.online:
            env_name = self.cfg.get("api_key_env", "ARK_API_KEY")
            return _clean_text("[Offline mode] No API Key configured; online Q&A is unavailable. "
                    f"Set {env_name} to ask questions based on this run.")
        try:
            return _clean_text(self._chat(messages))
        except Exception as e:
            return _clean_text(f"(Q&A call failed: {e})")

    # ---------- offline template ----------
    @staticmethod
    def _offline_analysis(chosen: dict, fit: dict) -> str:
        r2 = chosen["r2"]
        if r2 >= 0.95:
            quality = "The fit is strong; the selected model explains the trend well."
        elif r2 >= 0.8:
            quality = "The fit is moderate; there is some scatter, check the experimental conditions."
        else:
            quality = "The fit is weak; the model may not be suitable, check the data or try another model."
        return (
            "[Offline template interpretation, no LLM call]\n"
            f"1. Fit equation: {chosen['equation']}; R² = {r2:.4f}, RMSE = {chosen['rmse']:.4g}.\n"
            f"2. {quality}\n"
            "3. Common error sources: instrument precision and reading error, contact "
            "resistance / loose wiring, ambient temperature drift, random noise.\n"
            "4. Suggestions: add more sampling points, repeat measurements and average, "
            "check instrument range, record environmental conditions."
        )
