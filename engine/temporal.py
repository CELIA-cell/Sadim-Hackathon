"""Offline temporal interpretation of BioAstra predictions."""
from pathlib import Path
import argparse
import json
import zipfile
import numpy as np
import pandas as pd

from biometrics import CONTEXT, TARGETS, OUT, ROOT, START, evidence, predict, timestamps
import episode_detector
from outlook import add_outlook, fit_outlook, fit_onset

VARS = TARGETS + ["sleep_hours_last_24h", "co2_ppm", "ambient_radiation_usv_hr"]
MODEL = OUT / "temporal_model.json"


def prepare(df):
    df = df.copy()
    df["timestamp"] = timestamps(df.timestamp)
    for name in TARGETS:
        if name not in df:
            df[name] = np.nan
    for name in TARGETS + CONTEXT + ["mission_day"]:
        df[name] = pd.to_numeric(df[name], errors="coerce").replace([np.inf,-np.inf],np.nan)
    if df.timestamp.isna().any() or df.crew_id.isna().any():
        raise ValueError("Missing timestamp or crew identifier")
    if df.duplicated(["crew_id", "timestamp"]).any():
        raise ValueError("Duplicate crew/time key")
    return df.sort_values(["crew_id", "timestamp"]).reset_index(drop=True)


def reference(df, residual, mask):
    # Conditional empirical residual intervals from pre-test reference periods.
    table = {}
    values = np.column_stack([residual, df[VARS[6:]]])
    for (crew, light), rows in df[mask].groupby(["crew_id", "lighting_mode"]).groups.items():
        q = np.nanquantile(values[rows], [.05, .5, .95], axis=0)
        table[crew+"|"+light] = q.tolist()
    return table


def signals(df, model):
    usable = (df.crew_id.isin(model["ridge"]["crew"]) & df.lighting_mode.isin(model["ridge"]["lights"])
              & np.isfinite(df[CONTEXT+["mission_day"]]).all(axis=1))
    pred = np.full((len(df),6),np.nan)
    if usable.any():
        pred[usable] = predict(df[usable],model["ridge"])
    if "mission_offsets" in model:
        for (who,slot),idx in df.groupby([df.crew_id,df.timestamp.dt.hour//4]).groups.items():
            offset = model["mission_offsets"].get(str(who)+"|"+str(slot))
            if offset is not None:
                pred[idx] += offset
    data = np.column_stack([df[TARGETS]-pred,df[VARS[6:]]])
    q = np.full((3,len(df),len(VARS)),np.nan)
    for (crew,light),idx in df.groupby(["crew_id","lighting_mode"]).groups.items():
        key = str(crew)+"|"+str(light)
        if key in model["reference"]:
            q[:,idx,:] = np.array(model["reference"][key])[:,None,:]
    # Update only after a complete quiet six-hour block. An offset learned in
    # one block can affect only later predictions of the same crew member.
    correction = np.zeros_like(pred)
    buckets = df.timestamp.dt.floor("6h")
    for _, group in df.groupby("crew_id"):
        offset = np.zeros(6)
        for _, idx in group.groupby(buckets.loc[group.index],sort=False).groups.items():
            correction[idx] = offset
            if len(idx) != 72 or not usable.iloc[idx].all():
                continue
            half = np.maximum((q[2,idx]-q[0,idx])/2,1e-5)
            errors = data[idx]-q[1,idx]
            errors[:,:6] -= offset
            zblock = errors/half
            if not np.isfinite(zblock).all():
                continue
            # Protect against sustained multivariate, sleep and cabin deviations.
            hourly = zblock.reshape(6,12,-1).mean(axis=1)
            if np.max(np.abs(hourly)) > 1 or np.max(np.abs(zblock)) > 4:
                continue
            cap = .4*np.median(half[:,:6],axis=0)
            offset = np.clip(offset + .02*np.median(errors[:,:6],axis=0),-cap,cap)
    pred += correction
    data[:,:6] -= correction
    z = (data-q[1])/np.maximum((q[2]-q[0])/2,1e-5)
    good = usable & (np.isfinite(z[:,:6]).sum(axis=1)>=4)
    z[~good] = np.nan
    groups = (df.crew_id.ne(df.crew_id.shift()) | df.timestamp.diff().ne(pd.Timedelta(minutes=5))
              | ~good | ~good.shift(fill_value=False)).cumsum()
    frame = pd.DataFrame(z).clip(-12,12)
    def smooth(span, minimum):
        return frame.groupby(groups,sort=False).ewm(span=span,min_periods=minimum,adjust=False).mean().droplevel(0).reindex(df.index).to_numpy(copy=True)
    fast, slow = smooth(5,3),smooth(48,6)
    # Directional context evidence: poor sleep, elevated CO2 or ambient radiation.
    for a in (fast,slow):
        a[:,6] = np.minimum(a[:,6],0)
        a[:,7:] = np.maximum(a[:,7:],0)
    def strength(arr):
        top = np.sort(np.nan_to_num(abs(arr[:,:6])),axis=1)[:,-2:]
        context = np.max(np.nan_to_num(abs(arr[:,6:])),axis=1)
        return top.mean(axis=1) * (1 + .2*np.minimum(context,2))
    f,s = strength(fast),strength(slow)
    score = np.maximum(f,s*1.4)
    drivers = np.where((f>=s*1.4)[:,None],fast,slow)
    score[~good | (np.isfinite(fast[:,:6]).sum(axis=1)<4)] = np.nan
    reference_score,_ = evidence(df, df[TARGETS].to_numpy() - pred, model["ridge"]["scale"])
    confirmation = reference_score / model["ridge"]["thresholds"][0]
    # Local change compares two disjoint windows using only past measurements.
    # The absolute anchor prevents a recovery from looking like a new adverse drift.
    signed = pd.DataFrame(z[:,:6]).clip(-8,8)
    recent = signed.groupby(groups).rolling(12,min_periods=9).mean().droplevel(0)
    history = signed.groupby(groups).shift(12).groupby(groups).rolling(216,min_periods=72).mean().droplevel(0)
    change = (recent-history).to_numpy()
    anchored = np.maximum(0,np.minimum(np.abs(change),np.sign(change)*recent.to_numpy()))
    # Require support from independent sensor families; pressure channels share one family.
    family = np.column_stack([anchored[:,0],anchored[:,1],np.fmax(anchored[:,2],anchored[:,3]),anchored[:,4],anchored[:,5]])
    early = np.sort(np.nan_to_num(family),axis=1)[:,-2]
    # A single reading or repeated output from a missing channel cannot sustain severity.
    sustained = signed.groupby(groups).rolling(6,min_periods=5).median().droplevel(0).to_numpy(copy=True)
    sustained[~np.isfinite(z[:,:6])] = np.nan
    strength_by_system = np.column_stack([np.fmax(abs(sustained[:,0]),abs(sustained[:,1])),
        np.fmax(abs(sustained[:,2]),abs(sustained[:,3])),abs(sustained[:,4]),abs(sustained[:,5])])
    corroboration = np.sort(np.nan_to_num(strength_by_system),axis=1)[:,-2]
    # Persistent deviations across cardiac timing and temperature. Winsorizing each
    # contribution limits the influence of a single failed sensor.
    long_mean = signed.groupby(groups).rolling(24,min_periods=18).mean().droplevel(0).to_numpy()
    direction = np.array([1.,-1.,1.])
    cols = [0,1,5]
    absolute = long_mean[:,cols]*direction
    relative = (long_mean[:,cols]-history.to_numpy()[:,cols])*direction
    components = np.minimum(absolute,relative).clip(-1,2)
    pattern = np.sum(components,axis=1)/3
    pattern[(components>.25).sum(axis=1)<3] = 0
    pattern = np.nan_to_num(pattern)
    available = np.isfinite(data[:,:6]) & np.isfinite(q[0,:,:6])
    covered = ((data[:,:6]>=q[0,:,:6]) & (data[:,:6]<=q[2,:,:6]) & available).sum(axis=1)
    agreement = pd.Series(covered/np.maximum(available.sum(axis=1),1)).where(good)
    # Measure transfer on the preceding six hours, ending two hours before now.
    prior_coverage = agreement.groupby(groups).shift(24).groupby(groups).rolling(72,min_periods=48).mean().droplevel(0).to_numpy()
    # Compare a two-hour shift with the subject's recent baseline. A component
    # only contributes if the local change and the absolute residual agree.
    diff = long_mean-history.to_numpy()
    vector = np.sign(diff)*np.minimum(abs(diff),np.maximum(np.sign(diff)*long_mean,0))
    vector = np.nan_to_num(vector).clip(-2,2)
    return pred,q,score,drivers,confirmation,early,corroboration,pattern,prior_coverage,vector


def joint_change(vector,model):
    # Ignore the largest single-family fault by requiring a second affected family.
    family = np.column_stack([np.fmax(abs(vector[:,0]),abs(vector[:,1])),
        np.fmax(abs(vector[:,2]),abs(vector[:,3])),abs(vector[:,4]),abs(vector[:,5])])
    second = np.sort(family,axis=1)[:,-2]
    distance = np.sqrt(np.maximum(0,np.sum((vector@np.asarray(model["precision"]))*vector,axis=1)))
    return distance*np.minimum(1,second)


def rapid_changes(df,residual):
    # Compare a 15-min median with the previous hour, keeping the samples disjoint.
    good = np.isfinite(residual).sum(axis=1)>=4
    groups = (df.crew_id.ne(df.crew_id.shift()) | df.timestamp.diff().ne(pd.Timedelta(minutes=5)) |
              ~good | ~np.r_[False,good[:-1]]).cumsum()
    values=pd.DataFrame(residual)
    current=values.groupby(groups).rolling(3,min_periods=3).median().droplevel(0)
    earlier=values.groupby(groups).shift(3).groupby(groups).rolling(12,min_periods=9).median().droplevel(0)
    return abs(current-earlier).to_numpy()


def rapid_strength(change,scale):
    z=change/np.asarray(scale)
    families=np.column_stack([np.fmax(z[:,0],z[:,1]),np.fmax(z[:,2],z[:,3]),z[:,4],z[:,5]])
    ordered=np.sort(np.nan_to_num(families),axis=1)
    return np.sqrt(ordered[:,-2]*ordered[:,-3])


def triage(scores, drivers, crews, times, threshold, confirmation=None, early=None,
           early_limit=np.inf, corroboration=None, rapid=None):
    if confirmation is None:
        confirmation = np.ones(len(scores))
    if early is None:
        early = np.zeros(len(scores))
    if corroboration is None:
        corroboration = np.sort(abs(drivers[:,:6]),axis=1)[:,-2]
    if rapid is None:
        rapid = np.zeros(len(scores),dtype=bool)
    level = np.zeros(len(scores),dtype=np.int8)
    labels = np.zeros(len(scores),dtype=np.int64)
    severe = (corroboration>=2.6) & (scores>=1.4*threshold) & (confirmation>=1.05)
    severe |= rapid
    counter = state = recovery = escalation = downgrade = emerging = 0
    last_valid = None
    for i,score in enumerate(scores):
        if i==0 or crews[i]!=crews[i-1] or times[i]-times[i-1]>1800:
            last_valid = None
            state = recovery = escalation = downgrade = emerging = 0
        elif times[i]-times[i-1]!=300:
            recovery = escalation = downgrade = emerging = 0
        if not np.isfinite(score) or not np.isfinite(confirmation[i]):
            recovery = escalation = downgrade = emerging = 0
            level[i] = -1
            labels[i] = counter if state else 0
            continue
        if last_valid is not None and times[i]-last_valid>1800:
            state = recovery = escalation = downgrade = emerging = 0
        last_valid = times[i]
        emerging = emerging+1 if early[i]>=early_limit else 0
        if not state and ((score>=threshold and confirmation[i]>=.95) or emerging>=3 or rapid[i]):
            state = 1
            counter = times[i]
        if state:
            escalation = escalation+1 if severe[i] else 0
            if escalation>=3:
                state = 2
            downgrade = downgrade+1 if not severe[i] else 0
            if state==2 and downgrade>=3:
                state = 1
            quiet = (score<.75*threshold or confirmation[i]<.90) and emerging==0 and not rapid[i]
            recovery = recovery+1 if quiet else 0
            if recovery>=6:
                state = recovery = 0
        level[i] = state
        labels[i] = counter if state else 0
    return level,labels


def burden(active, eligible, crew):
    mask = active & np.asarray(eligible)
    starts = mask & ~(np.r_[False,mask[:-1]] & np.r_[False,crew[:-1]==crew[1:]])
    return float(starts.sum()*288/np.sum(eligible))


def protocol_options(out, model, inventory):
    """Return an authorized option for human review, using the supplied stock snapshot."""
    option = np.full(len(out), "", dtype=object)
    status = np.full(len(out), "", dtype=object)
    active = out.triage.isin(["Advisory", "Critical"])
    indication = np.full(len(out), "", dtype=object)
    for rank in (2, 1):
        driver = out[f"driver_{rank}"]
        direction = out[f"signed_evidence_{rank}"]
        indication[(driver=="sleep_hours_last_24h") & (direction<0)] = "Circadian_Sleep_Debt"
        indication[(driver=="ambient_radiation_usv_hr") & (direction>0)] = "Elevated_Radiation_Exposure"
    for protocol in model["protocols"]:
        match = active & (indication==protocol["indication"])
        resource = protocol["required_resource"]
        if resource is None or inventory.get(resource,0)>=protocol["units_per_use"]:
            option[match] = protocol["action_id"]
            status[match] = "available_for_review"
        else:
            status[match] = "insufficient_stock"
    status[active & (status=="")] = "commander_review"
    out["simulated_protocol_option"] = option
    out["protocol_status"] = status


def application(df,model,inventory=None,*,computed=None):
    pred,q,score,drivers,confirmation,early,corroboration,pattern,prior_coverage,vector = signals(df,model) if computed is None else computed
    crew = df.crew_id.to_numpy()
    times = df.timestamp.array.as_unit("s").asi8
    learned = episode_detector.evidence(episode_detector.design(drivers,early,confirmation),model["episode_weights"])
    compatible = prior_coverage>=model["coverage_floor"]
    joint = joint_change(vector,model)
    slow_evidence = np.maximum(pattern-model["pattern_limit"],joint/model["joint_limit"]-1)
    alert_evidence = np.maximum(learned-model["early_limit"],np.where(compatible,slow_evidence,-np.inf))
    rapid_ratio = np.full(len(df),np.nan)
    if "rapid_reference" in model:
        change = rapid_changes(df,df[TARGETS].to_numpy()-pred)
        for who,indices in df.groupby("crew_id").groups.items():
            if who in model["rapid_reference"]:
                profile=model["rapid_reference"][who]
                rapid_ratio[indices]=rapid_strength(change[indices],profile["scale"])/profile["limit"]
    level,ids = triage(score,drivers,crew,times,model["threshold"],confirmation,alert_evidence,0.,corroboration,rapid_ratio>=1)
    out = df[["timestamp","crew_id"]+TARGETS].copy()
    for i,k in enumerate(TARGETS):
        out["expected_"+k] = pred[:,i]
        out["lower_"+k] = pred[:,i]+q[0,:,i]
        out["upper_"+k] = pred[:,i]+q[2,:,i]
        out["residual_"+k] = df[k]-pred[:,i]
    out["score"] = score
    if "rapid_reference" in model:
        out["rapid_change_ratio"] = rapid_ratio
    out["triage"] = np.array(["Nominal","Advisory","Critical","Insufficient"])[level]
    out["episode_id"] = ids
    out["reference_agreement"] = prior_coverage
    out["reference_status"] = np.select([~np.isfinite(prior_coverage),~compatible],["warming_up","shifted"],default="within_calibration")
    out["joint_change_evidence"] = np.where(np.isfinite(score),joint,np.nan)
    out["persistent_pattern_evidence"] = np.where(np.isfinite(score),pattern,np.nan)
    out["episode_log_odds"] = np.where(np.isfinite(score),learned,np.nan)
    out["local_change_evidence"] = early
    out["independent_system_evidence"] = corroboration
    # Context stays visible even when biometrics are consistent with the exposure.
    bounds = q[:,:,6:]
    ctx = df[VARS[6:]].to_numpy()
    for j,k in enumerate(VARS[6:]):
        within = ctx[:,j]>=bounds[0,:,j] if j==0 else ctx[:,j]<=bounds[2,:,j]
        out["context_"+k] = np.where(~np.isfinite(bounds[1,:,j]) | ~np.isfinite(ctx[:,j]),
                                     "unknown",np.where(within,"within_reference","outside_reference"))
    top = np.argsort(-np.nan_to_num(abs(drivers)),axis=1)[:,:2]
    for j,idx in enumerate(top.T,1):
        values = drivers[np.arange(len(df)),idx]
        out[f"driver_{j}"] = np.where(np.isfinite(score)&(abs(values)>0),np.array(VARS)[idx],"")
        out[f"signed_evidence_{j}"] = np.where(np.isfinite(score),values,np.nan)
    protocol_options(out, model, model["initial_inventory"] if inventory is None else inventory)
    prior = out.triage.mask(out.triage.eq("Insufficient")).groupby(out.crew_id).ffill().groupby(out.crew_id).shift()
    out["priority_packet_requested"] = out.triage.eq("Critical") & prior.ne("Critical")
    out["priority_event_key"] = np.where(out.priority_packet_requested, out.crew_id.astype(str)+"|"+out.timestamp.astype(str)+"|Critical","")
    forecast_score = np.where(level>=0,score,np.nan)
    add_outlook(out,forecast_score,model["outlook"])
    onset = model["onset"]
    probs = np.array(onset["rates"])[np.searchsorted(onset["edges"],score)] if onset["mode"]=="score_bins" else onset["prior"]
    out["new_scenario_within_48h"] = np.where(np.isfinite(forecast_score),probs,np.nan)
    out["onset_forecast_method"] = onset["mode"]
    return out


def assess(history, inventory=None, model=None):
    """Run an offline replay of joined crew/cabin observations in UTC, in any row order."""
    if model is None:
        model = json.loads(MODEL.read_text())
    if model.get("decision_version") != 2 or "joint_limit" not in model:
        raise ValueError("Incompatible temporal model. Rebuild with python temporal.py.")
    required = {"timestamp","crew_id","lighting_mode","mission_day",*CONTEXT}
    missing = required.difference(history.columns)
    if missing:
        raise ValueError("Missing input columns: " + ", ".join(sorted(missing)))
    if history.empty:
        raise ValueError("Supply at least one observation")
    if inventory is not None and (not isinstance(inventory,dict) or any(
            isinstance(v,bool) or not isinstance(v,(float,int)) or not np.isfinite(v) or v<0
            for v in inventory.values())):
        raise ValueError("Inventory must map resources to finite nonnegative quantities")
    prepared = prepare(history)
    if "mission_reference_end" in model and prepared.timestamp.min()<=pd.Timestamp(model["mission_reference_end"]):
        raise ValueError("Score only observations after the mission reference cutoff")
    return application(prepared,model,inventory)


def benchmark():
    df = prepare(pd.read_csv(OUT/"cleaned.csv.gz"))
    day = (df.timestamp-START).dt.total_seconds()/86400
    nominal = df.episode.isna() & ~df.cabin_event
    val = nominal & day.between(243,292,inclusive="left")
    df["episode"] = df.episode.fillna("")
    test = day>=294
    ridge = json.loads((OUT/"model.json").read_text())
    pred = predict(df,ridge)
    residual = df[TARGETS].to_numpy()-pred
    model = dict(ridge=ridge,reference=reference(df,residual,nominal & day.between(221,241,inclusive="left")))
    computed = signals(df,model)
    adapted,q,score,drivers,confirmation,early,corroboration,pattern,prior_coverage,vector = computed
    crew = df.crew_id.to_numpy()
    times = df.timestamp.array.as_unit("s").asi8
    old,_ = evidence(df,residual,ridge["scale"])
    base = old>=ridge["thresholds"][0]
    budget = burden(base,val,crew)
    # Preserve complete validation histories, including episodes between nominal blocks.
    v = day.between(243,292,inclusive="left").to_numpy()
    x = episode_detector.design(drivers,early,confirmation)
    hourly = (day>=.25) & (day<219) & df.timestamp.dt.minute.eq(0) & np.isfinite(score)
    model["episode_weights"] = episode_detector.fit(x[hourly],df.episode.ne("").to_numpy()[hourly])
    learned = episode_detector.evidence(x,model["episode_weights"])
    model["early_limit"] = float(np.quantile(learned[val],.998))
    model["coverage_floor"] = float(np.nanquantile(prior_coverage[val],.05))
    reference_fit = nominal & day.between(.25,219,inclusive="left") & np.any(vector!=0,axis=1)
    cov = np.cov(vector[reference_fit].T)
    model["precision"] = np.linalg.inv(cov+.10*np.diag(np.diag(cov))+.01*np.eye(6)).tolist()
    model["joint_limit"] = float(np.quantile(joint_change(vector,model)[val],.999))
    model["pattern_limit"] = float(np.quantile(pattern[val],.999))
    compatible = prior_coverage>=model["coverage_floor"]
    joint = joint_change(vector,model)
    slow_evidence = np.maximum(pattern-model["pattern_limit"],joint/model["joint_limit"]-1)
    alert_evidence = np.maximum(learned-model["early_limit"],np.where(compatible,slow_evidence,-np.inf))
    candidates = []
    for quantile in [.95,.97,.98,.985,.99,.995,.997,.999]:
        threshold = float(np.nanquantile(score[val],quantile))
        levels,_ = triage(score[v],drivers[v],crew[v],times[v],threshold,confirmation[v],alert_evidence[v],0.,corroboration[v])
        rate = burden(levels>0,nominal[v],crew[v])
        candidates.append((threshold,rate,float((levels[nominal[v]]>0).mean())))
    feasible = [pair for pair in candidates if pair[1]<=budget and pair[2]<=float(base[val].mean())]
    model["threshold"] = min(feasible or candidates,key=lambda p:abs(p[1]-budget))[0]
    model["outlook"], outlook = fit_outlook(df,score,day)
    with zipfile.ZipFile(ROOT/"BioAstra_extended_synthetic_pack.zip") as archive:
        catalog = json.loads(archive.read("countermeasures_inventory_and_links.json"))
    model.update(protocols=catalog["permitted_countermeasures"],initial_inventory=catalog["shipboard_inventory"])
    model["onset"], onset_metrics = fit_onset(df,score,day)
    model["decision_version"] = 2
    result = application(df,model,computed=computed)
    report_critical = {label:float(result.triage[mask].eq("Critical").mean()) for label,mask in [("official",day<0),("nominal_test",test & nominal)]}
    current = result.triage.isin(["Advisory","Critical"]).to_numpy()
    with zipfile.ZipFile(ROOT/"BioAstra_extended_synthetic_pack.zip") as archive:
        events = pd.read_csv(archive.open("documentation/synthetic_event_annotations.csv"))
    report = dict(onset_metrics=onset_metrics,critical_fraction=report_critical,validation_budget=budget,validation_candidates=candidates,threshold=model["threshold"],
                  outlook=outlook,interval_coverage=dict(zip(TARGETS,(((df[TARGETS].to_numpy()-adapted)>=q[0,:,:6]) &
                  ((df[TARGETS].to_numpy()-adapted)<=q[2,:,:6]))[test & nominal].mean(axis=0))))
    for name,active in [("old",base),("temporal",current)]:
        delays = []
        for e in events.itertuples():
            start,end = pd.Timestamp(e.start_utc),pd.Timestamp(e.end_utc)
            if end<=start or start>=df.timestamp.max() or start<START+pd.Timedelta(days=294) or end>df.timestamp.max()+pd.Timedelta(minutes=5):
                continue
            idx = np.flatnonzero((crew==e.crew_id)&df.timestamp.between(start,end,inclusive="left"))
            # Require a new alert onset inside the annotated interval.
            starts = idx[active[idx] & ~active[idx-1]]
            delays.append(None if not len(starts) else (df.timestamp.iloc[starts[0]]-start).total_seconds()/3600)
        report[name] = dict(delays_hours=delays,test_nominal_alerts_per_crew_day=burden(active,test & nominal,crew),
                            test_nominal_time_alert=float(active[test & nominal].mean()),
                            original_time_alert=float(active[day<0].mean()))
    (OUT/"temporal_metrics.json").write_text(json.dumps(report,indent=2))
    result[test].to_csv(OUT/"temporal_replay.csv.gz",index=False,float_format="%.5g",
                        compression={"method":"gzip","compresslevel":1})
    temporary = MODEL.with_suffix(".tmp")
    temporary.write_text(json.dumps(model))
    temporary.replace(MODEL)
    print(json.dumps({k:report[k] for k in ("old","temporal","outlook")},indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--score")
    parser.add_argument("--model",type=Path,default=MODEL,help="Frozen model or explicit mission calibration")
    parser.add_argument("--output",default="temporal_predictions.csv")
    parser.add_argument("--inventory",help="Current onboard stock as a resource-to-quantity JSON object")
    args=parser.parse_args()
    if args.score:
        inventory = json.loads(Path(args.inventory).read_text()) if args.inventory else None
        assess(pd.read_csv(args.score),inventory,json.loads(args.model.read_text())).to_csv(args.output,index=False)
    else:
        benchmark()




