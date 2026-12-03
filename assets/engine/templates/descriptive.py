"""descriptive templates for the stat-research engine."""

from common import *  # noqa: F401,F403

def describe(df, params, alpha):
    outcome = params.get("outcome")
    require(df, outcome)
    y = as_numeric(df[outcome], outcome)
    group = params.get("group")
    rows = []
    groups = [(None, y)] if not group else [
        (str(level), as_numeric(df.loc[df[group] == level, outcome], outcome))
        for level in pd.unique(df[group])
    ]
    for level, values in groups:
        v = finite(values.dropna(), outcome)
        if len(v) == 0:
            continue
        rows.append({
            "term": level or "overall",
            "n": int(len(v)),
            "mean": float(np.mean(v)),
            "sd": float(np.std(v, ddof=1)) if len(v) > 1 else None,
            "se": float(np.std(v, ddof=1) / math.sqrt(len(v))) if len(v) > 1 else None,
            "median": float(np.median(v)),
            "q1": float(np.quantile(v, 0.25)),
            "q3": float(np.quantile(v, 0.75)),
        })
    return rows, [], int(y.notna().sum())
