import json
import os
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "system": {
        "version": "3.2-FIDUSYS-OMNI-STRATIFIED",
        "environment": "production",
        "database_file": "chrono_state.db",
        "manifest_file": "state_manifest.json",
        "dead_letter_file": "dead_letter.json",
    },
    "bounds": {
        "journal_compaction_threshold": 500,
        "journal_history_keep": 100,
        "telemetry_ring_buffer_size": 256,
        "probe_timeout_ms": 5000,
        "debounce_window_ms": 250,
        "prereq_confidence_min": 0.7,
        "target_confidence_min": 0.75,
    },
    "confidence_weights": {
        "measured": 1.0,
        "user_declared": 0.8,
        "inferred": 0.6,
        "external": 0.4,
        "doubt_floor": 0.3,
    },
}


def load_config() -> dict[str, Any]:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg_path = os.path.join(base_dir, "config.json")
    cfg = {
        k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULT_CONFIG.items()
    }
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            for section, values in loaded.items():
                if isinstance(values, dict) and isinstance(cfg.get(section), dict):
                    cfg[section].update(values)
                else:
                    cfg[section] = values
        except Exception:
            pass
    return cfg


def get_bounds() -> dict[str, Any]:
    return load_config()["bounds"]


def get_confidence_weights() -> dict[str, float]:
    return load_config()["confidence_weights"]
