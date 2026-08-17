"""
configs.py — Versioned simulation settings for Data Field Baseline Collection.

Every field in a given collection run uses exactly one config, referenced by
config_id. Do NOT mutate an existing entry once results exist under it —
add a new baseline_vN instead, so old results stay comparable to the settings
that produced them.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import DEFAULT_SETTINGS

# baseline_v1 = the project's existing DEFAULT_SETTINGS, unchanged. Same settings
# already used as the fallback for every alpha submission today (decay=0,
# neutralization=SUBINDUSTRY, truncation=0.08, unitHandling=VERIFY, nanHandling=OFF,
# pasteurization=ON). No baseline-specific tuning applied.
BASELINE_CONFIGS = {
    "baseline_v1": dict(DEFAULT_SETTINGS),
}

DEFAULT_CONFIG_ID = "baseline_v1"
