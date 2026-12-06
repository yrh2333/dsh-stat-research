"""Golden tests for the stat-research engine.

Run with the Python interpreter that has the engine dependencies:

    python test/golden.py
    DSH_STAT_PYTHON=/path/to/python node test/run.mjs

Each test writes a small fixture into a temporary directory, runs the packaged
engine, and compares key numbers with fixed expected values or known truths.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "assets" / "engine" / "stat_run.py"

CEMENT = """mixing_technique,tensile_strength_lb_per_in2
1,3129
1,3000
1,2865
1,2890
2,3200
2,3300
2,2975
2,3150
3,2800
3,2900
3,2985
3,3050
4,2600
4,2700
4,2600
4,2765
"""

FACTORIAL_56 = """pressure,temperature,yield
200,150,90.4
200,150,90.2
215,150,90.7
215,150,90.6
230,150,90.2
230,150,90.4
200,160,90.1
200,160,90.3
215,160,90.5
215,160,90.6
230,160,89.9
230,160,90.1
200,170,90.5
200,170,90.7
215,170,90.8
215,170,90.9
230,170,90.4
230,170,90.1
"""

FACTORIAL_516 = """row,col,value
1,1,36
1,2,39
1,3,36
1,4,32
2,1,18
2,2,20
2,3,22
2,4,20
3,1,30
3,2,37
3,3,33
3,4,34
"""

FACTORIAL_62 = """A,B,C,life
-1,-1,-1,22
-1,-1,-1,31
-1,-1,-1,25
1,-1,-1,32
1,-1,-1,43
1,-1,-1,29
-1,1,-1,35
-1,1,-1,34
-1,1,-1,50
1,1,-1,55
1,1,-1,47
1,1,-1,46
-1,-1,1,44
-1,-1,1,45
-1,-1,1,38
1,-1,1,40
1,-1,1,37
1,-1,1,36
-1,1,1,60
-1,1,1,50
-1,1,1,54
1,1,1,39
1,1,1,41
1,1,1,47
"""


def make_groups():
    rng = np.random.default_rng(20261203)
    # Match the fixture generator's draw order: paired pre/post first, then groups.
    _ = rng.normal(50, 10, 40)
    _ = rng.normal(3, 5, 40)
    frames = []
    for name, mean, sd in [("A", 10, 1), ("B", 12, 3), ("C", 9, 6)]:
        frames.append(pd.DataFrame({"group": name, "value": rng.normal(mean, sd, 30).round(4)}))
    return pd.concat(frames, ignore_index=True)


def make_paired():
    rng = np.random.default_rng(20261203)
    n = 40
    pre = rng.normal(50, 10, n)
    post = pre + rng.normal(3, 5, n)
    rows = []
    for i in range(n):
        rows.append({"id": i + 1, "condition": "pre", "score": round(float(pre[i]), 4)})
        rows.append({"id": i + 1, "condition": "post", "score": round(float(post[i]), 4)})
    return pd.DataFrame(rows)


def make_poisson():
    rng = np.random.default_rng(20261203)
    n = 500
    x1 = rng.normal(0, 1, n)
    x2 = rng.uniform(-1, 1, n)
    exposure = rng.uniform(0.5, 2.0, n)
    eta = 0.2 + 0.5 * x1 - 0.3 * x2
    count = rng.poisson(exposure * np.exp(eta))
    return pd.DataFrame({"x1": x1, "x2": x2, "exposure": exposure, "count": count})


def make_did():
    rng = np.random.default_rng(20261203)
    n = 400
    treated = rng.integers(0, 2, n)
    post = rng.integers(0, 2, n)
    region = rng.integers(1, 21, n)
    outcome = 1 + 2 * treated + 1 * post + 3 * treated * post + rng.normal(0, 2, n)
    return pd.DataFrame({
        "id": np.arange(1, n + 1), "region": region,
        "treated": treated, "post": post, "outcome": outcome.round(4),
    })


class EngineCase(unittest.TestCase):
    def run_engine(self, method, params, data, name):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            csv_path = tmp_path / f"{name}.csv"
            if isinstance(data, pd.DataFrame):
                data.to_csv(csv_path, index=False)
            else:
                csv_path.write_text(data, encoding="utf-8")
            plan_path = tmp_path / f"{name}.json"
            out_path = tmp_path / f"{name}-fit.json"
            plan_path.write_text(json.dumps({"method": method, "parameters": params}), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ENGINE), "--plan", str(plan_path),
                 "--data", str(csv_path), "--out", str(out_path), "--no-figures"],
                capture_output=True, text=True, encoding="utf-8",
            )
            if result.returncode != 0:
                return json.loads(result.stdout)
            return json.loads(out_path.read_text(encoding="utf-8"))

    def assert_closish(self, actual, expected, tolerance=1e-6):
        self.assertLessEqual(abs(actual - expected), tolerance, f"{actual} != {expected}")


class GoldenTests(EngineCase):
    def test_01_one_way_anova(self):
        fit = self.run_engine("one_way_anova", {
            "outcome": "tensile_strength_lb_per_in2",
            "group": "mixing_technique", "alpha": 0.05,
        }, CEMENT, "cement")
        self.assert_closish(fit["estimates"][0]["f"], 12.728107492613294)
        self.assert_closish(fit["estimates"][0]["p"], 0.0004887151309914457)

    def test_02_t_test(self):
        fit = self.run_engine("t_test", {
            "outcome": "tensile_strength_lb_per_in2",
            "group": "mixing_technique", "group_a": "1", "group_b": "2",
        }, CEMENT, "cement-t")
        estimate = fit["estimates"][0]
        self.assert_closish(estimate["estimate"], -185.25)
        self.assert_closish(estimate["p"], 0.087588976111597)

    def test_03_welch_t(self):
        fit = self.run_engine("welch_t", {
            "outcome": "tensile_strength_lb_per_in2",
            "group": "mixing_technique", "group_a": "1", "group_b": "2",
        }, CEMENT, "cement-welch")
        self.assert_closish(fit["estimates"][0]["p"], 0.08826556706782868)

    def test_04_paired_t(self):
        fit = self.run_engine("paired_t", {
            "outcome": "score", "pair_id": "id", "group": "condition",
        }, make_paired(), "paired")
        estimate = fit["estimates"][0]
        self.assertEqual(estimate["n_pairs"], 40)
        self.assertGreater(estimate["estimate"], 2)
        self.assertLess(estimate["estimate"], 4)
        self.assertLess(estimate["p"], 0.01)

    def test_05_mann_whitney(self):
        fit = self.run_engine("mann_whitney", {
            "outcome": "value", "group": "group", "group_a": "A", "group_b": "B",
        }, make_groups(), "groups")
        self.assert_closish(fit["estimates"][0]["p"], 0.005084221723644086, 1e-10)

    def test_06_wilcoxon(self):
        fit = self.run_engine("wilcoxon", {
            "outcome": "score", "pair_id": "id", "group": "condition",
        }, make_paired(), "paired-w")
        self.assert_closish(fit["estimates"][0]["p"], 0.0003364373387739761, 1e-10)

    def test_07_correlation(self):
        rng = np.random.default_rng(7)
        x = np.arange(1, 31, dtype=float)
        y = 2 * x + rng.normal(0, 2, len(x))
        fit = self.run_engine("correlation", {"x": "x", "y": "y"},
                              pd.DataFrame({"x": x, "y": y}), "corr")
        self.assertGreater(fit["estimates"][0]["estimate"], 0.95)

    def test_08_welch_anova(self):
        fit = self.run_engine("welch_anova", {
            "outcome": "value", "group": "group",
        }, make_groups(), "groups-wa")
        self.assert_closish(fit["estimates"][0]["f"], 5.043887250778795)
        self.assert_closish(fit["estimates"][0]["p"], 0.010738144019490248)

    def test_09_ols(self):
        rng = np.random.default_rng(11)
        x = rng.normal(0, 1, 200)
        y = 1 + 2 * x + rng.normal(0, 0.5, 200)
        fit = self.run_engine("ols", {"outcome": "y", "predictors": ["x"]},
                              pd.DataFrame({"x": x, "y": y}), "ols")
        slope = [item for item in fit["estimates"] if item["term"] == "x"][0]
        self.assert_closish(slope["estimate"], 2, 0.2)

    def test_10_logit(self):
        rng = np.random.default_rng(13)
        x = rng.normal(0, 1, 400)
        p = 1 / (1 + np.exp(-(-0.2 + 1.0 * x)))
        y = rng.binomial(1, p)
        fit = self.run_engine("logit", {"outcome": "y", "predictors": ["x"]},
                              pd.DataFrame({"x": x, "y": y}), "logit")
        coefficient = [item for item in fit["estimates"] if item["term"] == "x"][0]
        self.assert_closish(coefficient["estimate"], 1.0, 0.35)

    def test_11_poisson(self):
        fit = self.run_engine("poisson", {
            "outcome": "count", "predictors": ["x1", "x2"], "exposure": "exposure",
        }, make_poisson(), "poisson")
        irr = {item["term"]: item["irr"] for item in fit["estimates"]}
        self.assert_closish(irr["x1"], np.exp(0.5), 0.2)

    def test_12_did(self):
        fit = self.run_engine("did", {
            "outcome": "outcome", "treated": "treated", "post": "post", "cluster": "region",
        }, make_did(), "did")
        att = [item for item in fit["estimates"] if item["term"] == "treated:post"][0]
        self.assert_closish(att["estimate"], 3, 0.3)

    def test_13_descriptive(self):
        fit = self.run_engine("descriptive", {"outcome": "tensile_strength_lb_per_in2", "group": "mixing_technique"}, CEMENT, "cement-desc")
        first = fit["estimates"][0]
        self.assertEqual(first["term"], "1")
        self.assertEqual(first["n"], 4)
        self.assert_closish(first["mean"], 2971.0, 1e-9)

    def test_14_pairwise_lsd(self):
        fit = self.run_engine("pairwise", {
            "outcome": "tensile_strength_lb_per_in2",
            "group": "mixing_technique", "posthoc": "lsd",
        }, CEMENT, "cement-pairwise")
        comparisons = fit["estimates"][0]["comparisons"]
        pair = next(item for item in comparisons if {item["a"], item["b"]} == {"1", "2"})
        self.assert_closish(pair["diff"], -185.25, 1e-6)
        self.assert_closish(pair["p_adj"], 0.039241, 1e-5)

    def test_16_factorial_anova_interaction(self):
        fit = self.run_engine("anova", {
            "outcome": "yield",
            "factors": ["pressure", "temperature"],
            "interaction": True,
            "type": 2,
        }, FACTORIAL_56, "factorial-56")
        terms = {item["term"]: item for item in fit["estimates"]}
        self.assert_closish(terms["pressure"]["f"], 21.59375, 1e-5)
        self.assert_closish(terms["temperature"]["f"], 8.46875, 1e-5)
        self.assert_closish(terms["pressure:temperature"]["f"], 0.96875, 1e-5)
        self.assert_closish(terms["pressure:temperature"]["p"], 0.47000582566960675, 1e-9)

    def test_17_factorial_anova_no_interaction(self):
        fit = self.run_engine("anova", {
            "outcome": "value",
            "factors": ["row", "col"],
            "interaction": False,
            "type": 2,
        }, FACTORIAL_516, "factorial-516")
        terms = {item["term"]: item for item in fit["estimates"]}
        self.assert_closish(terms["row"]["f"], 60.39884393063584, 1e-5)
        self.assert_closish(terms["col"]["f"], 2.005780346820809, 1e-5)

    def test_18_pairwise_external_mse(self):
        fit = self.run_engine("pairwise", {
            "outcome": "yield",
            "group": "pressure",
            "posthoc": "tukey",
            "mse": 0.018,
            "df": 13,
        }, FACTORIAL_56, "factorial-tukey")
        comparisons = fit["estimates"][0]["comparisons"]
        pair = next(item for item in comparisons if {item["a"], item["b"]} == {"215", "230"})
        self.assert_closish(pair["diff"], 0.5, 1e-9)
        self.assertLess(pair["p_adj"], 0.001)

    def test_19_factorial_three_factors_named_abc(self):
        fit = self.run_engine("anova", {
            "outcome": "life",
            "factors": ["A", "B", "C"],
            "interaction": True,
            "type": 2,
        }, FACTORIAL_62, "factorial-62")
        terms = {item["term"]: item for item in fit["estimates"]}
        self.assert_closish(terms["B"]["f"], 25.546961325966908, 1e-5)
        self.assert_closish(terms["C"]["f"], 9.287292817679575, 1e-5)
        self.assert_closish(terms["A:C"]["f"], 15.519337016574577, 1e-5)

    def test_15_rejects_negative_counts(self):
        rng = np.random.default_rng(17)
        data = pd.DataFrame({"x": rng.normal(0, 1, 100), "count": rng.integers(-2, 5, 100)})
        fit = self.run_engine("poisson", {"outcome": "count", "predictors": ["x"]}, data, "bad-poisson")
        self.assertEqual(fit["error"]["code"], "NOT_COUNT")


if __name__ == "__main__":
    unittest.main(verbosity=2)
