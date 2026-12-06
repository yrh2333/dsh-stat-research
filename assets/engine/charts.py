"""Chart layer for the stat-research engine. Matplotlib is optional; failures are warnings."""

import os

import numpy as np
import pandas as pd


def _pyplot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _save(fig, path):
    import matplotlib.pyplot as plt
    fig.tight_layout()
    fig.savefig(path, dpi=100, bbox_inches="tight")
    plt.close(fig)


def _numeric(series):
    return pd.to_numeric(series, errors="coerce")


def _group_means(df, outcome, group):
    data = df[[outcome, group]].dropna()
    labels, means, lows, highs = [], [], [], []
    for level in pd.unique(data[group]):
        values = _numeric(data.loc[data[group] == level, outcome]).dropna().values
        if len(values) < 2:
            continue
        mean = float(np.mean(values))
        se = float(np.std(values, ddof=1) / np.sqrt(len(values)))
        labels.append(str(level))
        means.append(mean)
        lows.append(mean - 1.96 * se)
        highs.append(mean + 1.96 * se)
    return labels, means, lows, highs


def _means_chart(df, params, result, fig_dir):
    plt = _pyplot()
    outcome, group = params.get("outcome"), params.get("group")
    estimate = result["estimates"][0] if result.get("estimates") else {}
    if isinstance(estimate.get("group_means"), list):
        rows = estimate["group_means"]
        labels = [str(r["level"]) for r in rows]
        means = [r["mean"] for r in rows]
        lows = [r["ci95"][0] for r in rows]
        highs = [r["ci95"][1] for r in rows]
    else:
        labels, means, lows, highs = _group_means(df, outcome, group)
    if not labels:
        return None
    fig, ax = plt.subplots(figsize=(8, 7.35))
    x = np.arange(len(labels))
    ax.errorbar(x, means, yerr=[np.array(means) - np.array(lows), np.array(highs) - np.array(means)],
                fmt="o", color="#123c66", ecolor="#8a371f", capsize=6)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_xlabel(str(group))
    ax.set_ylabel(str(outcome))
    ax.set_title("Group means with 95% CI")
    ax.grid(axis="y", color="#d7dfe7", linewidth=0.6)
    path = os.path.join(fig_dir, "fig-group-means.png")
    _save(fig, path)
    return {"path": path, "kind": "group_means", "caption": "Group means with 95% confidence intervals."}


def _factorial_heatmap(df, params, fig_dir):
    factors = params.get("factors") or []
    if len(factors) < 2:
        return None
    outcome = params.get("outcome")
    data = df[[outcome] + factors].copy()
    data[outcome] = _numeric(data[outcome])
    for factor in factors:
        data[factor] = data[factor].astype(str)
    data = data.dropna()
    if data.empty:
        return None
    pivot = data.pivot_table(index=factors[0], columns=factors[1], values=outcome, aggfunc="mean")
    if pivot.empty:
        return None
    plt = _pyplot()
    fig, ax = plt.subplots(figsize=(8, 7.35))
    image = ax.imshow(pivot.values, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(pivot.columns)), [str(c) for c in pivot.columns])
    ax.set_yticks(range(len(pivot.index)), [str(i) for i in pivot.index])
    ax.set_xlabel(str(factors[1]))
    ax.set_ylabel(str(factors[0]))
    ax.set_title("Mean outcome by factor combination")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            value = pivot.values[i, j]
            if np.isfinite(value):
                ax.text(j, i, f"{value:.2f}", ha="center", va="center", color="black", fontsize=9)
    fig.colorbar(image, ax=ax, label=str(outcome))
    path = os.path.join(fig_dir, "fig-factorial-means.png")
    _save(fig, path)
    return {"path": path, "kind": "factorial_means", "caption": "Mean outcome by the first two factors."}


def _coefficient_chart(result, fig_dir):
    plt = _pyplot()
    rows = [e for e in result.get("estimates", []) if e.get("term") != "const" and isinstance(e.get("estimate"), (int, float))]
    if not rows:
        return None
    fig, ax = plt.subplots(figsize=(8, 7.35))
    y = np.arange(len(rows))
    for i, row in enumerate(rows):
        ci = row.get("ci95") or [row["estimate"], row["estimate"]]
        ax.plot([ci[0], ci[1]], [i, i], color="#8a371f", linewidth=2)
        ax.plot(row["estimate"], i, "o", color="#123c66")
    ax.axvline(0, color="#4d5b6b", linestyle="--", linewidth=1)
    ax.set_yticks(y)
    ax.set_yticklabels([str(r["term"]) for r in rows])
    ax.set_xlabel("Estimate (95% CI)")
    ax.set_title("Coefficients")
    ax.grid(axis="x", color="#d7dfe7", linewidth=0.6)
    path = os.path.join(fig_dir, "fig-coefficients.png")
    _save(fig, path)
    return {"path": path, "kind": "coefficients", "caption": "Estimated coefficients with 95% confidence intervals."}


def _residuals(df, method, params):
    outcome = params.get("outcome")
    y = _numeric(df[outcome]).values.astype(float)
    if method in ("one_way_anova", "welch_anova"):
        group = df[params.get("group")].astype(str).values
        means = {g: np.nanmean(y[group == g]) for g in np.unique(group)}
        fitted = np.array([means[g] for g in group])
        return y - fitted, fitted
    import statsmodels.api as sm
    if method == "anova":
        import statsmodels.formula.api as smf
        factors = params.get("factors") or []
        covariates = params.get("covariates") or []
        interaction = bool(params.get("interaction", True))
        def q(name):
            return 'Q("' + str(name).replace("\\", "\\\\").replace('"', '\\"') + '")'
        terms = [f"C({q(factor)})" for factor in factors]
        rhs = " * ".join(terms) if interaction else " + ".join(terms)
        if covariates:
            rhs += " + " + " + ".join(q(col) for col in covariates)
        data = df[[outcome] + factors + covariates].copy()
        data[outcome] = _numeric(data[outcome])
        for factor in factors:
            data[factor] = data[factor].astype(str)
        for covariate in covariates:
            data[covariate] = _numeric(data[covariate])
        data = data.dropna()
        model = smf.ols(f"{q(outcome)} ~ {rhs}", data=data).fit()
        return model.resid.values, model.fittedvalues.values
    if method == "ols":
        predictors = params.get("predictors") or []
        data = df[[outcome] + predictors].apply(pd.to_numeric, errors="coerce").dropna()
        model = sm.OLS(data[outcome], sm.add_constant(data[predictors])).fit()
        return model.resid.values, model.fittedvalues.values
    if method == "did":
        treated = _numeric(df[params["treated"]]).values.astype(float)
        post = _numeric(df[params["post"]]).values.astype(float)
        interaction = treated * post
        X = pd.DataFrame({"treated": treated, "post": post, "treated:post": interaction})
        for col in params.get("covariates") or []:
            X[col] = _numeric(df[col]).values
        data = pd.concat([pd.Series(y, name=outcome), X], axis=1).dropna()
        model = sm.OLS(data[outcome], sm.add_constant(data[X.columns])).fit()
        return model.resid.values, model.fittedvalues.values
    return None, None


def _residual_chart(df, method, params, fig_dir):
    resid, fitted = _residuals(df, method, params)
    if resid is None:
        return None
    from scipy import stats
    plt = _pyplot()
    fig, axes = plt.subplots(1, 2, figsize=(16, 7.35))
    stats.probplot(resid, dist="norm", plot=axes[0])
    axes[0].set_title("Normal Q-Q plot of residuals")
    axes[1].scatter(fitted, resid, s=18, color="#123c66", alpha=0.75)
    axes[1].axhline(0, color="#8a371f", linestyle="--", linewidth=1)
    axes[1].set_xlabel("Fitted values")
    axes[1].set_ylabel("Residuals")
    axes[1].set_title("Residuals vs fitted values")
    path = os.path.join(fig_dir, "fig-residuals.png")
    _save(fig, path)
    return {"path": path, "kind": "residuals", "caption": "Residual normality and residual-vs-fitted diagnostics."}


def _calibration_chart(df, params, fig_dir):
    import statsmodels.api as sm
    outcome = params["outcome"]
    predictors = params["predictors"]
    data = df[[outcome] + predictors].apply(pd.to_numeric, errors="coerce").dropna()
    y = data[outcome].values.astype(float)
    model = sm.GLM(y, sm.add_constant(data[predictors]), family=sm.families.Binomial()).fit()
    p = np.asarray(model.predict(sm.add_constant(data[predictors])), dtype=float)
    order = np.argsort(p)
    bins = np.array_split(order, 10)
    obs = [float(np.mean(y[idx])) for idx in bins]
    pred = [float(np.mean(p[idx])) for idx in bins]
    plt = _pyplot()
    fig, ax = plt.subplots(figsize=(8, 7.35))
    ax.plot([0, 1], [0, 1], color="#4d5b6b", linestyle="--", linewidth=1)
    ax.plot(pred, obs, "o-", color="#123c66")
    ax.set_xlabel("Predicted probability")
    ax.set_ylabel("Observed rate")
    ax.set_title("Calibration by decile")
    path = os.path.join(fig_dir, "fig-calibration.png")
    _save(fig, path)
    return {"path": path, "kind": "calibration", "caption": "Observed vs predicted event rate by predicted-probability decile."}


def _scatter_chart(df, params, fig_dir):
    plt = _pyplot()
    x_col, y_col = params["x"], params["y"]
    data = df[[x_col, y_col]].apply(pd.to_numeric, errors="coerce").dropna()
    fig, ax = plt.subplots(figsize=(8, 7.35))
    ax.scatter(data[x_col], data[y_col], s=18, color="#123c66", alpha=0.7)
    if len(data) > 2:
        coef = np.polyfit(data[x_col], data[y_col], 1)
        grid = np.linspace(data[x_col].min(), data[x_col].max(), 50)
        ax.plot(grid, coef[0] * grid + coef[1], color="#8a371f", linewidth=2)
    ax.set_xlabel(str(x_col))
    ax.set_ylabel(str(y_col))
    ax.set_title("Association")
    path = os.path.join(fig_dir, "fig-association.png")
    _save(fig, path)
    return {"path": path, "kind": "association", "caption": "Scatter plot with a linear fit."}


def make_charts(method, df, params, result, fig_dir, alpha):
    os.makedirs(fig_dir, exist_ok=True)
    figures = []
    if method == "anova":
        chart = _factorial_heatmap(df, params, fig_dir)
        if chart:
            figures.append(chart)
        chart = _residual_chart(df, method, params, fig_dir)
        if chart:
            figures.append(chart)
    if method in ("one_way_anova", "welch_anova", "t_test", "welch_t"):
        chart = _means_chart(df, params, result, fig_dir)
        if chart:
            figures.append(chart)
    if method in ("one_way_anova", "welch_anova", "ols", "did"):
        chart = _residual_chart(df, method, params, fig_dir)
        if chart:
            figures.append(chart)
    if method in ("ols", "logit", "poisson", "did"):
        chart = _coefficient_chart(result, fig_dir)
        if chart:
            figures.append(chart)
    if method == "logit":
        chart = _calibration_chart(df, params, fig_dir)
        if chart:
            figures.append(chart)
    if method == "correlation":
        chart = _scatter_chart(df, params, fig_dir)
        if chart:
            figures.append(chart)
    return figures
