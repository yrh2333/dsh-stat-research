"""groups templates for the stat-research engine."""

from common import *  # noqa: F401,F403

def two_group(df, params, alpha, equal_var):
    need_scipy()
    outcome, group = params.get("outcome"), params.get("group")
    require(df, outcome)
    require(df, group)
    df = df.dropna(subset=[group])
    raw_levels = list(pd.unique(df[group]))
    if len(raw_levels) < 2:
        fail("MISSING_LEVEL", "need at least two group levels")

    def resolve(value, default):
        value = default if value is None else value
        for level in raw_levels:
            if str(level) == str(value):
                return level
        fail("MISSING_LEVEL", f"group level not found: {value}")

    a_level = resolve(params.get("group_a"), raw_levels[0])
    b_level = resolve(params.get("group_b"), raw_levels[1])
    a = finite(as_numeric(df.loc[df[group] == a_level, outcome], outcome).dropna(), outcome)
    b = finite(as_numeric(df.loc[df[group] == b_level, outcome], outcome).dropna(), outcome)
    if len(a) < 2 or len(b) < 2:
        fail("SMALL_SAMPLE", "each group needs at least 2 observations")
    res = stats.ttest_ind(a, b, equal_var=equal_var)
    diff = float(np.mean(a) - np.mean(b))
    se = math.sqrt(np.var(a, ddof=1) / len(a) + np.var(b, ddof=1) / len(b))
    if equal_var:
        dfree = len(a) + len(b) - 2
        sp2 = ((len(a) - 1) * np.var(a, ddof=1) + (len(b) - 1) * np.var(b, ddof=1)) / dfree
        se = math.sqrt(sp2 * (1 / len(a) + 1 / len(b)))
    else:
        num = (np.var(a, ddof=1) / len(a) + np.var(b, ddof=1) / len(b)) ** 2
        den = (np.var(a, ddof=1) / len(a)) ** 2 / (len(a) - 1) + (np.var(b, ddof=1) / len(b)) ** 2 / (len(b) - 1)
        dfree = num / den
    tcrit = stats.t.ppf(1 - alpha / 2, dfree)
    sp = math.sqrt(((len(a) - 1) * np.var(a, ddof=1) + (len(b) - 1) * np.var(b, ddof=1)) / (len(a) + len(b) - 2))
    d = diff / sp if sp > 0 else None
    estimates = [{
        "term": f"{a_level} - {b_level}",
        "estimate": diff,
        "se": se,
        "ci95": [diff - tcrit * se, diff + tcrit * se],
        "p": float(res.pvalue),
        "df": float(dfree),
        "effect_size": {"name": "cohens_d", "value": d},
        "n_a": int(len(a)),
        "n_b": int(len(b)),
        "mean_a": float(np.mean(a)),
        "mean_b": float(np.mean(b)),
        "sd_a": float(np.std(a, ddof=1)),
        "sd_b": float(np.std(b, ddof=1)),
    }]
    diagnostics = [shapiro(a, "group_a"), shapiro(b, "group_b")]
    lev_stat, lev_p = stats.levene(a, b)
    diagnostics.append(diag("levene", lev_stat, lev_p, "pass" if lev_p >= 0.05 else "warn"))
    return estimates, diagnostics, int(len(a) + len(b))


def paired_t(df, params, alpha):
    need_scipy()
    outcome = params.get("outcome")
    pair_id = params.get("pair_id")
    group = params.get("group")
    for col in (outcome, pair_id, group):
        require(df, col)
    wide = df.pivot_table(index=pair_id, columns=group, values=outcome, aggfunc="first").dropna()
    levels = list(wide.columns)
    if len(levels) < 2:
        fail("MISSING_LEVEL", "paired_t needs two conditions")
    a = finite(wide[levels[0]].values, "pre")
    b = finite(wide[levels[1]].values, "post")
    res = stats.ttest_rel(a, b)
    diff = float(np.mean(a - b))
    se = float(np.std(a - b, ddof=1) / math.sqrt(len(a)))
    tcrit = stats.t.ppf(1 - alpha / 2, len(a) - 1)
    return [{
        "term": f"{levels[0]} - {levels[1]}",
        "estimate": diff,
        "se": se,
        "ci95": [diff - tcrit * se, diff + tcrit * se],
        "p": float(res.pvalue),
        "effect_size": {"name": "cohens_dz", "value": float(diff / np.std(a - b, ddof=1))},
        "n_pairs": int(len(a)),
    }], [shapiro(a - b, "difference")], int(len(a))


def mann_whitney(df, params, alpha):
    need_scipy()
    outcome, group = params.get("outcome"), params.get("group")
    require(df, outcome)
    require(df, group)
    df = df.dropna(subset=[group])
    raw = list(pd.unique(df[group]))
    if len(raw) < 2:
        fail("MISSING_LEVEL", "need at least two group levels")

    def pick(value, default):
        value = default if value is None else value
        for level in raw:
            if str(level) == str(value):
                return level
        fail("MISSING_LEVEL", f"group level not found: {value}")

    a_level = pick(params.get("group_a"), raw[0])
    b_level = pick(params.get("group_b"), raw[1])
    a = finite(as_numeric(df.loc[df[group] == a_level, outcome], outcome).dropna(), outcome)
    b = finite(as_numeric(df.loc[df[group] == b_level, outcome], outcome).dropna(), outcome)
    if len(a) < 2 or len(b) < 2:
        fail("SMALL_SAMPLE", "each group needs at least 2 observations")
    stat, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    n1, n2 = len(a), len(b)
    return [{
        "term": f"{a_level} - {b_level}",
        "u": float(stat),
        "estimate": float(np.median(a) - np.median(b)),
        "p": float(p),
        "effect_size": {"name": "rank_biserial", "value": float(2 * stat / (n1 * n2) - 1)},
        "n_a": n1, "n_b": n2,
        "median_a": float(np.median(a)), "median_b": float(np.median(b)),
    }], [shapiro(a, "group_a"), shapiro(b, "group_b")], n1 + n2


def wilcoxon(df, params, alpha):
    need_scipy()
    outcome = params.get("outcome")
    pair_id = params.get("pair_id")
    group = params.get("group")
    for col in (outcome, pair_id, group):
        require(df, col)
    wide = df.pivot_table(index=pair_id, columns=group, values=outcome, aggfunc="first").dropna()
    levels = list(wide.columns)
    if len(levels) < 2:
        fail("MISSING_LEVEL", "wilcoxon needs two conditions")
    a = finite(wide[levels[0]].values, "pre")
    b = finite(wide[levels[1]].values, "post")
    res = stats.wilcoxon(a, b, zero_method="wilcox", alternative="two-sided")
    diff = a - b
    n = len(diff)
    max_w = n * (n + 1) / 2
    effect = float(2 * res.statistic / max_w - 1) if max_w > 0 else None
    return [{
        "term": f"{levels[0]} - {levels[1]}",
        "estimate": float(np.median(diff)),
        "statistic": float(res.statistic),
        "p": float(res.pvalue),
        "effect_size": {"name": "rank_biserial", "value": effect},
        "n_pairs": int(n),
    }], [shapiro(diff, "difference")], int(n)
