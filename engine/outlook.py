"""Estimate future scenario occupancy from current residual evidence only."""
import numpy as np
import pandas as pd


def fit_outlook(df, score, day):
    horizons = [6, 12, 24, 48]
    # Bins and frequencies use only the training period, including its labelled episodes.
    train = day.between(.25, 219, inclusive="left").to_numpy() & np.isfinite(score)
    edges = np.unique(np.quantile(score[train], [.5, .9, .97, .99]))
    bins = np.searchsorted(edges, score)
    state = {"edges": edges.tolist(), "probabilities": {}}
    metrics = {}
    for hours in horizons:
        grouped = df.groupby("crew_id", sort=False)
        future_time = grouped.timestamp.shift(-12 * hours)
        future = grouped.episode.shift(-12 * hours).ne("").to_numpy()
        aligned = (future_time - df.timestamp).eq(pd.Timedelta(hours=hours)).to_numpy()
        fit = train & aligned & (day.to_numpy() + hours / 24 < 219)
        test = (day.to_numpy() >= 294) & aligned & np.isfinite(score)
        prior = float(future[fit].mean())
        p = [(future[fit & (bins == k)].sum() + prior) / (1 + (fit & (bins == k)).sum())
             for k in range(len(edges) + 1)]
        state["probabilities"][str(hours)] = p
        metrics[str(hours)] = {"brier": float(np.mean((np.array(p)[bins[test]] - future[test])**2)),
                               "constant_brier": float(np.mean((prior - future[test])**2))}
    return state, metrics


def add_outlook(result, score, state):
    bins = np.searchsorted(state["edges"], score)
    for hours, p in state["probabilities"].items():
        result["scenario_probability_"+hours+"h"] = np.where(np.isfinite(score), np.array(p)[bins], np.nan)

def fit_onset(df, score, day):
    """Predict a NEW annotated onset in (t,t+48h], distinct from occupancy at t+48h."""
    active = df.episode.fillna("").ne("")
    prev = active.groupby(df.crew_id).shift(fill_value=False)
    onset = active & ~prev
    cumulative = onset.groupby(df.crew_id).cumsum()
    ahead = cumulative.groupby(df.crew_id).shift(-576)
    label = (ahead>cumulative).to_numpy()
    future = df.timestamp.groupby(df.crew_id).shift(-576)
    valid = (future-df.timestamp).eq(pd.Timedelta(hours=48)).to_numpy() & np.isfinite(score)
    train = valid & (day>=.25) & (day+2<219)
    val = valid & (day>=243) & (day+2<292)
    test = valid & (day>=294)
    edges = np.unique(np.quantile(score[train],[.5,.9,.99]))
    bins = np.searchsorted(edges,score)
    prior = float(label[train].mean())
    p = np.array([(label[train & (bins==k)].sum()+288*prior)/((train & (bins==k)).sum()+288)
                  for k in range(len(edges)+1)])
    metrics = {}
    for key,mask in [("validation",val),("test",test)]:
        metrics[key] = {"score_bins_brier":float(np.mean((p[bins[mask]]-label[mask])**2)),
                        "frequency_brier":float(np.mean((prior-label[mask])**2)),
                        "unique_onsets":int(onset[mask].sum()),"rows":int(mask.sum())}
    # Demand a measurable validation advantage before displaying individual variation.
    chosen = "score_bins" if metrics["validation"]["score_bins_brier"] < .98*metrics["validation"]["frequency_brier"] else "base_rate"
    return dict(mode=chosen,edges=edges.tolist(),rates=p.tolist(),prior=prior),metrics
