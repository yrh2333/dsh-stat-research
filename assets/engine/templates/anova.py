"""anova templates for the stat-research engine."""

from common import *  # noqa: F401,F403

def one_way_anova(df, params, alpha):
    need_scipy()
    outcome, group = params.get("outcome"), params.get("group")
    require(df, outcome)
    require(df, group)
    data = df[[outcome, group]].dropna()
    y = as_numeric(data[outcome], outcome).values.astype(float)
    finite(y, outcome)
    levels = list(pd.unique(data[group]))
    if len(levels) < 2:
        fail("MISSING_LEVEL", "ANOVA needs at least two groups")
    groups = [y[(data[group] == level).values] for level in levels]
    n_total = len(y)
    grand = np.mean(y)
    ssb = sum(len(g) * (np.mean(g) - grand) ** 2 for g in groups)
    ssw = sum(np.sum((g - np.mean(g)) ** 2) for g in groups)
    dfb, dfw = len(groups) - 1, n_total - len(groups)
    if dfw <= 0:
        fail("SMALL_SAMPLE", "no residual degrees of freedom")
    msb, msw = ssb / dfb, ssw / dfw
    f_stat = msb / msw if msw > 0 else float("inf")
    p_val = float(stats.f.sf(f_stat, dfb, dfw))
    eta2 = ssb / (ssb + ssw) if (ssb + ssw) > 0 else None
    tcrit = stats.t.ppf(1 - alpha / 2, dfw)
    estimates = [{
        "term": group, "f": float(f_stat), "df": [dfb, dfw],
        "p": p_val, "ss_between": float(ssb), "ss_within": float(ssw),
        "ss_total": float(ssb + ssw), "df_total": dfb + dfw,
        "ms_between": float(msb), "ms_within": float(msw),
        "effect_size": {"name": "eta_squared", "value": float(eta2) if eta2 is not None else None},
        "group_means": [{
            "level": str(lv), "n": int(len(g)), "mean": float(np.mean(g)),
            "ci95": [float(np.mean(g) - tcrit * math.sqrt(msw / len(g))),
                     float(np.mean(g) + tcrit * math.sqrt(msw / len(g)))],
        } for lv, g in zip(levels, groups)],
    }]
    residuals = np.concatenate([g - np.mean(g) for g in groups])
    diagnostics = [shapiro(residuals, "residuals")]
    lev_stat, lev_p = stats.levene(*groups)
    diagnostics.append(diag("levene", lev_stat, lev_p, "pass" if lev_p >= 0.05 else "warn"))
    return estimates, diagnostics, int(n_total)


def welch_anova(df, params, alpha):
    need_scipy()
    outcome, group = params.get("outcome"), params.get("group")
    require(df, outcome)
    require(df, group)
    data = df[[outcome, group]].dropna()
    y = as_numeric(data[outcome], outcome).values.astype(float)
    finite(y, outcome)
    levels = list(pd.unique(data[group]))
    if len(levels) < 2:
        fail("MISSING_LEVEL", "welch_anova needs at least two groups")
    groups = [y[(data[group] == level).values] for level in levels]
    if any(len(g) < 2 for g in groups):
        fail("SMALL_SAMPLE", "each group needs at least 2 observations")
    k = len(groups)
    ns = np.array([len(g) for g in groups], dtype=float)
    means = np.array([np.mean(g) for g in groups], dtype=float)
    vars_ = np.array([np.var(g, ddof=1) for g in groups], dtype=float)
    if np.any(vars_ <= 0):
        fail("ZERO_VARIANCE", "each group needs positive variance")
    w = ns / vars_
    sw = float(np.sum(w))
    grand = float(np.sum(w * means) / sw)
    a_term = float(np.sum(w * (means - grand) ** 2) / (k - 1))
    tmp = float(np.sum(((1 - w / sw) ** 2) / (ns - 1)))
    b_term = 1 + (2 * (k - 2) / (k * k - 1)) * tmp
    f_stat = a_term / b_term
    df1, df2 = k - 1, (k * k - 1) / (3 * tmp)
    p_val = float(stats.f.sf(f_stat, df1, df2))
    tcrit = stats.t.ppf(1 - alpha / 2, df2)
    group_means = []
    for level, n, mean, var in zip(levels, ns, means, vars_):
        se = math.sqrt(var / n)
        group_means.append({
            "level": str(level), "n": int(n), "mean": float(mean),
            "ci95": [float(mean - tcrit * se), float(mean + tcrit * se)],
        })
    estimates = [{
        "term": group, "f": float(f_stat), "df": [int(df1), float(df2)], "p": p_val,
        "group_means": group_means,
    }]
    lev_stat, lev_p = stats.levene(*groups)
    diagnostics = [diag("levene", lev_stat, lev_p, "pass" if lev_p >= 0.05 else "warn")]
    return estimates, diagnostics, int(len(y))
