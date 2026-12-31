"""Smoke tests on synthetic data (local SQLite) plus a feature-leakage guard."""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, inspect

from frp.features import BALANCE_DERIVED_FEATURES, build_features

ROOT = Path(__file__).resolve().parents[1]


def _env(tmp_path):
    return {
        **os.environ,
        "DATA_DIR": str(tmp_path / "data"),
        "MODELS_DIR": str(tmp_path / "models"),
        "FIGURES_DIR": str(tmp_path / "figs"),
        "PYTHONPATH": str(ROOT / "src"),
        "RAW_CSV": "", "DATABASE_URL": "", "AZURE_SQL_SERVER": "", "MAX_STEP": "",
    }


def _run(tmp_path, feature_set):
    r = subprocess.run(
        [sys.executable, "-m", "frp.run_all", "--synthetic", "--rows", "30000", "--feature-set", feature_set],
        env=_env(tmp_path), capture_output=True, text=True, cwd=ROOT,
    )
    assert r.returncode == 0, r.stdout + r.stderr


def test_strict_features_have_no_balance_columns():
    df = pd.DataFrame({
        "amount": [10.0, 20.0], "step": [1, 2], "oldbalance_orig": [100.0, 50.0],
        "newbalance_orig": [90.0, 0.0], "oldbalance_dest": [0.0, 5.0], "newbalance_dest": [10.0, 25.0],
        "dest_is_merchant": [0, 1], "type_name": ["TRANSFER", "PAYMENT"],
    })
    strict = build_features(df, "strict")
    assert not set(BALANCE_DERIVED_FEATURES) & set(strict.columns)
    full = build_features(df, "full")
    assert set(BALANCE_DERIVED_FEATURES) <= set(full.columns)


def test_pipeline_end_to_end_strict(tmp_path):
    _run(tmp_path, "strict")
    q = json.loads((tmp_path / "data/curated/quality_report.json").read_text())
    assert q["rows_rejected"] > 0 and q["rows_clean"] > 0
    meta = json.loads((tmp_path / "models/train_meta.json").read_text())
    assert meta["feature_set"] == "strict"
    assert not set(BALANCE_DERIVED_FEATURES) & set(meta["features"])
    m = json.loads((tmp_path / "models/test_metrics.json").read_text())
    assert np.isfinite(m["pr_auc"])
    eng = create_engine(f"sqlite:///{tmp_path / 'data' / 'frp_local.db'}")
    tables = set(inspect(eng).get_table_names())
    assert {"fact_transactions", "fact_alerts", "threshold_metrics",
            "segment_metrics", "model_metrics", "data_quality"} <= tables
    assert (tmp_path / "figs" / "shap_global_importance.png").exists()


def test_full_feature_set_shows_leakage_gap(tmp_path):
    """On synthetic data the balance artefacts make `full` look far better: that gap is the leak."""
    _run(tmp_path, "full")
    m = json.loads((tmp_path / "models/test_metrics.json").read_text())
    assert m["feature_set"] == "full" and m["pr_auc"] > 0.5
