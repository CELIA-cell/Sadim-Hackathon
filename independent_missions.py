"""Evaluate a frozen engine on freshly generated missions using the pack's audited simulator."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import zipfile
import numpy as np
import pandas as pd
from temporal import MODEL, OUT, ROOT, START, TARGETS, assess
from biometrics import predict,evidence

GENERATOR_SHA = "0d0babbcd8b0fa953dad422627451088f6eec1fbb182a167691033d79fc2f031"
SOURCE = {
    "crew_biometrics":("30240",30240),
    "cabin_environment":("6048",6048),
    "dtn_historical_packet_log":("5500",5500)
}


def generate(folder,seed):
    originals = folder/"originals"
    originals.mkdir()
    with zipfile.ZipFile(ROOT/"BioAstra_extended_synthetic_pack.zip") as z:
        code = z.read("documentation/generate_bioastra.py")
        if sha256(code).hexdigest()!=GENERATOR_SHA:
            raise ValueError("Review simulator revision before running it")
        for stem,(suffix,rows) in SOURCE.items():
            with z.open(stem+"_extended_synthetic.csv") as src, (originals/f"{stem}_{suffix}.csv").open("wb") as dst:
                for _ in range(rows+1):
                    dst.write(src.readline())
        name="countermeasures_inventory_and_links.json"
        (originals/name).write_bytes(z.read(name))
    code = code.decode().replace("SEED = 20261203",f"SEED = {seed}").replace("365, 288, 5 / 60","112, 288, 5 / 60")
    script=folder/"generate.py"
    script.write_text(code,encoding="utf-8")
    subprocess.run([sys.executable,str(script)],cwd=folder,check=True,stdout=subprocess.DEVNULL)
    return folder/"bioastra_extended"


def mission_data(folder):
    def fresh(stem):
        frame=pd.read_csv(folder/f"{stem}_extended_synthetic.csv").iloc[SOURCE[stem][1]:].copy()
        frame.timestamp=pd.to_datetime(frame.timestamp,utc=True)
        return frame
    df=fresh("crew_biometrics").merge(fresh("cabin_environment").drop(columns="mission_day"),
                                      on="timestamp",validate="many_to_one").sort_values(["crew_id","timestamp"]).reset_index(drop=True)
    events=pd.read_csv(folder/"documentation/synthetic_event_annotations.csv")
    env=pd.read_csv(folder/"documentation/synthetic_environment_events.csv")
    nominal=df.timestamp.ge(START+pd.Timedelta(hours=6))
    intervals=[]
    for table in (events,env):
        for e in table.itertuples():
            begin,end=pd.Timestamp(e.start_utc),pd.Timestamp(e.end_utc)
            mask=df.timestamp.between(begin,end,inclusive="left")
            if table is events:
                mask &= df.crew_id.eq(e.crew_id)
                if mask.any() and end<=df.timestamp.max()+pd.Timedelta(minutes=5):
                    intervals.append((e,begin,mask))
            nominal &= ~mask
    return df, nominal, intervals


def evaluate(folder,model):
    df,nominal,intervals=mission_data(folder)
    out=assess(df,model=model)
    legacy,_=evidence(df,df[TARGETS].to_numpy()-predict(df,model["ridge"]),model["ridge"]["scale"])
    result={}
    for name,active in [("ridge",pd.Series(legacy>=model["ridge"]["thresholds"][0])),
                        ("engine",out.triage.isin(["Advisory","Critical"]))]:
        onset=active & ~active.groupby(df.crew_id).shift(fill_value=False)
        delays=[]
        for e,begin,mask in intervals:
            first=df.loc[onset & mask,"timestamp"]
            delays.append(dict(crew=e.crew_id,scenario=e.scenario,start=str(begin),
                               active_at_start=bool(active[mask].iloc[0]),active_fraction=float(active[mask].mean()),
                               hours=None if first.empty else (first.min()-begin).total_seconds()/3600))
        result[name]=dict(delays=delays,nominal_openings_per_day=float((onset & nominal).sum()*288/nominal.sum()),
                          nominal_alert_fraction=float(active[nominal].mean()))
    result["nominal_critical_fraction"]=float(out.triage[nominal].eq("Critical").mean())
    result["nominal_mae"]={k:float(out.loc[nominal,"residual_"+k].abs().mean()) for k in TARGETS}
    result["rows"]=len(df)
    return result


if __name__=="__main__":
    raw=MODEL.read_bytes()
    report={"model_sha256":sha256(raw).hexdigest(),"generator_sha256":GENERATOR_SHA,"missions":{}}
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--seeds",nargs="+",type=int,default=[20270117,20270819,20280527])
    for seed in parser.parse_args().seeds:
        with tempfile.TemporaryDirectory(prefix="bioastra_mission_") as tmp:
            metrics=evaluate(generate(Path(tmp),seed),json.loads(raw))
        report["missions"][seed]=metrics
        print(seed,{k:metrics[k]["nominal_openings_per_day"] for k in ("ridge","engine")},flush=True)
    (OUT/"independent_missions.json").write_text(json.dumps(report,indent=2))
