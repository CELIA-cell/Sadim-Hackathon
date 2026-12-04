"""Offline BioAstra benchmark. Run this script beside the archive."""
from pathlib import Path
from outlook import fit_outlook, add_outlook
import argparse
import json
import zipfile
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "biometric_results"
START = pd.Timestamp("2026-12-01", tz="UTC")
TARGETS = "heart_rate_bpm hrv_rmssd_ms bp_systolic_mmhg bp_diastolic_mmhg spo2_pct core_temp_c".split()
CONTEXT = "sleep_hours_last_24h exercise_min_last_24h cabin_pressure_kpa co2_ppm cabin_temp_c ambient_radiation_usv_hr".split()


def timestamps(values):
    values = values.astype(str)
    unix = values.str.fullmatch(r"[0-9]{10}")
    parsed = pd.to_datetime(values.mask(unix), format="mixed", utc=True)
    parsed.loc[unix] = pd.to_datetime(values[unix].astype("int64"), unit="s", utc=True)
    return parsed


def load():
    with zipfile.ZipFile(ROOT / "BioAstra_extended_synthetic_pack.zip") as archive:
        def read(name):
            with archive.open(name) as source:
                return pd.read_csv(source)
        bio = read("crew_biometrics_extended_synthetic.csv")
        cabin = read("cabin_environment_extended_synthetic.csv")
        events = read("documentation/synthetic_event_annotations.csv")
        environment = read("documentation/synthetic_environment_events.csv")
    for frame in (bio, cabin):
        raw = frame.timestamp.astype(str)
        parsed = timestamps(raw)
        grid = pd.Timestamp("2026-11-10", tz="UTC") + pd.to_timedelta(np.rint(frame.mission_day * 288) * 5, unit="min")
        shifted = raw.str.fullmatch(r"[0-9]{10}") & (grid - parsed).eq(pd.Timedelta(hours=1))
        frame["timestamp"] = parsed.where(~shifted, grid)
        print("Mission-grid verified one-hour repairs:", int(shifted.sum()))
    if bio.duplicated(["timestamp", "crew_id"]).any() or cabin.timestamp.duplicated().any():
        raise ValueError("Duplicate source keys")
    df = bio.merge(cabin.drop(columns="mission_day"), on="timestamp", how="left", validate="many_to_one")
    df = df.sort_values(["crew_id", "timestamp"]).reset_index(drop=True)
    if df[CONTEXT + ["lighting_mode"]].isna().any().any():
        raise ValueError("Incomplete context after UTC join")
    df["source"] = np.where(df.timestamp < START, "hackathon", "synthetic")
    df["episode"] = ""
    df["cabin_event"] = False
    for table in (events, environment):
        for row in table.itertuples():
            mask = df.timestamp.between(pd.Timestamp(row.start_utc), pd.Timestamp(row.end_utc), inclusive="left")
            if table is events:
                df.loc[mask & df.crew_id.eq(row.crew_id), "episode"] = row.scenario
            else:
                df.loc[mask, "cabin_event"] = True
    return df, events


def features(df, state, kind):
    if not df.crew_id.isin(state["crew"]).all() or not df.lighting_mode.isin(state["lights"]).all():
        raise ValueError("Unknown crew or lighting category requires separate validation")
    cols = [df.crew_id.eq(c) for c in state["crew"]]
    if kind != "personal_mean":
        angle = (df.timestamp.dt.hour + df.timestamp.dt.minute / 60) * np.pi / 12
        z = ((df[CONTEXT].to_numpy() - state["mean"]) / state["sd"]).clip(-6, 6)
        cols.extend(z.T)
        cols.extend(df.lighting_mode.eq(c) for c in state["lights"])
        cols.extend([np.sin(angle), np.cos(angle), np.tanh(df.mission_day / 60)])
        if kind == "nonlinear":

            for k in (-1, 0, 1):
                cols.extend(np.maximum(z - k, 0).T)
            for h in (2, 3, 4):
                cols.extend([np.sin(angle * h), np.cos(angle * h)])
    return np.column_stack(cols).astype(float)


def fit(df, kind):
    state = dict(crew=sorted(df.crew_id.unique()), lights=sorted(df.lighting_mode.unique()),
                 mean=df[CONTEXT].mean().tolist(), sd=df[CONTEXT].std().clip(lower=1e-6).tolist(), kind=kind)
    x = features(df, state, kind)
    weights = []
    for col in TARGETS:
        present = df[col].notna()
        a = x[present]
        weights.append(np.linalg.solve(a.T @ a + np.eye(a.shape[1]) * .01, a.T @ df.loc[present, col].to_numpy()).tolist())
    state["weights"] = weights
    return state


def predict(df, state):
    return features(df, state, state["kind"]) @ np.array(state["weights"]).T


def evidence(df, delta, scale):
    # Smooth signed deviations over the last hour, separately by astronaut.
    z = pd.DataFrame(delta / scale, columns=TARGETS)
    groups = np.cumsum((df.crew_id.ne(df.crew_id.shift()) | df.timestamp.diff().ne(pd.Timedelta(minutes=5))).to_numpy())
    smooth = z.groupby(groups).rolling(12, min_periods=6).mean().reset_index(level=0, drop=True).to_numpy()
    enough = np.isfinite(smooth).sum(axis=1) >= 4
    score = np.sqrt(np.nansum(smooth**2, axis=1) / np.maximum(np.isfinite(smooth).sum(axis=1), 1))
    score[~enough] = np.nan
    return score, smooth


def main():
    OUT.mkdir(exist_ok=True)
    df, events = load()
    day = (df.timestamp - START).dt.total_seconds() / 86400
    nominal = df.episode.eq("") & ~df.cabin_event
    train = day.between(.25, 219, inclusive="left") & nominal
    val = day.between(221, 292, inclusive="left") & nominal
    test = day.ge(294)
    original = day.lt(0)
    y = df[TARGETS].to_numpy()
    scale = df.loc[train, TARGETS].std().to_numpy()
    scores = {}
    best = np.inf
    for kind in ("personal_mean", "context_linear", "nonlinear"):
        model = fit(df[train], kind)
        mae = np.abs(y[val] - predict(df[val], model)).mean(axis=0)
        loss = float(np.mean(mae / scale))
        scores[kind] = loss
        if loss < best:
            best, selected = loss, model
    pred = predict(df, selected)
    delta = y - pred
    noise = np.sqrt(np.mean(delta[train]**2, axis=0))
    score, smooth = evidence(df, delta, noise)
    thresholds = np.nanquantile(score[val], [.99, .999])
    levels = np.select([~np.isfinite(score), score >= thresholds[1], score >= thresholds[0]],
                       ["Insufficient", "Critical", "Advisory"], default="Nominal")
    def mae(mask, values):
        return dict(zip(TARGETS, np.nanmean(np.abs(values[mask]), axis=0).tolist()))
    report = dict(validation_scaled_mae=scores, selected=selected["kind"], targets=TARGETS,
                  rows=df.source.value_counts().to_dict(), missing=df[TARGETS].isna().sum().to_dict(),
                  nominal_test_mae=mae(test & nominal, delta), original_transfer_mae=mae(original, delta),
                  thresholds=thresholds.tolist(), episodes=[])
    for row in events.itertuples():
        start, end = pd.Timestamp(row.start_utc), pd.Timestamp(row.end_utc)
        if start < START + pd.Timedelta(days=294) or end > df.timestamp.max() + pd.Timedelta(minutes=5):
            continue
        hit = df.loc[df.timestamp.between(start, end, inclusive="left") & df.crew_id.eq(row.crew_id)
                     & (score >= thresholds[0]), "timestamp"]
        report["episodes"].append(dict(crew=row.crew_id, scenario=row.scenario, start=str(start),
                                      delay_hours=None if hit.empty else (hit.min()-start).total_seconds()/3600))
    report["test_nominal_alert_fraction"] = float((score[test & nominal] >= thresholds[0]).mean())
    report["test_episode_alert_fraction"] = float((score[test & df.episode.ne("")] >= thresholds[0]).mean())
    # Compare historical-only and synthetic-only references on the same original last week.
    hist_test = original & day.ge(-7)
    hist = fit(df[day.lt(-9)], selected["kind"])
    report["original_last_week_mae"] = dict(historical=dict(zip(TARGETS,np.nanmean(abs(y[hist_test]-predict(df[hist_test],hist)),axis=0))),
                                             synthetic=mae(hist_test, delta))
    selected["outlook"], report["outlook"] = fit_outlook(df, score, day)
    selected.update(scale=noise.tolist(), thresholds=thresholds.tolist())
    (OUT/"model.json").write_text(json.dumps(selected, indent=2))
    (OUT/"metrics.json").write_text(json.dumps(report, indent=2))
    df.to_csv(OUT/"cleaned.csv.gz", index=False, compression={"method":"gzip","compresslevel":1})
    export(df, pred, delta, levels, score, smooth, selected["outlook"], OUT/"predictions.csv.gz")


def export(df, pred, delta, levels, score, smooth, outlook, path):
    result = df[["timestamp","crew_id"] + TARGETS].copy()
    for i, col in enumerate(TARGETS):
        result["expected_"+col] = pred[:, i]
        result["residual_"+col] = delta[:, i]
    result["score"] = score
    result["triage"] = levels
    result["largest_standardized_deviation"] = np.where(np.isfinite(score),
        np.array(TARGETS)[np.argmax(np.nan_to_num(abs(smooth)), axis=1)], "")
    add_outlook(result, score, outlook)
    result.to_csv(path, index=False, float_format="%.6g",
                  compression={"method":"gzip","compresslevel":1} if str(path).endswith(".gz") else None)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--score", help="Joined CSV with timestamp, mission_day, crew_id, lighting_mode and context")
    parser.add_argument("--output", default="scored.csv")
    args = parser.parse_args()
    if not args.score:
        main()
    else:
        state = json.loads((OUT/"model.json").read_text())
        df = pd.read_csv(args.score)
        df["timestamp"] = timestamps(df.timestamp)
        df = df.sort_values(["crew_id","timestamp"]).reset_index(drop=True)
        if df.duplicated(["crew_id","timestamp"]).any() or df[CONTEXT+["mission_day"]].isna().any().any():
            raise ValueError("Duplicate timestamps or incomplete context")
        for col in TARGETS:
            if col not in df:
                df[col] = np.nan
        pred = predict(df,state)
        delta = df[TARGETS].to_numpy()-pred
        score,smooth = evidence(df,delta,state["scale"])
        low,high = state["thresholds"]
        levels=np.select([~np.isfinite(score),score>=high,score>=low],["Insufficient","Critical","Advisory"],default="Nominal")
        export(df,pred,delta,levels,score,smooth,state["outlook"],args.output)



