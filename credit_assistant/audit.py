"""Keeps a record of every prompt and output in logs/audit.jsonl, one JSON object per line."""
import json
from datetime import datetime, timezone
from pathlib import Path

LOG_PATH = Path(__file__).resolve().parents[1] / "logs" / "audit.jsonl"


def log_generation(output_type: str, model: str, prompt: str, output: dict) -> None:
    LOG_PATH.parent.mkdir(exist_ok=True)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "output_type": output_type,
        "model": model,
        "prompt": prompt,
        "output": output,
    }
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
