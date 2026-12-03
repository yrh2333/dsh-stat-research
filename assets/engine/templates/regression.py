"""regression templates for the stat-research engine."""

from common import *  # noqa: F401,F403

def ols(df, params, alpha):
    need_scipy()
    outcome = params.get("outcome")
    predictors = params.get("predictors") or []
    if not predictors:
        fail("MISSING_PARAMETER", "ols needs predictors")
    require(df, outcome)
    for col in predictors:
        require(df, col)
    data = df[[outcome] + predictors].apply(pd.to_numeric, errors="coerce").dropna()
    y = finite(data[outcome].values, outcome)
    X = data[predictors].astype(float)
    if not HAS_SM:
        fail("ENGINE_MISSING", "statsmodels is required for ols")
    Xc = sm.add_constant(X, has_constant="add")
    model = sm.OLS(y, Xc).fit()
    ci = model.conf_int(alpha=alpha)
    estimates = []
    for i, name in enumerate(Xc.columns):
        estimates.append({
            "term": str(name),
            "estimate": float(model.params.iloc[i]),
            "se": float(model.bse.iloc[i]),
            "ci95": [float(ci.iloc[i, 0]), float(ci.iloc[i, 1])],
            "p": float(model.pvalues.iloc[i]),
        })
    diagnostics = [shapiro(model.resid.values, "residuals")]
    try:
        bp = sms.het_breuschpagan(model.resid, model.model.exog)
        diagnostics.append(diag("breusch_pagan", bp[0], bp[1], "pass" if bp[1] >= 0.05 else "warn"))
    except Exception:
        pass
    try:
        vifs = [variance_inflation_factor(model.model.exog, i) for i in range(1, Xc.shape[1])]
        worst = max(vifs) if vifs else None
        diagnostics.append(diag("max_vif", worst, None, "pass" if (worst or 0) < 10 else "warn"))
    except Exception:
        pass
    diagnostics.append(diag("r_squared", model.rsquared, None, "info"))
    return estimates, diagnostics, int(len(y))


def logit(df, params, alpha):
    need_scipy()
    outcome = params.get("outcome")
    predictors = params.get("predictors") or []
    if not predictors:
        fail("MISSING_PARAMETER", "logit needs predictors")
    require(df, outcome)
    for col in predictors:
        require(df, col)
    data = df[[outcome] + predictors].apply(pd.to_numeric, errors="coerce").dropna()
    y = finite(data[outcome].values, outcome)
    if not np.all(np.isin(y, [0.0, 1.0])):
        fail("NOT_BINARY", "logit outcome must be 0/1")
    events = int(np.sum(y))
    if events < 10 or (len(y) - events) < 10:
        fail("SMALL_SAMPLE", "logit needs at least 10 events and 10 non-events")
    if not HAS_SM:
        fail("ENGINE_MISSING", "statsmodels is required for logit")
    X = data[predictors].astype(float)
    Xc = sm.add_constant(X, has_constant="add")
    try:
        model = sm.GLM(y, Xc, family=sm.families.Binomial()).fit()
    except Exception as exc:
        fail("MODEL_NOT_CONVERGED", str(exc))
    ci = model.conf_int(alpha=alpha)
    estimates = []
    for i, name in enumerate(Xc.columns):
        coef, se = float(model.params.iloc[i]), float(model.bse.iloc[i])
        estimates.append({
            "term": str(name),
            "estimate": coef,
            "se": se,
            "ci95": [float(ci.iloc[i, 0]), float(ci.iloc[i, 1])],
            "p": float(model.pvalues.iloc[i]),
            "odds_ratio": float(np.exp(coef)),
            "or_ci95": [float(np.exp(ci.iloc[i, 0])), float(np.exp(ci.iloc[i, 1]))],
        })
    pred = np.asarray(model.predict(Xc), dtype=float)
    ranks = stats.rankdata(pred)
    n1, n0 = float(events), float(len(y) - events)
    auc = float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else None
    diagnostics = [diag("auc", auc, None, "info")]
    try:
        diagnostics.append(diag("pseudo_r2", model.pseudo_rsquared(), None, "info"))
    except Exception:
        pass
    try:
        vifs = [variance_inflation_factor(model.model.exog, i) for i in range(1, Xc.shape[1])]
        worst = max(vifs) if vifs else None
        diagnostics.append(diag("max_vif", worst, None, "pass" if (worst or 0) < 10 else "warn"))
    except Exception:
        pass
    return estimates, diagnostics, int(len(y))


def poisson(df, params, alpha):
    need_scipy()
    outcome = params.get("outcome")
    predictors = params.get("predictors") or []
    exposure = params.get("exposure")
    if not predictors:
        fail("MISSING_PARAMETER", "poisson needs predictors")
    require(df, outcome)
    for col in predictors:
        require(df, col)
    columns = [outcome] + predictors + ([exposure] if exposure else [])
    data = df[columns].apply(pd.to_numeric, errors="coerce").dropna()
    y = finite(data[outcome].values, outcome)
    if np.any(y < 0) or np.any(y != np.floor(y)):
        fail("NOT_COUNT", "poisson outcome must be non-negative integers")
    if not HAS_SM:
        fail("ENGINE_MISSING", "statsmodels is required for poisson")
    offset = np.log(np.clip(data[exposure].values.astype(float), 1e-12, None)) if exposure else None
    X = data[predictors].astype(float)
    Xc = sm.add_constant(X, has_constant="add")
    try:
        model = sm.GLM(y, Xc, family=sm.families.Poisson(), offset=offset).fit()
    except Exception as exc:
        fail("MODEL_NOT_CONVERGED", str(exc))
    ci = model.conf_int(alpha=alpha)
    estimates = []
    for i, name in enumerate(Xc.columns):
        coef, se = float(model.params.iloc[i]), float(model.bse.iloc[i])
        estimates.append({
            "term": str(name), "estimate": coef, "se": se,
            "ci95": [float(ci.iloc[i, 0]), float(ci.iloc[i, 1])],
            "p": float(model.pvalues.iloc[i]),
            "irr": float(np.exp(coef)),
            "irr_ci95": [float(np.exp(ci.iloc[i, 0])), float(np.exp(ci.iloc[i, 1]))],
        })
    deviance_df = float(model.deviance / model.df_resid) if model.df_resid > 0 else float("nan")
    diagnostics = [diag("deviance_over_df", deviance_df, None, "pass" if deviance_df <= 1.5 else "warn")]
    try:
        vifs = [variance_inflation_factor(model.model.exog, i) for i in range(1, Xc.shape[1])]
        worst = max(vifs) if vifs else None
        diagnostics.append(diag("max_vif", worst, None, "pass" if (worst or 0) < 10 else "warn"))
    except Exception:
        pass
    return estimates, diagnostics, int(len(y))


def did(df, params, alpha):
    need_scipy()
    outcome = params.get("outcome")
    treated = params.get("treated")
    post = params.get("post")
    covariates = params.get("covariates") or []
    cluster = params.get("cluster")
    for col in [outcome, treated, post]:
        require(df, col)
    columns = [outcome, treated, post] + covariates + ([cluster] if cluster else [])
    data = df[columns].apply(pd.to_numeric, errors="coerce").dropna()
    y = finite(data[outcome].values, outcome)
    t = finite(data[treated].values, treated)
    p = finite(data[post].values, post)
    if not np.all(np.isin(t, [0, 1])) or not np.all(np.isin(p, [0, 1])):
        fail("NOT_BINARY", "treated and post must be 0/1")
    interaction = t * p
    X = pd.DataFrame({"treated": t, "post": p, "treated:post": interaction})
    for col in covariates:
        X[col] = data[col].astype(float)
    Xc = sm.add_constant(X, has_constant="add")
    if not HAS_SM:
        fail("ENGINE_MISSING", "statsmodels is required for did")
    try:
        if cluster:
            model = sm.OLS(y, Xc).fit(cov_type="cluster", cov_kwds={"groups": data[cluster].values})
        else:
            model = sm.OLS(y, Xc).fit(cov_type="HC3")
    except Exception as exc:
        fail("MODEL_NOT_CONVERGED", str(exc))
    ci = model.conf_int(alpha=alpha)
    estimates = []
    for i, name in enumerate(Xc.columns):
        estimates.append({
            "term": str(name),
            "estimate": float(model.params.iloc[i]),
            "se": float(model.bse.iloc[i]),
            "ci95": [float(ci.iloc[i, 0]), float(ci.iloc[i, 1])],
            "p": float(model.pvalues.iloc[i]),
        })
    diagnostics = [shapiro(model.resid.values, "residuals")]
    try:
        bp = sms.het_breuschpagan(model.resid, model.model.exog)
        diagnostics.append(diag("breusch_pagan", bp[0], bp[1], "pass" if bp[1] >= 0.05 else "warn"))
    except Exception:
        pass
    diagnostics.append(diag("r_squared", model.rsquared, None, "info"))
    return estimates, diagnostics, int(len(y))
