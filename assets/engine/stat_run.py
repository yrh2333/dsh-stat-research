#!/usr/bin/env python3
"""Stat-research engine runner: CLI, manifest, charts, and template dispatch."""

import argparse
import hashlib
import json
import os
import platform
import sys
sys.dont_write_bytecode = True

from datetime import datetime, timezone

import numpy as np
import pandas as pd
import scipy

from common import HAS_SCIPY, fail, package_version, read_data, sha256_file

_ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_ENGINE_DIR, "templates"))

import anova  # noqa: E402
import association  # noqa: E402
import descriptive  # noqa: E402
import factorial  # noqa: E402
import groups  # noqa: E402
import pairwise  # noqa: E402
import regression  # noqa: E402

METHODS = {
    "descriptive": descriptive.describe,
    "t_test": lambda df, p, a: groups.two_group(df, p, a, True),
    "welch_t": lambda df, p, a: groups.two_group(df, p, a, False),
    "paired_t": groups.paired_t,
    "mann_whitney": groups.mann_whitney,
    "wilcoxon": groups.wilcoxon,
    "correlation": association.correlation,
    "one_way_anova": anova.one_way_anova,
    "welch_anova": anova.welch_anova,
    "anova": factorial.anova_factorial,
    "pairwise": pairwise.pairwise,
    "ols": regression.ols,
    "logit": regression.logit,
    "poisson": regression.poisson,
    "did": regression.did,
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out")
    ap.add_argument("--fig-dir")
    ap.add_argument("--no-figures", action="store_true")
    ap.add_argument("--seed", type=int, default=20261203)
    args = ap.parse_args()

    with open(args.plan, "r", encoding="utf-8") as f:
        plan = json.load(f)
    method = plan.get("method")
    if method not in METHODS:
        fail("METHOD_NOT_IN_REGISTRY", f"unsupported method: {method}")
    params = plan.get("parameters") or {}
    alpha = float(params.get("alpha", 0.05))
    df = read_data(args.data)
    estimates, diagnostics, n = METHODS[method](df, params, alpha)

    result = {
        "method": method,
        "n": int(n),
        "estimates": estimates,
        "diagnostics": diagnostics,
        "warnings": [],
        "seed": args.seed,
        "engine": {
            "language": "python",
            "version": platform.python_version(),
            "packages": {
                "numpy": np.__version__,
                "pandas": pd.__version__,
                "scipy": scipy.__version__ if HAS_SCIPY else None,
                "statsmodels": package_version("statsmodels"),
            },
        },
        "data_sha256": sha256_file(args.data),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    if args.out and not args.no_figures:
        try:
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from charts import make_charts

            fig_dir = args.fig_dir or os.path.join(
                os.path.dirname(os.path.abspath(args.out)), "figures"
            )
            result["figures"] = make_charts(method, df, params, result, fig_dir, alpha)
        except Exception as exc:  # charts are optional
            result["warnings"].append({"code": "CHARTS_FAILED", "message": str(exc)})

    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(payload + "\n")
        manifest = {
            "data_sha256": result["data_sha256"],
            "fit_sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest(),
            "engine_sha256": sha256_file(os.path.abspath(__file__)),
            "method": method,
            "seed": args.seed,
            "created_at": result["created_at"],
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": result["engine"]["packages"],
            "artifacts": [
                {"path": os.path.abspath(args.out),
                 "sha256": hashlib.sha256(payload.encode("utf-8")).hexdigest()},
                *[{"path": item["path"], "caption": item.get("caption", "")}
                  for item in result.get("figures", [])],
            ],
        }
        manifest_path = os.path.join(os.path.dirname(os.path.abspath(args.out)), "manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
            f.write("\n")
    else:
        print(payload)


if __name__ == "__main__":
    main()