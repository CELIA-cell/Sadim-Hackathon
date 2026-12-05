"""Independent perturbation replay on untouched raw windows of the final simulator block."""
import argparse
import json
import numpy as np
import pandas as pd
from temporal import MODEL, OUT, START, TARGETS, application, prepare

# Operational expectations for these artificial injections, in five-minute steps.
# Acute coherent change: Critical within 60 min. Moderate ramp: Advisory within 4h
# of the first half-amplitude point. Artifacts: no new Critical while exposed.
CASES = ("quiet", "single_spike", "sensor_bias", "paired_pressure_fault", "missing",
         "acute", "ramp", "moderate_pair", "acute_partial", "unknown_crew", "gap", "irrelevant_context")


def run(seed, repetitions, exclude=None, mission_seed=None):
    rng = np.random.default_rng(seed)
    model = json.loads(MODEL.read_text())
    if mission_seed is None:
        data = prepare(pd.read_csv(OUT/"cleaned.csv.gz"))
        data = data[data.timestamp.ge(START+pd.Timedelta(days=294))].copy()
        data["eligible"] = data.episode.isna() & ~data.cabin_event
    else:
        import tempfile
        from pathlib import Path
        from independent_missions import generate, mission_data
        with tempfile.TemporaryDirectory(prefix="bioastra_stress_") as tmp:
            data,nominal,_ = mission_data(generate(Path(tmp),mission_seed))
        data["eligible"] = nominal
    pools=[]
    for _,crew in data.groupby("crew_id"):
        clean = crew.eligible.astype(int)
        ends = np.flatnonzero(clean.rolling(432).sum().eq(432))
        pools.append((crew, ends))
    occupied = []
    if exclude:
        for r in json.loads(exclude.read_text())["records"]:
            if r["case"]=="quiet":
                center = pd.Timestamp(r["onset"])
                occupied.append((r["crew"],center-pd.Timedelta(hours=18),center+pd.Timedelta(hours=24)))
    records=[]
    for repeat in range(repetitions):
        crew,ends = pools[repeat % len(pools)]
        available = np.ones(len(ends),dtype=bool)
        for who,first,last in occupied:
            if who == crew.crew_id.iloc[0]:
                available &= ~((crew.timestamp.iloc[ends].to_numpy() >= first) &
                               (crew.timestamp.iloc[ends-431].to_numpy() <= last))
        if not available.any():
            raise ValueError("Too few independent windows for the requested repetitions")
        end = rng.choice(ends[available])
        source = crew.iloc[end-431:end+1].reset_index(drop=True)
        occupied.append((source.crew_id.iloc[0],source.timestamp.iloc[0],source.timestamp.iloc[-1]))
        start = int(rng.integers(150,210))
        for case in CASES:
            d=source.copy()
            idx=d.index[start:start+120]
            delay=deadline=None
            if case=="single_spike":
                d.loc[start,TARGETS[:2]] += [65,-45]
            elif case=="sensor_bias":
                d.loc[idx,TARGETS[0]]+=35
            elif case=="paired_pressure_fault":
                d.loc[idx,TARGETS[2:4]] += [28,18]
            elif case=="missing":
                d.loc[idx,TARGETS[:4]]=np.nan
            elif case=="unknown_crew":
                d["crew_id"]="unseen"
            elif case=="irrelevant_context":
                d["future_label"]=rng.normal(size=len(d))
            elif case=="gap":
                d=d.drop(index=d.index[start:start+36])
            elif case in ("acute","ramp","moderate_pair","acute_partial"):
                amp = rng.uniform(.9,1.1)
                shape=np.ones(len(idx)) if case in ("acute","acute_partial","moderate_pair") else np.minimum(1,np.arange(len(idx))/72)
                effect = [10,-8,0,0,0,.12] if case=="moderate_pair" else [26,-18,9,4,-1.0,.55]
                d.loc[idx,TARGETS] += shape[:,None]*amp*np.array(effect)
                if case=="acute_partial":
                    d.loc[idx,TARGETS[2:4]] = np.nan
            out=application(prepare(d),model)
            window=out[out.timestamp.between(source.timestamp.iloc[start],source.timestamp.iloc[start+119])]
            if case in ("acute","ramp","moderate_pair","acute_partial"):
                decision_time=source.timestamp.iloc[start+(36 if case=="ramp" else 0)]
                alert=window.triage.eq("Critical") if case in ("acute","acute_partial") else window.triage.isin(["Advisory","Critical"])
                previous = out.triage.shift()
                previously_active = previous.eq("Critical") if case in ("acute","acute_partial") else previous.isin(["Advisory","Critical"])
                first=window.loc[alert & ~previously_active.loc[window.index],"timestamp"]
                delay=None if first.empty else max(0,(first.min()-decision_time).total_seconds()/60)
                deadline=60 if case in ("acute","acute_partial") else 240
                passed=delay is not None and delay<=deadline
            elif case in ("missing","unknown_crew"):
                passed=window.triage.eq("Insufficient").all() and not window.priority_packet_requested.any()
            elif case=="gap":
                passed=window.triage.iloc[0]=="Insufficient"
            elif case=="irrelevant_context":
                passed=out.triage.equals(quiet.triage) and out.score.equals(quiet.score)
            else:
                passed=not window.triage.eq("Critical").any()
            if case=="quiet":
                quiet=out
            records.append(dict(case=case,crew=source.crew_id.iloc[0],onset=str(source.timestamp.iloc[start]),
                                passed=bool(passed),delay_min=delay,deadline_min=deadline))
    totals={case:sum(r["passed"] for r in records if r["case"]==case) for case in CASES}
    (OUT/f"stress_{seed}.json").write_text(json.dumps(dict(seed=seed,mission_seed=mission_seed,repetitions=repetitions,
              passed=totals,records=records),indent=2))
    print(totals)
    return all(x==repetitions for x in totals.values())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--seed",type=int,default=71319)
    p.add_argument("--repetitions",type=int,default=10)
    from pathlib import Path
    p.add_argument("--exclude",type=Path,help="Report whose windows must be excluded")
    p.add_argument("--mission-seed",type=int,help="Generate an independent 112-day mission for the backgrounds")
    args=p.parse_args()
    raise SystemExit(0 if run(args.seed,args.repetitions,args.exclude,args.mission_seed) else 1)
