"""Explicit personal baseline calibration; score subsequent mission dates with a separate artifact."""
import argparse
import copy
import json
from pathlib import Path
import numpy as np
import pandas as pd
from temporal import OUT, MODEL, START, TARGETS, CONTEXT, assess, prepare, predict, reference, rapid_changes, rapid_strength


def calibrate(df, base):
    if "episode" in df and df.episode.fillna("").ne("").any():
        raise ValueError("Exclude annotated health episodes from the mission reference")
    if "cabin_event" in df and df.cabin_event.astype(str).str.lower().eq("true").any():
        raise ValueError("Exclude cabin events from the mission reference")
    if "baseline_eligible" in df and not df.baseline_eligible.astype(str).str.lower().eq("true").all():
        raise ValueError("Only reference-eligible rows may be used")
    df = prepare(df)
    model = copy.deepcopy(base)
    if "mission_offsets" in base:
        raise ValueError("Start from the frozen simulation reference")
    if not np.isfinite(df[CONTEXT+["mission_day"]]).all().all():
        raise ValueError("Incomplete calibration context")
    # Separate offset estimation from interval estimation by whole UTC days.
    dates = df.timestamp.dt.floor("D")
    days = sorted(dates.unique())
    if len(days)<9:
        raise ValueError("At least nine approved days are required")
    cutoff = days[-3]
    fit = dates.lt(cutoff)
    residual = df[TARGETS]-predict(df,base["ridge"])
    offsets={}
    for (crew,slot),idx in df.groupby([df.crew_id,df.timestamp.dt.hour//4]).groups.items():
        sample = idx[fit.iloc[idx]]
        daily = residual.iloc[sample].groupby(dates.iloc[sample]).median().dropna()
        if len(daily)<5:
            raise ValueError(f"Insufficient reference observations for {crew} at slot {slot}")
        offset = daily.median().to_numpy()
        offsets[str(crew)+"|"+str(slot)] = offset.tolist()
        residual.iloc[idx] = residual.iloc[idx].to_numpy()-offset
    for crew,g in df.groupby("crew_id"):
        if g.timestamp.dt.hour.floordiv(4).nunique()!=6:
            raise ValueError(f"Incomplete daily cycle for {crew}")
    ref = reference(df,residual.to_numpy(),~fit)
    for key,q in ref.items():
        x=np.array(q)
        who,light=key.split("|")
        cell = df[~fit & df.crew_id.eq(who) & df.lighting_mode.eq(light)]
        if cell[TARGETS].count().min()<72 or cell.timestamp.dt.date.nunique()<3 or not np.isfinite(x).all():
            raise ValueError(f"Insufficient interval calibration for {key}")
        # Keep a floor on dispersion when approved sessions contain nearly constant readings.
        floor=(np.array(base["reference"][key])[2]-np.array(base["reference"][key])[0])*.15
        x[0]=np.minimum(x[0],x[1]-floor)
        x[2]=np.maximum(x[2],x[1]+floor)
        ref[key]=x.tolist()
    for who in df.crew_id.unique():
        if any(str(who)+"|"+light not in ref for light in base["ridge"]["lights"]):
            raise ValueError(f"Missing lighting reference for {who}")
    changes=rapid_changes(df,residual.to_numpy())
    model["rapid_reference"]={}
    for who,idx in df.groupby("crew_id").groups.items():
        scale=np.maximum(np.nanquantile(changes[idx[fit.iloc[idx]]],.75,axis=0),np.asarray(base["ridge"]["scale"])*.10)
        held=rapid_strength(changes[idx[~fit.iloc[idx]]],scale)
        limit=float(np.quantile(held,.999))
        if not np.isfinite(scale).all() or not np.isfinite(limit) or limit<=0:
            raise ValueError("Insufficient short-term variation in mission baseline")
        model["rapid_reference"][who]=dict(scale=scale.tolist(),limit=limit)
    model["reference"].update(ref)
    model["mission_offsets"]=offsets
    model["mission_reference_end"]=str(df.timestamp.max())
    return model


def demo():
    df=prepare(pd.read_csv(OUT/"cleaned.csv.gz").query("source == 'hackathon'"))
    first=df.timestamp.min().floor("D")
    cal=df[df.timestamp<first+pd.Timedelta(days=10)].copy()
    test=df[df.timestamp>=first+pd.Timedelta(days=14)].copy()
    base=json.loads(MODEL.read_text())
    adapted=calibrate(cal,base)
    result={}
    for name,state in [("simulation",base),("candidate",adapted)]:
        out=assess(test,model=state)
        coverage={}
        for k in TARGETS:
            valid=out[k].notna()
            coverage[k]=float(out.loc[valid,k].between(out.loc[valid,"lower_"+k],out.loc[valid,"upper_"+k]).mean())
        result[name]=dict(rows=len(out),mae={k:float(out["residual_"+k].abs().mean()) for k in TARGETS},
                          coverage=coverage,critical_fraction=float(out.triage.eq("Critical").mean()),
                          alert_fraction=float(out.triage.isin(["Critical","Advisory"]).mean()),
                          shifted_fraction=float(out.reference_status.eq("shifted").mean()))
        # Paired, scheduled perturbations on the held-out official week. Only credit
        # new Critical decisions when the unmodified trajectory stays below Critical.
        perturb=test.copy()
        windows=[]
        for crew,g in test.groupby("crew_id"):
            for pos in (216,733,1344,432,913,1728):
                idx=g.index[pos:pos+18]
                fresh=pos in (432,913,1728)
                effect=np.array([24,-20,7,4,-1.1,.58]) if fresh else np.array([26,-18,9,4,-1,.55])
                perturb.loc[idx,TARGETS]+=effect
                windows.append((crew,g.loc[idx[0],"timestamp"],fresh))
        challenged=assess(perturb,model=state)
        responses=[]
        for crew,begin,fresh in windows:
            mask=out.crew_id.eq(crew)&out.timestamp.between(begin,begin+pd.Timedelta(minutes=55))
            control=out.loc[mask,"triage"].eq("Critical").any()
            first=challenged.loc[mask & challenged.priority_packet_requested,"timestamp"]
            responses.append(dict(crew=crew,start=str(begin),fresh_probe=fresh,control_critical=bool(control),
                                  minutes=None if first.empty else (first.min()-begin).total_seconds()/60))
        result[name]["paired_injections"]=responses
    result["calibration_end"]=str(cal.timestamp.max())
    result["test_start"]=str(test.timestamp.min())
    (OUT/"official_calibration_trial.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--approved-csv",type=Path,help="Joined mission rows explicitly approved as reference")
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    if not args.approved_csv:
        demo()
    else:
        if not args.output or args.output.exists():
            p.error("Choose a new --output model path")
        profile=calibrate(pd.read_csv(args.approved_csv),json.loads(MODEL.read_text()))
        with args.output.open("x") as dest:
            json.dump(profile,dest,indent=2)
