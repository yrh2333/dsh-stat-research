"""Shared imports and helpers for stat-research engine templates."""

import hashlib
import importlib.metadata
import json
import math
import sys

import numpy as np
import pandas as pd

try:
    import scipy
    from scipy import stats

    HAS_SCIPY = True
except Exception:  # pragma: no cover
    scipy = None
    stats = None
    HAS_SCIPY = False

try:
    import statsmodels.api as sm
    import statsmodels.stats.api as sms
    from statsmodels.stats.outliers_influence import variance_inflation_factor

    HAS_SM = True
except Exception:  # pragma: no cover
    sm = None
    sms = None
    variance_inflation_factor = None
    HAS_SM = False

def fail(code, message):
    print(json.dumps({"error": {"code": code, "message": message}}, ensure_ascii=False))
    sys.exit(2)

def need_scipy():
    if not HAS_SCIPY:
        fail("ENGINE_MISSING", "scipy is required for this method; run with `uv run --with scipy` or install it")

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def read_data(path):
    low = path.lower()
    try:
        if low.endswith(".csv"):
            return pd.read_csv(path)
        if low.endswith(".tsv"):
            return pd.read_csv(path, sep="\t")
        if low.endswith(".parquet"):
            return pd.read_parquet(path)
        if low.endswith((".xlsx", ".xls")):
            return pd.read_excel(path)
        if low.endswith(".dta"):
            return pd.read_stata(path)
        if low.endswith(".sav"):
            return pd.read_spss(path)
    except Exception as exc:
        fail("READ_FAILED", f"{path}: {exc}")
    fail("UNSUPPORTED_FORMAT", f"unsupported data format: {path}")

def require(df, name):
    if name not in df.columns:
        fail("MISSING_COLUMN", f"column not found: {name}")

def as_numeric(series, name):
    out = pd.to_numeric(series, errors="coerce")
    if out.notna().sum() == 0:
        fail("NOT_NUMERIC", f"column has no numeric values: {name}")
    return out

def finite(values, name):
    arr = np.asarray(values, dtype=float)
    if not np.all(np.isfinite(arr)):
        fail("NON_FINITE", f"non-finite values in {name}")
    return arr

def diag(test, stat=None, p=None, verdict="info", **extra):
    item = {"test": test, "verdict": verdict}
    if stat is not None:
        item["stat"] = float(stat)
    if p is not None:
        item["p"] = float(p)
    item.update(extra)
    return item

def shapiro(values, label):
    need_scipy()
    arr = finite(values, label)
    if len(arr) < 3:
        return diag(f"shapiro_{label}", verdict="skipped", reason="n<3")
    if len(arr) > 5000:
        return diag(f"shapiro_{label}", verdict="skipped", reason="n>5000")
    stat, p = stats.shapiro(arr)
    return diag(f"shapiro_{label}", stat, p, "pass" if p >= 0.05 else "warn")


def package_version(name):
    try:
        return importlib.metadata.version(name)
    except Exception:
        return None
