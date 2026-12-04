import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  ChartNoAxesCombined,
  ClipboardList,
  History,
  SlidersHorizontal,
  TriangleAlert,
} from "lucide-react";
import { Badge, Callout, EventTable, PanelHead, Roster } from "./Instruments";
import { biomarkers, linkProfiles, markerHistory, stamp } from "./mission";

function Baselines({ member: c }) {
  const rows = [
    ["Resting heart rate", c.hr, c.base, "bpm"],
    ["Heart rate variability", c.hrv, c.baseHrv, "ms"],
    ["Sleep duration", c.sleep, c.baseSleep, "h"],
  ];
  return (
    <section className="panel">
      <PanelHead icon={SlidersHorizontal} end="14 SOLS">
        Personal baseline
      </PanelHead>
      <div className="plate-body">
        <table>
          <thead>
            <tr>
              <th>Biomarker</th>
              <th>Now</th>
              <th>Baseline</th>
              <th>Delta</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(([label, v, base, unit]) => (
              <tr key={label}>
                <th>{label}</th>
                <td>
                  {v} {unit}
                </td>
                <td>
                  {base} {unit}
                </td>
                <td className={c.status === "Nominal" ? "cyan" : "amber"}>
                  {v >= base ? "+" : ""}
                  {Number((v - base).toFixed(1))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="note">
          Reference values use this crew member’s nominal windows. Flagged
          intervals are excluded.
        </p>
      </div>
    </section>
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
          fill="var(--accent)" fillOpacity=".08"
        />
        <polyline
          key={member.id + "/" + horizon + "/" + points}
          className="forecast-trace"
          pathLength="1"
          points={points}
          fill="none"
          stroke="var(--accent)"
          strokeWidth="2"
        />
        {coords.map(([x, y], i) => (
          <g key={x}>
            <circle cx={x} cy={y} r="3.5" fill="var(--accent)" />
            <text x={x} y="172" textAnchor="middle">
              {i ? "+" + i * 12 + "h" : "NOW"}
            </text>
          </g>
        ))}
      </svg>
      <p className="forecast-caption">Training projection from resting pulse, variability and sleep. Recent drift carries forward with decreasing weight.</p>
    </div>
  );
}

export function Assessment({ state, dispatch, member, page }) {
  const [horizon, setHorizon] = useState(48);
  const alerts = state.alerts.filter((a) => a.crew === member.id);
  return (
    <div className="analysis-grid">
      <Roster state={state} dispatch={dispatch} />
      <div className="plate-stack">
        <div className="tabs">
          <Link
            aria-current={page === "risk-assessment" ? "page" : undefined}
            to="/commander/risk-assessment"
          >
            Risk assessment
          </Link>
          <Link
            aria-current={page === "health-forecast" ? "page" : undefined}
            to="/commander/health-forecast"
          >
            Forecast
          </Link>
          <Link
            aria-current={page === "anomaly-detection" ? "page" : undefined}
            to="/commander/anomaly-detection"
          >
            Drift analysis
          </Link>
        </div>
        <section className="panel">
          <PanelHead icon={ChartNoAxesCombined} end={"AST–0" + member.id}>
            {page === "health-forecast"
              ? "Risk forecast"
              : page === "anomaly-detection"
                ? "Biomarker drift"
                : "Triage assessment"}
          </PanelHead>
          <div className="plate-body">
            <div className="section-intro">
              <h3>{member.name}</h3>
              <Badge value={member.status} />
            </div>
            <p className="explanation">
              {member.status === "Nominal"
                ? "Resting pulse, variability, and sleep track the personal reference window."
                : "Resting pulse is above the personal baseline while variability and sleep duration are below it. The combined change triggered this alert."}
            </p>
            {page === "health-forecast" ? (
              <>
                <div className="chart-heading">
                  <span>SIMULATED RISK INDEX / 100</span>
                  <div className="segments">
                    {[24, 48].map((h) => (
                      <button
                        aria-pressed={h === horizon}
                        key={h}
                        onClick={() => setHorizon(h)}
                      >
                        {h}H
                      </button>
                    ))}
                  </div>
                </div>
                <ForecastPlot member={member} horizon={horizon} />
              </>
            ) : (
              <div className="metric-strip">
                <div>
                  <span>EXERCISE</span>
                  <strong>
                    {member.exercise} <small>min</small>
                  </strong>
                </div>
                <div>
                  <span>DAILY DOSE</span>
                  <strong>
                    {member.dose} <small>mSv</small>
                  </strong>
                </div>
                <div>
                  <span>SLEEP</span>
                  <strong>
                    {member.sleep} <small>h</small>
                  </strong>
                </div>
              </div>
            )}
            {page === "risk-assessment" && alerts.some((a) => !a.reviewed) && (
              <button
                className="command"
                onClick={() =>
                  dispatch({
                    type: "review",
                    id: alerts.find((a) => !a.reviewed).id,
                  })
                }
              >
                Mark assessment reviewed
              </button>
            )}
            {page !== "health-forecast" && <div className="actions context-link">
              <Link className="text-link" to="/commander/health-forecast">View 48 h outlook <ArrowRight size={14} /></Link>
              {member.status !== "Nominal" && <Link className="text-link" to="/commander/countermeasures">Review onboard protocols <ArrowRight size={14} /></Link>}
            </div>}
          </div>
        </section>
        <Baselines member={member} />
        {page === "anomaly-detection" && (
          <section className="panel">
            <PanelHead icon={Activity} end="DECK B">Cabin environment</PanelHead>
            <div className="plate-body metric-strip">
              <div><span>AMBIENT TEMP</span><strong>22.1 <small>°C</small></strong></div>
              <div><span>CABIN PRESSURE</span><strong>101.2 <small>kPa</small></strong></div>
              <div><span>HUMIDITY</span><strong>43 <small>%</small></strong></div>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}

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
    <section className="panel">
      <PanelHead icon={TriangleAlert} end={rows.length + " RECORDS"}>
        {earth ? "Received medical alerts" : "Triage register"}
      </PanelHead>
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
          <article className="record" key={a.id}>
            <div className="record-meta">
              <Badge value={a.status} />
              <span>
                {a.time} · AST–0{a.crew}
              </span>
            </div>
            <h3>{a.title}</h3>
            <p>
              {state.crew.find((c) => c.id === a.crew)?.name} ·{" "}
              {a.reviewed ? "Review complete" : "Awaiting review"}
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
              {!earth && (
                <Link
                  className="text-link"
                  to="/commander/risk-assessment"
                  onClick={() => dispatch({ type: "select", id: a.crew })}
                >
                  Inspect biomarkers <ArrowRight size={14} />
                </Link>
              )}
            </div>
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
      <PanelHead icon={History} end={state.events.length + " EVENTS"}>
        Flight medical log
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
  const [id, setId] = useState("03");
  const receipts = state.packets.filter((p) =>
    ["Received", "Acknowledged"].includes(p.state),
  );
  const arrival = p => p.arrived ?? (p.sent == null ? 859 : p.sent + (p.delay ?? 22));
  const sampled = p => p.sampled ?? p.sent ?? arrival(p);
  const latest = receipts
    .filter((p) => p.crew === id || p.readings?.some(c => c.id === id))
    .sort((a, b) => sampled(b) - sampled(a) || arrival(b) - arrival(a) || b.id - a.id)[0];
  const record = latest?.readings?.find(c => c.id === id);
  return (
    <div className="ops-grid">
      <section className="panel">
        <PanelHead icon={Activity} end="GROUND">
          Latest crew observation
        </PanelHead>
        <div className="plate-body">
          <label className="field">
            Crew member
            <select value={id} onChange={(e) => setId(e.target.value)}>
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
                <div><span>RESTING PULSE</span><strong>{record.hr} <small>bpm</small></strong></div>
                <div><span>HRV</span><strong>{record.hrv} <small>ms</small></strong></div>
                <div><span>SLEEP</span><strong>{record.sleep} <small>h</small></strong></div>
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
              <span>MISSION</span>
              <strong>BSA-001</strong>
            </div>
            <div>
              <span>CREW</span>
              <strong>04</strong>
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
            Inspect ground receiver <ArrowRight size={14} />
          </Link>
        </div>
      </section>
    </div>
  );
}
