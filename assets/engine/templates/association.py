"""association templates for the stat-research engine."""

from common import *  # noqa: F401,F403

def correlation(df, params, alpha):
    need_scipy()
    x_col, y_col = params.get("x"), params.get("y")
    for col in (x_col, y_col):
        require(df, col)
    data = df[[x_col, y_col]].apply(pd.to_numeric, errors="coerce").dropna()
    x = finite(data[x_col].values, x_col)
    y = finite(data[y_col].values, y_col)
    method = params.get("method", "pearson")
    if method == "spearman":
        stat, p = stats.spearmanr(x, y)
        return [{"term": f"{x_col} ~ {y_col}", "estimate": float(stat), "p": float(p),
                 "effect_size": {"name": "spearman_rho", "value": float(stat)}, "n": int(len(x))}], [], int(len(x))
    stat, p = stats.pearsonr(x, y)
    z = np.arctanh(stat)
    se = 1 / math.sqrt(len(x) - 3) if len(x) > 3 else float("nan")
    zcrit = stats.norm.ppf(1 - alpha / 2)
    ci = [float(np.tanh(z - zcrit * se)), float(np.tanh(z + zcrit * se))] if len(x) > 3 else [None, None]
    return [{"term": f"{x_col} ~ {y_col}", "estimate": float(stat), "ci95": ci, "p": float(p),
             "effect_size": {"name": "pearson_r", "value": float(stat)}, "n": int(len(x))}], [], int(len(x))
