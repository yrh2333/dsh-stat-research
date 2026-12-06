"""Factorial ANOVA family: composed from OLS fit + ANOVA table + effect size.

This is the first method family that is not a single hardcoded test. It accepts
one or more categorical factors (plus optional covariates) and covers one-way,
two-way, multi-way and ANCOVA-style models through a formula. The registry
records it as composed; the primitives are the OLS fit, the ANOVA table and
partial eta squared.
"""

from common import *  # noqa: F401,F403


def _q(name):
    return 'Q("' + str(name).replace("\\", "\\\\").replace('"', '\\"') + '")'


def formula_for(outcome, factors, covariates=None, interaction=True):
    terms = [f"C({_q(factor)})" for factor in factors]
    rhs = " * ".join(terms) if interaction else " + ".join(terms)
    if covariates:
        rhs += " + " + " + ".join(_q(col) for col in covariates)
    return f"{_q(outcome)} ~ {rhs}"


def _readable(term):
    import re
    return re.sub(r'C\(Q\("([^"]+)"\)\)', r"\1", str(term))


def anova_factorial(df, params, alpha):
    need_scipy()
    if not HAS_SM:
        fail("ENGINE_MISSING", "statsmodels is required for factorial ANOVA")
    import statsmodels.formula.api as smf
    from statsmodels.stats.anova import anova_lm

    outcome = params.get("outcome")
    factors = params.get("factors") or []
    covariates = params.get("covariates") or []
    interaction = bool(params.get("interaction", True))
    typ = int(params.get("type", 2))
    if not factors:
        fail("MISSING_PARAMETER", "anova needs at least one factor")
    if typ not in (1, 2, 3):
        fail("INVALID_PARAMETER", "anova type must be 1, 2 or 3")
    require(df, outcome)
    for col in factors + covariates:
        require(df, col)

    columns = [outcome] + factors + covariates
    data = df[columns].copy()
    data[outcome] = as_numeric(data[outcome], outcome)
    for factor in factors:
        data[factor] = data[factor].astype(str)
    for covariate in covariates:
        data[covariate] = as_numeric(data[covariate], covariate)
    data = data.dropna()
    y = finite(data[outcome].values, outcome)
    if len(y) < 4:
        fail("SMALL_SAMPLE", "factorial ANOVA needs at least 4 observations")

    formula = formula_for(outcome, factors, covariates, interaction)
    try:
        model = smf.ols(formula, data=data).fit()
    except Exception as exc:
        fail("MODEL_NOT_CONVERGED", str(exc))

    try:
        table = anova_lm(model, typ=typ)
    except Exception as exc:
        fail("MODEL_NOT_CONVERGED", f"ANOVA table failed: {exc}")
    if "Residual" not in table.index:
        fail("MODEL_NOT_CONVERGED", "ANOVA table has no residual row")
    resid_ss = float(table.loc["Residual", "sum_sq"])
    resid_df = int(table.loc["Residual", "df"])
    if resid_df <= 0:
        fail("SMALL_SAMPLE", "factorial ANOVA has no residual degrees of freedom")
    resid_ms = resid_ss / resid_df

    estimates = []
    for term, row in table.iterrows():
        if term == "Residual":
            continue
        ss = float(row["sum_sq"])
        df_num = int(row["df"])
        if df_num <= 0:
            continue
        ms = ss / df_num
        f_stat = float(row["F"]) if pd.notna(row["F"]) else None
        p_val = float(row["PR(>F)"]) if pd.notna(row["PR(>F)"]) else None
        eta = ss / (ss + resid_ss) if (ss + resid_ss) > 0 else None
        estimates.append({
            "term": _readable(term),
            "f": f_stat,
            "df": [df_num, resid_df],
            "p": p_val,
            "ss": ss,
            "ms": ms,
            "effect_size": {
                "name": "partial_eta_squared",
                "value": float(eta) if eta is not None else None,
            },
            "residual_mse": float(resid_ms),
            "residual_df": resid_df,
        })
    if not estimates:
        fail("MODEL_NOT_CONVERGED", "ANOVA table produced no term estimates")

    residuals = np.asarray(model.resid, dtype=float)
    diagnostics = [shapiro(residuals, "residuals")]
    cells = [group[outcome].values.astype(float) for _, group in data.groupby(factors, dropna=True)]
    cells = [cell for cell in cells if len(cell) >= 2]
    if len(cells) >= 2 and all(len(cell) >= 3 for cell in cells) and all(np.var(cell) > 0 for cell in cells):
        lev_stat, lev_p = stats.levene(*cells, center="median")
        diagnostics.append(diag("levene", lev_stat, lev_p, "pass" if lev_p >= 0.05 else "warn"))
    elif len(cells) >= 2:
        diagnostics.append(diag("levene", verdict="skipped", reason="Levene needs at least 3 observations per cell"))
    diagnostics.append(diag("r_squared", model.rsquared, None, "info"))
    diagnostics.append(diag("residual_df", resid_df, None, "info"))
    return estimates, diagnostics, int(len(y))
