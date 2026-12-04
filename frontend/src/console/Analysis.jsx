import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  BedDouble,
  ClipboardList,
  History,
  HeartPulse,
  SlidersHorizontal,
  CircleCheck,
  TriangleAlert,
} from "lucide-react";
import { Badge, Callout, EventTable, PanelHead, CrewPicker } from "./Instruments";
import { biomarkers, linkProfiles, markerHistory, stamp } from "./mission";

function Baselines({ member, showHistory, children }) {
  const readings = biomarkers.map(marker => {
    const baseline = member[marker.base];
    const value = member[marker.field];
    return { ...marker, baseline, value, change: (value / baseline - 1) * 100,
      history: showHistory ? markerHistory(member, marker) : null };
  });
  const limit = Math.max(50, ...readings.map(r => Math.abs(r.change)));
  return (
    <section className="panel">
      <PanelHead icon={SlidersHorizontal} end="14 sols">
        Change from baseline
      </PanelHead>
      <div className="plate-body baseline-chart">
        {readings.map(({ field, name, baseline, value, unit, change, history }) => (
          <div className="baseline-reading" key={field}>
            <div><strong>{name}</strong><small>Reference {baseline} {unit}</small></div>
            {history ? <BaselineHistory values={history} baseline={baseline} unit={unit} /> : <div className="deviation-track" aria-hidden="true">
              <i style={{ left: Math.min(50, 50 + change / limit * 50) + "%", width: Math.abs(change) / limit * 50 + "%" }} />
            </div>}
            <div><b>{value} {unit}</b><small>{change > 0 ? "+" : ""}{Number(change.toFixed(1))}%</small></div>
          </div>
        ))}
        {children}
      </div>
    </section>
  );
}

function BaselineHistory({ values, baseline, unit }) {
  const range = Math.max(...values.map(value => Math.abs(value - baseline)), 0.01);
  const y = value => 17 - (value - baseline) / range * 14;
  const points = values.map((value, index) => [index * 160 / (values.length - 1), y(value)].join(",")).join(" ");
  return (
    <svg className="diagnostic-history" viewBox="0 0 160 34" preserveAspectRatio="none"
      role="img" aria-label={`Trend over 14 sols, from ${values[0]} to ${values.at(-1)} ${unit}`}>
      <line x2="160" y1="17" y2="17" />
      <polyline points={points} fill="none" stroke="currentColor" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

function ForecastPlot({ member, horizon }) {
  // This training index summarizes the three relative deviations. The scenario
  // extrapolates their recent direction with diminishing weight at each step.
  const histories = biomarkers.map(marker => markerHistory(member, marker));
  function indexAt(sample) {
    const change = biomarkers.reduce((sum, marker, i) => {
      const direction = marker.field === "hr" ? 1 : -1;
      const baseline = member[marker.base];
      return sum + Math.max(0, direction * (histories[i].at(sample) - baseline) / baseline);
    }, 0);
    return Math.min(100, Math.round(100 * change / 1.8));
  }
  const current = indexAt(-1);
  const dailyChange = (current - indexAt(-3)) / 2;
  const data = [current];
  let projected = current;
  for (let step = 1; step <= horizon / 12; step++) {
    projected += dailyChange * 0.5 * 0.75 ** (step - 1);
    data.push(Math.max(0, Math.min(100, Math.round(projected))));
  }
  const coords = data.map((risk, i) => [
    38 + (i * 540) / (data.length - 1),
    148 - risk * 1.22,
  ]);
  const points = coords.map((p) => p.join(",")).join(" ");
  return (
    <div className="forecast-plot">
      <div className="forecast-summary">
        <div><span>Current index</span><strong>{current}<small> / 100</small></strong></div>
        <ArrowRight size={19} />
        <div><span>At +{horizon} hours</span><strong>{data.at(-1)}<small> / 100</small></strong></div>
      </div>
      <svg
        viewBox="0 0 610 182"
        role="img"
        aria-label={
          "Simulated risk index from " +
          data[0] +
          " to " +
          data.at(-1) +
          " over " +
          horizon +
          " hours"
        }
      >
        {[0, 25, 50, 75, 100].map((n) => (
          <g key={n}>
            <line x1="38" x2="578" y1={148 - n * 1.22} y2={148 - n * 1.22} />
            <text x="3" y={152 - n * 1.22}>
              {n}
            </text>
          </g>
        ))}
        <polygon
          points={"38,148 " + points + " 578,148"}
          fill="var(--reading)" fillOpacity=".08"
        />
        <polyline
          key={member.id + "/" + horizon + "/" + points}
          className="forecast-trace"
          pathLength="1"
          points={points}
          fill="none"
          stroke="var(--reading)"
          strokeWidth="2"
        />
        {coords.map(([x, y], i) => (
          <g key={x}>
            <circle cx={x} cy={y} r="3.5" fill="var(--reading)" />
            <text x={x} y="172" textAnchor="middle">
              {i ? "+" + i * 12 + "h" : "Now"}
            </text>
          </g>
        ))}
      </svg>
      <p className="forecast-caption">Training projection from pulse, variability and sleep.</p>
    </div>
  );
}

export function Assessment({ state, dispatch, member, page }) {
  const [horizon, setHorizon] = useState(48);
  const pendingAlert = state.alerts.find(a => a.crew === member.id && !a.reviewed);
  const forecast = page === "health-forecast";
  const baseline = (
    <Baselines member={member} showHistory={page === "anomaly-detection"}>
      <p className="diagnostic-note">
        {member.status === "Nominal"
          ? "Pulse, heart rate variability and sleep are near personal baseline."
          : "Resting pulse is higher, while heart rate variability and sleep are below personal baseline."}
      </p>
      {!forecast && <div className="actions diagnostic-actions">
        {page === "risk-assessment" && pendingAlert && (
          <button className="command" onClick={() => dispatch({ type: "review", id: pendingAlert.id })}>
            Mark assessment reviewed
          </button>
        )}
        <Link className="text-link" to="/commander/health-forecast" onClick={() => setHorizon(48)}>
          View 48-hour forecast <ArrowRight size={14} />
        </Link>
        {member.status !== "Nominal" && <Link className="text-link" to="/commander/countermeasures">
          Review onboard protocols <ArrowRight size={14} />
        </Link>}
      </div>}
    </Baselines>
  );
  return (
    <section className="diagnostics">
      <header className="diagnostic-header">
        <h1>Diagnostics</h1>
        <CrewPicker member={member} crew={state.crew} dispatch={dispatch} />
      </header>
      <nav className="tabs diagnostic-tabs" aria-label="Diagnostic views">
        {[
          ["risk-assessment", "Risk assessment"],
          ["health-forecast", "Forecast"],
          ["anomaly-detection", "Baseline & cabin"],
        ].map(([route, label]) => (
          <Link key={route} to={"/commander/" + route} aria-current={page === route ? "page" : undefined}>{label}</Link>
        ))}
      </nav>
      <div className="diagnostic-panels">
        {forecast ? <>
          <section className="panel">
            <PanelHead icon={Activity} end={
              <span className="segments" role="group" aria-label="Forecast horizon">
                {[24, 48].map(h => <button key={h} aria-pressed={h === horizon} onClick={() => setHorizon(h)}>{h} h</button>)}
              </span>
            }>Simulated risk index</PanelHead>
            <ForecastPlot member={member} horizon={horizon} />
          </section>
          {baseline}
        </> : <>
          {baseline}
          <div className="plate-stack">
            <section className="panel">
              <PanelHead icon={Activity}>Daily readings</PanelHead>
              <dl className="diagnostic-readings">
                <div><dt>Exercise</dt><dd>{member.exercise} <small>min</small></dd></div>
                <div><dt>Radiation dose</dt><dd>{member.dose} <small>mSv</small></dd></div>
                <div><dt>Sleep</dt><dd>{member.sleep} <small>h</small></dd></div>
              </dl>
            </section>
            {page === "anomaly-detection" && <section className="panel">
              <PanelHead icon={SlidersHorizontal}>Cabin environment</PanelHead>
              <dl className="diagnostic-readings">
                <div><dt>Air temperature</dt><dd>22.1 <small>°C</small></dd></div>
                <div><dt>Cabin pressure</dt><dd>101.2 <small>kPa</small></dd></div>
                <div><dt>Humidity</dt><dd>43 <small>%</small></dd></div>
              </dl>
            </section>}
          </div>
        </>}
      </div>
    </section>
  );
}

const alertMarkerIcons = { hr: HeartPulse, hrv: Activity, sleep: BedDouble };

export function AlertDesk({ state, dispatch, earth }) {
  const [filter, setFilter] = useState("All");
  const [search, setSearch] = useState("");
  const rows = earth
    ? state.packets
        .filter(
          (p) =>
            p.level !== "Routine" &&
            ["Received", "Acknowledged"].includes(p.state),
        )
        .map((p) => ({
          id: p.id,
          title: p.title,
          status: p.level,
          crew: p.crew,
          reviewed: state.earthReviewed.includes(p.id),
          time: stamp(p.arrived ?? (p.sent == null ? 859 : p.sent + (p.delay ?? 22)), true),
        }))
    : state.alerts;
  const visible = rows.filter(
    (a) =>
      (filter === "All" ||
        (filter === "Reviewed" ? a.reviewed : !a.reviewed)) &&
      (a.title + " " + state.crew.find((c) => c.id === a.crew)?.name)
        .toLowerCase()
        .includes(search.toLowerCase()),
  );
  return (
    <section className="panel triage-desk">
      <div className="triage-counts" aria-label="Alerts awaiting review">
        {["Critical", "Advisory"].map(level => (
          <div key={level} className={rows.some(a => !a.reviewed && a.status === level) ? level.toLowerCase() : ""}>
            <b>{rows.filter(a => !a.reviewed && a.status === level).length}</b>
            <span>{level} open</span>
          </div>
        ))}
      </div>
      <div className="plate-body">
        <div className="toolbar">
          <input
            aria-label="Search alerts"
            placeholder="Search alert or crew…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <div className="segments">
            {["All", "Open", "Reviewed"].map((f) => (
              <button
                key={f}
                aria-pressed={filter === f}
                onClick={() => setFilter(f)}
              >
                {f}
              </button>
            ))}
          </div>
        </div>
        {visible.map((a) => (
          <article className="record alert-record" key={a.id} data-level={a.reviewed ? "Reviewed" : a.status}>
            {a.reviewed ? <CircleCheck className="alert-symbol" aria-label="Reviewed" /> : <TriangleAlert className="alert-symbol" aria-hidden="true" />}
            <div>
            <div className="record-meta">
              <Badge value={a.status} />
              <span>
                {a.time}
              </span>
            </div>
            <h3>{a.title}</h3>
            <p>
              {state.crew.find((c) => c.id === a.crew)?.name}{a.reviewed && " · Reviewed"}
            </p>
            <div className="actions">
              {!a.reviewed && (
                <button
                  className="command"
                  onClick={() =>
                    dispatch({
                      type: earth ? "earthReview" : "review",
                      id: a.id,
                    })
                  }
                >
                  Acknowledge alert
                </button>
              )}
              {!earth && state.crew.some(c => c.id === a.crew) && (
                <Link
                  className="text-link"
                  to="/commander/risk-assessment"
                  onClick={() => dispatch({ type: "select", id: a.crew })}
                >
                  View health readings <ArrowRight size={14} />
                </Link>
              )}
            </div>
            </div>
            {a.fields?.length > 0 && (
              <ul className="alert-markers" aria-label="Biomarkers that triggered the alert">
                {biomarkers.filter(marker => a.fields.includes(marker.field)).map(marker => {
                  const Icon = alertMarkerIcons[marker.field];
                  return <li key={marker.field}><Icon size={27} strokeWidth={1.5} aria-hidden="true" />{marker.name}</li>;
                })}
              </ul>
            )}
          </article>
        ))}
        {!visible.length && (
          <p className="empty">No alerts match this selection.</p>
        )}
      </div>
    </section>
  );
}

export function HistoryDesk({ state }) {
  const [filter, setFilter] = useState("All");
  return (
    <section className="panel">
      <PanelHead icon={History} end={state.events.length + " events"}>
        Mission events
      </PanelHead>
      <div className="plate-body">
        <div className="segments">
          {["All", "Advisory", "Critical", "DTN", "System"].map((f) => (
            <button
              key={f}
              aria-pressed={f === filter}
              onClick={() => setFilter(f)}
            >
              {f}
            </button>
          ))}
        </div>
        <EventTable
          events={state.events.filter(
            (e) => filter === "All" || e.type === filter,
          )}
        />
        {!state.events.some((e) => filter === "All" || e.type === filter) && (
          <p className="empty">No events in this channel.</p>
        )}
      </div>
    </section>
  );
}

export function EarthOverview({ state }) {
  const [chosenId, setId] = useState("03");
  const id = state.crew.some(c => c.id === chosenId) ? chosenId : state.crew[0]?.id;
  const receipts = state.packets.filter((p) =>
    ["Received", "Acknowledged"].includes(p.state),
  );
  const arrival = p => p.arrived ?? (p.sent == null ? 859 : p.sent + (p.delay ?? 22));
  const sampled = p => p.sampled ?? p.sent ?? arrival(p);
  const latest = receipts
    .filter((p) => id != null && (p.crew === id || p.readings?.some(c => c.id === id)))
    .sort((a, b) => sampled(b) - sampled(a) || arrival(b) - arrival(a) || b.id - a.id)[0];
  const record = latest?.readings?.find(c => c.id === id);
  return (
    <div className="ops-grid">
      <section className="panel">
        <PanelHead icon={Activity}>
          Latest crew observation
        </PanelHead>
        <div className="plate-body">
          <label className="field">
            Crew member
            <select value={id ?? ""} disabled={!state.crew.length} onChange={(e) => setId(e.target.value)}>
              {state.crew.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </label>
          {latest ? (
            <>
              <div className="record">
                <Badge value={record?.status || latest.level} />
                <h3>{latest.title}</h3>
                <p>
                  Packet {latest.id} · received {stamp(arrival(latest), true)}
                  {latest.sampled != null && " · sampled " + stamp(latest.sampled, true)}
                </p>
              </div>
              {record && <div className="metric-strip">
                <div><span>Resting heart rate</span><strong>{record.hr} <small>bpm</small></strong></div>
                <div><span>Heart rate variability</span><strong>{record.hrv} <small>ms</small></strong></div>
                <div><span>Sleep</span><strong>{record.sleep} <small>h</small></strong></div>
              </div>}
              <Callout>
                Ground records update when a packet reaches Earth.
              </Callout>
            </>
          ) : (
            <p className="empty">
              Awaiting a crew-specific downlink for this astronaut.
            </p>
          )}
        </div>
      </section>
      <section className="panel">
        <PanelHead icon={ClipboardList}>Mission overview</PanelHead>
        <div className="plate-body">
          <div className="metric-strip">
            <div>
              <span>Mission</span>
              <strong>BSA-001</strong>
            </div>
            <div>
              <span>Crew</span>
              <strong>{String(state.crew.length).padStart(2, "0")}</strong>
            </div>
          </div>
          <div className="datum">
            <span>Destination</span>
            <b>Mars</b>
          </div>
          <div className="datum">
            <span>One-way light time</span>
            <b>{linkProfiles[state.profile].label}</b>
          </div>
          <div className="datum">
            <span>Received packets</span>
            <b>{receipts.length}</b>
          </div>
          <Link className="text-link" to="/earth/packet-monitoring">
            View received transmissions <ArrowRight size={14} />
          </Link>
        </div>
      </section>
    </div>
  );
}
