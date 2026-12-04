"""Benchmark contextual estimators against the saved BioAstra reference."""
import json
import zipfile
import numpy as np
import pandas as pd
from biometrics import ROOT, OUT, START, TARGETS, features, evidence, predict
from outlook import fit_outlook


def design(df, state, kind):
    x = features(df, state, "nonlinear")
    if kind == "random_hidden":
        # Fixed random hidden layer; only the multi-output readout is trained.
        rng = np.random.default_rng(42)
        w = rng.normal(size=(x.shape[1], 64)) / np.sqrt(x.shape[1])
        return np.column_stack([x, np.tanh(x @ w + rng.normal(size=64))])
    angle = (df.timestamp.dt.hour + df.timestamp.dt.minute / 60) * np.pi / 12
    periodic = np.column_stack([fn(h * angle) for h in range(1, 7) for fn in (np.sin, np.cos)])
    return np.column_stack([x] + [periodic * df.crew_id.eq(c).to_numpy()[:, None] for c in state["crew"]])


def main():
    df = pd.read_csv(OUT/"cleaned.csv.gz", parse_dates=["timestamp"], keep_default_na=False,
                     na_values={name:[""] for name in TARGETS})
    state = json.loads((OUT/"model.json").read_text())
    with zipfile.ZipFile(ROOT/"BioAstra_extended_synthetic_pack.zip") as archive:
        events = pd.read_csv(archive.open("documentation/synthetic_event_annotations.csv"))
    day = (df.timestamp - START).dt.total_seconds()/86400
    nominal = df.episode.eq("") & ~df.cabin_event
    train = nominal & day.between(.25,219,inclusive="left")
    val = nominal & day.between(221,292,inclusive="left")
    test = day.ge(294)
    y = df[TARGETS].to_numpy()
    scale = y[train].std(axis=0,ddof=1)
    results = {}
    for kind in ("ridge","personal_cycles","random_hidden"):
        if kind == "ridge":
            prediction = predict(df,state)
        else:
            # Accumulate equations in batches to bound working memory.
            gram = rhs = None
            for start in range(0,len(df),10000):
                rows = df.iloc[start:start+10000]
                sample = rows.loc[train.iloc[start:start+10000]]
                if sample.empty:
                    continue
                x = design(sample,state,kind)
                if gram is None:
                    gram = np.eye(x.shape[1])
                    rhs = np.zeros((x.shape[1],len(TARGETS)))
                gram += x.T @ x
                rhs += x.T @ sample[TARGETS].to_numpy()
            weights = np.linalg.solve(gram,rhs)
            prediction = np.vstack([design(df.iloc[start:start+10000],state,kind) @ weights
                                    for start in range(0,len(df),10000)])
        delta = y-prediction
        score,_ = evidence(df,delta,np.sqrt((delta[train]**2).mean(axis=0)))
        threshold = np.nanquantile(score[val],.99)
        delays = []
        for event in events.itertuples():
            begin,end = pd.Timestamp(event.start_utc),pd.Timestamp(event.end_utc)
            if begin < START+pd.Timedelta(days=294) or end > df.timestamp.max()+pd.Timedelta(minutes=5):
                continue
            hits = df.loc[df.crew_id.eq(event.crew_id) & df.timestamp.between(begin,end,inclusive="left")
                          & (score>=threshold),"timestamp"]
            delays.append(None if hits.empty else (hits.min()-begin).total_seconds()/3600)
        report = {}
        for key,mask in (("validation",val),("test",test & nominal),("official",day.lt(0))):
            mae = np.nanmean(abs(delta[mask]),axis=0)
            report[key] = dict(scaled_mae=np.mean(mae/scale),mae=dict(zip(TARGETS,mae)))
        report.update(delays_hours=delays,nominal_alert_rate=np.mean(score[test & nominal]>=threshold),
                      outlook=fit_outlook(df,score,day)[1])
        results[kind]=report
        print(kind, [report[k]["scaled_mae"] for k in ("validation","test","official")],
              np.median([d for d in delays if d is not None]),report["nominal_alert_rate"],flush=True)
    (OUT/"benchmark.json").write_text(json.dumps(results,indent=2))


if __name__ == "__main__":
    main()
