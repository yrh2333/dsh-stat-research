"""Pairwise comparisons after one-way ANOVA: Fisher LSD or Tukey HSD."""

from common import *  # noqa: F401,F403


def pairwise(df, params, alpha):
    need_scipy()
    outcome, group = params.get("outcome"), params.get("group")
    require(df, outcome)
    require(df, group)
    data = df[[outcome, group]].dropna()
    y = as_numeric(data[outcome], outcome).values.astype(float)
    finite(y, outcome)
    levels = list(pd.unique(data[group]))
    k = len(levels)
    if k < 2:
        fail("MISSING_LEVEL", "pairwise needs at least two groups")
    groups = [y[(data[group] == level).values] for level in levels]
    if any(len(g) < 2 for g in groups):
        fail("SMALL_SAMPLE", "each group needs at least 2 observations")
    n_total = len(y)
    external_mse = params.get("mse")
    external_df = params.get("df")
    if external_mse is not None or external_df is not None:
        if external_mse is None or external_df is None:
            fail("MISSING_PARAMETER", "external error term needs both mse and df")
        try:
            msw = float(external_mse)
            dfw = int(external_df)
        except (TypeError, ValueError):
            fail("INVALID_PARAMETER", "mse and df must be numeric")
        if msw <= 0 or dfw <= 0:
            fail("INVALID_PARAMETER", "mse and df must be positive")
        error_source = "external"
    else:
        grand = float(np.mean(y))
        ssb = sum(len(g) * (np.mean(g) - grand) ** 2 for g in groups)
        ssw = sum(np.sum((g - np.mean(g)) ** 2) for g in groups)
        dfw = n_total - k
        if dfw <= 0:
            fail("SMALL_SAMPLE", "no residual degrees of freedom")
        msw = float(ssw / dfw)
        error_source = "one_way"
    posthoc = str(params.get("posthoc", "tukey")).lower()
    if posthoc not in ("lsd", "tukey"):
        fail("INVALID_POSTHOC", "posthoc must be lsd or tukey")
    tcrit = stats.t.ppf(1 - alpha / 2, dfw)
    comparisons = []
    means = [float(np.mean(g)) for g in groups]
    for i in range(k):
        for j in range(i + 1, k):
            diff = means[i] - means[j]
            se = math.sqrt(msw * (1 / len(groups[i]) + 1 / len(groups[j])))
            t_value = diff / se if se > 0 else float("inf")
            p_raw = float(2 * stats.t.sf(abs(t_value), dfw))
            if posthoc == "tukey":
                q_value = abs(diff) / math.sqrt(msw / 2 * (1 / len(groups[i]) + 1 / len(groups[j])))
                p_adj = float(stats.studentized_range.sf(q_value, k, dfw))
            else:
                p_adj = p_raw
            comparisons.append({
                "a": str(levels[i]),
                "b": str(levels[j]),
                "diff": float(diff),
                "se": float(se),
                "t": float(t_value),
                "p_raw": p_raw,
                "p_adj": p_adj,
                "ci95": [float(diff - tcrit * se), float(diff + tcrit * se)],
                "reject": bool(p_adj < alpha),
            })
    estimates = [{
        "term": group,
        "posthoc": posthoc,
        "df": [k - 1, dfw],
        "mse": msw,
        "comparisons": comparisons,
    }]
    diagnostics = [diag("posthoc", None, None, "info", method=posthoc, pairs=len(comparisons), error_term=error_source)]
    return estimates, diagnostics, int(n_total)
