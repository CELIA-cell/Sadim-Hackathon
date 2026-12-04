import { useEffect, useState } from "react";
import {
  Activity,
  ArrowUpRight,
  AudioWaveform,
  ChevronRight,
  Crosshair,
  HeartPulse,
  Pause,
  Play,
  Radio,
  ScanLine,
  Users,
  Waves,
  Wind,
  TriangleAlert,
  Satellite,
  Check,
  List,
  Minus,
  Plus,
} from "lucide-react";
import { Link } from "react-router-dom";
import { relayChanges, useMissionCue } from "./useMissionCue";
import { biomarkers, linkProfiles, markerHistory, sensorAlerts } from "./mission";
import scan from "../assets/bioscan.webp";

export function Badge({ value }) {
  return (
    <span className={"status " + value.toLowerCase().replaceAll(" ", "-")}>
      <i />
      {value}
    </span>
  );
}

export function PanelHead({ icon: Icon = Activity, children, end }) {
  return (
    <header className="panel-head">
      <h2>
        <Icon size={16} strokeWidth={1.7} />
        {children}
      </h2>
      {end && <span className="panel-end">{end}</span>}
    </header>
  );
}

export function Roster({ state, dispatch, strip = false }) {
  return (
    <section className={"panel roster" + (strip ? " roster-strip" : "")} aria-label="Crew roster">
      {!strip && (
      <PanelHead icon={Users} end="04">
        Crew roster
      </PanelHead>)}
      <div className="roster-list">
        {state.crew.map((c) => (
          <button
            key={c.id}
            className={
              "roster-entry " + (state.selected === c.id ? "selected" : "")
            }
            aria-pressed={state.selected === c.id}
            onClick={() => dispatch({ type: "select", id: c.id })}
          >
            <span className="crew-code">
              {strip ? c.id : "AST–0" + c.id}
              {!strip && state.selected === c.id && (
                <span className="selected-label">SELECTED</span>
              )}
            </span>
            <strong>{c.name}</strong>
            <span className="crew-role">{c.role}</span>
            <Badge value={c.status} />
            {!strip && state.selected === c.id && (
              <ChevronRight className="crew-chevron" size={15} />
            )}
          </button>
        ))}
      </div>
      {!strip && <div className="roster-base">
        <span className="sensor-led" />4 / 4 sensors linked
      </div>}
    </section>
  );
}

const channels = [
  {
    label: "Heart rate",
    unit: "BPM",
    field: "hr",
    icon: HeartPulse,
    color: "cyan",
    code: "ECG",
  },
  {
    label: "Oxygen saturation",
    unit: "%",
    field: "spo",
    icon: Waves,
    color: "mint",
    code: "PLETH",
  },
  {
    label: "Respiratory rate",
    unit: "RPM",
    field: "resp",
    icon: Wind,
    color: "amber",
    code: "RESP",
  },
];

function waveform(kind, x, rate) {
  const t = (((x * (kind === 0 ? rate / 72 : rate)) % 1) + 1) % 1;
  const bump = (center, width, height) =>
    height * Math.exp(-((t - center) ** 2) / width);
  if (kind === 0)
    return (
      32 -
      bump(0.18, 0.004, 4) +
      bump(0.36, 0.0005, 6) -
      bump(0.4, 0.0004, 29) +
      bump(0.45, 0.001, 13) -
      bump(0.68, 0.009, 6) +
      Math.sin(35 * t) * 0.7
    );
  if (kind === 1)
    return (
      41 - bump(0.29, 0.012, 29) - bump(0.49, 0.018, 13) - bump(0.65, 0.01, 5)
    );
  return 28 - 11 * Math.sin(t * 2 * Math.PI) - 2.5 * Math.sin(t * 4 * Math.PI);
}

function Trace({ kind, member, paused }) {
  const rate = [member.hr, member.hr / 75, member.resp / 22][kind];
  const points = Array.from({ length: 601 }, (_, i) => {
    const x = i * 0.8;
    return x.toFixed(1) + "," + waveform(kind, x / 43, rate).toFixed(1);
  }).join(" ");
  return (
    <svg
      className={"trace " + (paused ? "paused" : "")}
      viewBox="0 0 240 56"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <polyline
        points={points}
        fill="none"
        stroke="currentColor"
        strokeWidth="1.6"
        vectorEffect="non-scaling-stroke"
        style={{
          "--cycle": (43 / (kind === 0 ? rate / 72 : rate) / 240) * 100 + "%",
          animationDuration: 60 / (kind === 2 ? member.resp : member.hr) + "s",
        }}
      />
    </svg>
  );
}

export function VitalPanel({ member, paused, setPaused }) {
  return (
    <section className="panel vitals">
      <PanelHead
        icon={AudioWaveform}
        end={
          <button
            className="hold"
            onClick={() => setPaused(!paused)}
            aria-label={paused ? "Resume waveforms" : "Pause waveforms"}
            aria-pressed={paused}
          >
            {paused ? <Play size={12} /> : <Pause size={12} />}{" "}
            {paused ? "RESUME" : "HOLD"}
          </button>
        }
      >
        Vital signals
      </PanelHead>
      <div className="signal-stack">
        {channels.map((c, i) => (
          <div key={c.field} className={"signal " + c.color}>
            <div className="signal-label">
              <c.icon size={14} />
              {c.label}
              <small>{c.code}</small>
            </div>
            <div className="signal-reading">
              <div className="signal-number">
                {member[c.field]}
                <small>{c.unit}</small>
              </div>
              <div className="plot-grid">
                <Trace kind={i} member={member} paused={paused} />
              </div>
            </div>
          </div>
        ))}
      </div>
      <div className="secondary-vitals">
        <div>
          <span>CORE TEMP</span>
          <b>
            {member.temp}
            <small> °C</small>
          </b>
        </div>
        <div>
          <span>BLOOD PRESSURE</span>
          <b>
            {member.bp}
            <small> mmHg</small>
          </b>
        </div>
      </div>
    </section>
  );
}

export function BioScan({ member, alerts }) {
  const [sensor, setSensor] = useState(0);
  const [zoom, setZoom] = useState(false);
  const channel = channels[sensor];
  const levels = sensorAlerts(alerts, member.id);
  return (
    <section className="panel bioscan">
      <PanelHead icon={ScanLine} end={"AST–0" + member.id}>
        Biometric scan
      </PanelHead>
      <div className="patient-plate"><strong>{member.name}</strong><Badge value={member.status} /></div>
      <div className={"scan-window " + (zoom ? "magnified" : "")}>
        <div className="scan-mode">
          <i />
          ANTERIOR <span>/ AP</span>
        </div>
        <span className="axis-mark">Y +</span>
        <div className="scan-scale" />
        <div className="scan-subject">
          <img src={scan} alt="Anterior wireframe anatomical sensor map" />
          {channels.map((c, i) => (
            <button
              key={c.code}
              className={"sensor-point p" + i + (sensor === i ? " marked" : "")}
              aria-pressed={sensor === i}
              data-anomaly={levels.get(c.field)}
              aria-label={"Inspect " + c.label + " sensor" + (levels.has(c.field) ? " · " + levels.get(c.field) + " anomaly" : "")}
              onClick={() => setSensor(i)}
            >
              {String(i + 1).padStart(2, "0")}
            </button>
          ))}
        </div>
        <div key={member.id + "/" + sensor} className="scan-pass" aria-hidden="true" />
        <button
          className="zoom"
          onClick={() => setZoom(!zoom)}
          aria-label={zoom ? "Zoom out of scan" : "Zoom in on scan"}
        >
          {zoom ? <Minus size={12} /> : <Plus size={12} />}{" "}
          {zoom ? "1.5×" : "1×"}
        </button>
        <span className="scan-cross">+</span>
      </div>
      <div className="scan-channels" aria-label="Scan channel">
        {channels.map((c, i) => (
          <button key={c.code} aria-pressed={sensor === i} onClick={() => setSensor(i)}>
            <c.icon size={13} /> {c.code}
          </button>
        ))}
      </div>
      <div className="scan-readout">
        <Crosshair size={14} />
        <span>
          CH–0{sensor + 1} / {channel.code}
          {levels.has(channel.field) && <span className="sensor-finding" data-anomaly={levels.get(channel.field)}> · {levels.get(channel.field)}</span>}
        </span>
        <b>
          {member[channel.field]} {channel.unit}
        </b>
      </div>
    </section>
  );
}

export function RelayDiagram({ state, earth = false }) {
  const { online, profile } = state;
  const cue = useMissionCue(state, relayChanges);
  const outbound = !earth && online && cue?.sent.length > 0;
  const returning = online && cue?.returning.length > 0;
  const received = cue?.received.length > 0;
  const confirmed = cue?.confirmed.length > 0;
  return (
    <div
      className={"relay-diagram " + (online ? "" : "offline")}
      aria-label={
        online ? "Deep-space link available" : "Deep-space link interrupted"
      }
    >
      <div className="relay-node">
        {confirmed && <i key={cue.minute} className="relay-receipt" aria-hidden="true" />}
        <Satellite size={25} strokeWidth={1.2} />
        <span>VESSEL</span>
      </div>
      <div className="radio-path">
        <i />
        <span>{online ? linkProfiles[profile].label.toUpperCase() + " / ONE WAY" : "BLACKOUT"}</span>
        <i />
        {outbound && <div key={"tx" + cue.minute} className="relay-transfer outbound" aria-hidden="true" />}
        {returning && <div key={"ack" + cue.minute} className="relay-transfer returning" aria-hidden="true" />}
      </div>
      <div className="relay-node">
        {received && <i key={cue.minute} className="relay-receipt" aria-hidden="true" />}
        <svg
          viewBox="0 0 36 36"
          width="28"
          height="28"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.2"
          aria-hidden="true"
        >
          <circle cx="18" cy="18" r="14" />
          <g transform="rotate(-25 18 18)">
            <ellipse cx="18" cy="18" rx="6" ry="14" />
            <path d="M4 18h28M7 10q11 5 22 0M7 26q11-5 22 0" />
          </g>
        </svg>
        <span>EARTH</span>
      </div>
      <div className="relay-activity" role="status">
        {outbound && <span>TX → {cue.sent.join(", ")}</span>}
        {received && <span>RX {cue.received.join(", ")}</span>}
        {returning && <span>ACK ← {cue.returning.join(", ")}</span>}
        {confirmed && <span>ACK ✓ {cue.confirmed.join(", ")}</span>}
      </div>
    </div>
  );
}

export function EventTable({ events }) {
  return (
    <div className="event-table">
      {events.map((e, i) => (
        <div className="event-row" key={e.time + e.title + i}>
          <time>{e.time}</time>
          <span className={"event-tag " + e.type.toLowerCase()}>{e.type}</span>
          <div>
            {e.title}
            <small>{e.detail}</small>
          </div>
        </div>
      ))}
    </div>
  );
}

export function MarkerTrends({ member, sol }) {
  return (
    <section className="panel trend-panel">
      <PanelHead icon={Activity} end="14 SOLS">Baseline trends</PanelHead>
      <div className="trend-series">
        {biomarkers.map((marker) => {
          const values = markerHistory(member, marker);
          const base = member[marker.base];
          const range = Math.max(marker.amplitude * 2, ...values.map(v => Math.abs(v - base)));
          const y = v => 19 - (v - base) / range * 15;
          const points = values.map((v, i) => (2 + i * 196 / 14) + "," + y(v)).join(" ");
          return (
            <div className={"trend " + member.status.toLowerCase()} key={marker.field}>
              <div><span>{marker.name}</span><b>{member[marker.field]} <small>{marker.unit}</small></b></div>
              <svg viewBox="0 0 200 38" preserveAspectRatio="none" role="img"
                aria-label={marker.name + ", baseline " + base + ", latest " + values.at(-1) + " " + marker.unit}>
                <line x1="0" y1="19" x2="200" y2="19" />
                <polyline points={points} fill="none" stroke="currentColor" vectorEffect="non-scaling-stroke" />
                <circle cx="198" cy={y(values.at(-1))} r="2.3" fill="currentColor" />
              </svg>
              <small className="trend-reference">Reference {base} {marker.unit}</small>
            </div>
          );
        })}
      </div>
      <div className="trend-key"><span>SOL {String(sol - 14).padStart(3,"0")}</span><span>NOW</span></div>
      <Link className="instrument-link" to="/commander/anomaly-detection">Inspect drift <ArrowUpRight size={14} /></Link>
    </section>
  );
}

export function Monitor({ state, dispatch, member, earth = false }) {
  const [paused, setPaused] = useState(false);
  return (
    <>
      <Roster state={state} dispatch={dispatch} strip />
      <div className="monitor-grid flight-instruments">
        <BioScan member={member} alerts={state.alerts} />
        <VitalPanel member={member} paused={paused} setPaused={setPaused} />
        <MarkerTrends member={member} sol={42 + Math.floor(state.minute / 1440)} />
      </div>
      <div className="lower-grid">
        <section className="panel events">
          <PanelHead
            icon={List}
            end={
              <Link
                to={
                  earth ? "/earth/received-alerts" : "/commander/crew-history"
                }
              >
                {earth ? "ALERTS" : "VIEW LOG"} <ArrowUpRight size={12} />
              </Link>
            }
          >
            {earth ? "Received events" : "Mission events"}
          </PanelHead>
          <EventTable events={state.events.slice(0, 3)} />
        </section>
        <section className="panel relay">
          <PanelHead
            icon={Radio}
            end={
              <Link
                to={
                  earth
                    ? "/earth/packet-monitoring"
                    : "/commander/dtn-communication"
                }
              >
                OPEN RELAY <ArrowUpRight size={12} />
              </Link>
            }
          >
            Deep-space link
          </PanelHead>
          <RelayDiagram state={state} earth={earth} />
          <div className="link-summary">
            <Badge value={state.online ? "Connected" : "Blackout"} />
            <span>
              {state.packets
                .filter((p) => p.state === "Queued")
                .length.toString()
                .padStart(2, "0")}{" "}
              PACKETS QUEUED
            </span>
          </div>
        </section>
      </div>
    </>
  );
}

export function Clock() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const ref = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(ref);
  }, []);
  return <time dateTime={now.toISOString()}>{now.toISOString().slice(11, 19)} UTC</time>;
}

export function Callout({ children, warn }) {
  return (
    <div className={"callout " + (warn ? "warning" : "")}>
      {warn ? <TriangleAlert size={18} /> : <Check size={18} />}
      <p>{children}</p>
    </div>
  );
}
