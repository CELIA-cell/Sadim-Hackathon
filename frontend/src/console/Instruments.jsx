import { useEffect, useId, useRef, useState } from "react";
import {
  Activity,
  ArrowUpRight,
  AudioWaveform,
  ChevronLeft,
  ChevronRight,
  Crosshair,
  Earth,
  HeartPulse,
  Pause,
  Play,
  Radio,
  Waves,
  Wind,
  TriangleAlert,
  Satellite,
  Check,
  Search,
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
            {paused ? "Resume" : "Pause"}
          </button>
        }
      >
        Vital signs
      </PanelHead>
      <div className="signal-stack">
        {channels.map((c, i) => (
          <div key={c.field} className={"signal " + c.color}>
            <div className="signal-label">
              <c.icon size={14} />
              {c.label}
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
          <span>Body temperature</span>
          <b>
            {member.temp}
            <small> °C</small>
          </b>
        </div>
        <div>
          <span>Blood pressure</span>
          <b>
            {member.bp}
            <small> mmHg</small>
          </b>
        </div>
      </div>
    </section>
  );
}

function CrewSearch({ crew, member, dispatch }) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const container = useRef(null);
  const trigger = useRef(null);
  const input = useRef(null);
  const results = crew.filter(c => c.name.toLowerCase().includes(query.trim().toLowerCase()));
  useEffect(() => {
    if (!open) return;
    input.current.focus();
    function dismiss(event) {
      if (!container.current.contains(event.target)) setOpen(false);
    }
    document.addEventListener("pointerdown", dismiss);
    return () => document.removeEventListener("pointerdown", dismiss);
  }, [open]);
  function close() {
    setOpen(false);
    trigger.current.focus();
  }
  function select(astronaut) {
    dispatch({ type: "select", id: astronaut.id });
    close();
  }
  return (
    <div className="crew-search" ref={container}
      onBlur={e => { if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false); }}
      onKeyDown={e => { if (open && e.key === "Escape") { e.preventDefault(); close(); } }}>
      <h2><button type="button" ref={trigger} aria-label={"Search astronauts, current astronaut " + member.name}
        aria-expanded={open} onClick={() => { setQuery(""); setOpen(!open); }}>
        {member.name}<Search size={15} aria-hidden="true" />
      </button></h2>
      <Badge value={member.status} />
      {open && (
        <div className="crew-results">
          <input ref={input} type="search" aria-label="Search astronauts" placeholder="Search by name…"
            value={query} onChange={e => setQuery(e.target.value)}
            onKeyDown={e => {
              if (results.length && e.key === "Enter") { e.preventDefault(); select(results[0]); }
              if (results.length && e.key === "ArrowDown") { e.preventDefault(); e.currentTarget.nextElementSibling.querySelector("button").focus(); }
            }} />
          <ul>
            {results.map(c => <li key={c.id}>
              <button type="button" aria-pressed={c.id === member.id} onClick={() => select(c)}>
                {c.name}{c.id === member.id && <Check size={14} aria-hidden="true" />}
              </button>
            </li>)}
          </ul>
          {!results.length && <p role="status">No matching astronauts.</p>}
        </div>
      )}
    </div>
  );
}

export function CrewPicker({ member, crew, dispatch }) {
  return (
      <div className="crew-picker" role="group" aria-label="Astronaut selection">
        <button type="button" aria-label="Previous astronaut" disabled={crew.length < 2}
          onClick={() => dispatch({ type: "cycleCrew", step: -1 })}>
          <ChevronLeft aria-hidden="true" size={21} />
        </button>
        <CrewSearch crew={crew} member={member} dispatch={dispatch} />
        <span className="motion-announcement" role="status">{member.name} · {member.status}</span>
        <button type="button" aria-label="Next astronaut" disabled={crew.length < 2}
          onClick={() => dispatch({ type: "cycleCrew", step: 1 })}>
          <ChevronRight aria-hidden="true" size={21} />
        </button>
      </div>
  );
}

export function BioScan({ member, alerts, crew, dispatch }) {
  const [sensor, setSensor] = useState(0);
  const [zoom, setZoom] = useState(false);
  const channel = channels[sensor];
  const levels = sensorAlerts(alerts, member.id);
  return (
    <section className="panel bioscan" aria-label="Biometric scan">
      <CrewPicker member={member} crew={crew} dispatch={dispatch} />
      <div className={"scan-window " + (zoom ? "magnified" : "")}>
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
          {channel.label}
          {levels.has(channel.field) && <span className="sensor-finding" data-anomaly={levels.get(channel.field)}> · {levels.get(channel.field)}</span>}
        </span>
        <b>
          {member[channel.field]} {channel.unit}
        </b>
      </div>
    </section>
  );
}

const pathToEarth = "M4 32 C76 4 244 4 316 32";
const pathToShip = "M316 42 C244 70 76 70 4 42";

export function RelayDiagram({ state, earth = false }) {
  const { online, profile } = state;
  const arrow = useId();
  const cue = useMissionCue(state, relayChanges);
  const outbound = !earth && online && cue?.sent.length > 0;
  const returning = online && cue?.returning.length > 0;
  const received = cue?.received.length > 0;
  const confirmed = cue?.confirmed.length > 0;
  return (
    <div
      className={"earth-route" + (online ? "" : " offline")}
      role="group" aria-label="Signal travel between spacecraft and Earth"
    >
      <div className="route-end">
        {confirmed && <i key={cue.minute} className="relay-receipt" aria-hidden="true" />}
        <Satellite size={30} strokeWidth={1.4} aria-hidden="true" />
        <span>Spacecraft</span>
      </div>
      <div className="signal-route">
        <svg viewBox="0 0 320 74" preserveAspectRatio="none" aria-hidden="true">
          <defs><marker id={arrow} viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">
            <path d="M1 1 L7 4 L1 7" fill="none" stroke="currentColor" strokeWidth="1.3" />
          </marker></defs>
          {[pathToEarth, pathToShip].map(path => (
            <path key={path} d={path} fill="none" stroke="currentColor" vectorEffect="non-scaling-stroke"
              pathLength="100" strokeDasharray={online ? undefined : "40 20 40"} markerEnd={online ? "url(#" + arrow + ")" : undefined} />
          ))}
          {outbound && <circle className="route-packet" key={"send" + cue.minute} r="3">
            <animateMotion dur="1.2s" path={pathToEarth} />
          </circle>}
          {returning && <circle className="route-packet" key={"reply" + cue.minute} r="3">
            <animateMotion dur="1.2s" path={pathToShip} />
          </circle>}
        </svg>
        <span>{online ? linkProfiles[profile].label + " each way" : "Signal lost"}</span>
      </div>
      <div className="route-end">
        {received && <i key={cue.minute} className="relay-receipt" aria-hidden="true" />}
        <Earth size={30} strokeWidth={1.4} aria-hidden="true" />
        <span>Earth</span>
      </div>
      <div className="relay-activity" role="status">
        {outbound && <span>Sent {cue.sent.join(", ")}</span>}
        {received && <span>Received on Earth {cue.received.join(", ")}</span>}
        {returning && <span>Returning receipt {cue.returning.join(", ")}</span>}
        {confirmed && <span>Delivery confirmed {cue.confirmed.join(", ")}</span>}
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
      <PanelHead icon={Activity} end="14 sols">Health trends</PanelHead>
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
      <div className="trend-key"><span>Sol {sol - 14}</span><span>Now</span></div>
      <Link className="instrument-link" to="/commander/anomaly-detection">Compare with baseline <ArrowUpRight size={14} /></Link>
    </section>
  );
}

export function Monitor({ state, dispatch, member }) {
  const [paused, setPaused] = useState(false);
  return (
    <>
      <div className="monitor-grid flight-instruments">
        <BioScan member={member} alerts={state.alerts} crew={state.crew} dispatch={dispatch} />
        <VitalPanel member={member} paused={paused} setPaused={setPaused} />
        <MarkerTrends member={member} sol={42 + Math.floor(state.minute / 1440)} />
      </div>
      <section className="panel monitor-relay">
        <PanelHead icon={Radio} end={<Link to="/commander/dtn-communication">View transmissions <ArrowUpRight size={13} /></Link>}>
          Communications with Earth
        </PanelHead>
        <div className="monitor-link-body">
          <RelayDiagram state={state} />
          <dl className="relay-readings">
            <div><dt>Connection</dt><dd><Badge value={state.online ? "Connected" : "Blackout"} /></dd></div>
            <div><dt>Waiting to send</dt><dd>{state.packets.filter(p => p.state === "Queued").length}</dd></div>
            <div><dt>In transit</dt><dd>{state.packets.filter(p => p.state === "In flight").length}</dd></div>
          </dl>
        </div>
      </section>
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
