import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Boxes,
  CalendarClock,
  Check,
  CirclePause,
  HeartPulse,
  Package,
  RadioTower,
  ScanLine,
  Unplug,
  Minus,
  Plus,
  Radio,
  Satellite,
  Workflow,
} from "lucide-react";
import { Badge, Callout, PanelHead, RelayDiagram } from "./Instruments";
import { linkProfiles, orderedPackets, protocols, stamp, supplies } from "./mission";

export function MedicalBay({ state, dispatch, page, member }) {
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");
  const inventory = page === "medical-inventory";
  const supplyStatus = (i) =>
    state.stock[i] === 0
      ? "Empty"
      : state.stock[i] <= supplies[i].min
        ? "Low"
        : "Available";
  const listed = supplies
    .map((item, i) => ({ ...item, i }))
    .filter(
      (item) =>
        item.name.toLowerCase().includes(search.toLowerCase()) &&
        (filter === "All" || supplyStatus(item.i) === filter),
    );
  return (
    <div className="plate-stack medical-bay">
      <div className="tabs">
        <Link
          to="/commander/countermeasures"
          aria-current={!inventory ? "page" : undefined}
        >
          Protocols
        </Link>
        <Link
          to="/commander/medical-inventory"
          aria-current={inventory ? "page" : undefined}
        >
          Inventory
        </Link>
      </div>
      {inventory ? (
        <section className="panel">
          <div className="plate-body">
            <div className="toolbar">
              <input
                aria-label="Search supplies"
                placeholder="Search supplies…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <select
                aria-label="Supply status"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              >
                {["All", "Available", "Low", "Empty"].map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </div>
            {listed.map(({ name, bay, i, min }) => (
              <div className="inventory-row" key={name}>
                <span className="tiny">
                  {bay}
                </span>
                <div>
                  <h3>{name}</h3>
                  <small>Reserve {min} {supplies[i].unit}</small>
                  <div className="stock-gauge" aria-hidden="true" style={{ "--stock": Math.min(100, state.stock[i] / (2 * min) * 100) + "%" }}>
                    <i />
                  </div>
                </div>
                <Badge value={supplyStatus(i)} />
                <div className="stepper">
                  <button
                    aria-label={"Remove one " + name}
                    disabled={!state.stock[i]}
                    onClick={() =>
                      dispatch({ type: "stock", index: i, delta: -1 })
                    }
                  >
                    <Minus size={14} />
                  </button>
                  <b>{state.stock[i]}</b>
                  <button
                    aria-label={"Add one " + name}
                    onClick={() =>
                      dispatch({ type: "stock", index: i, delta: 1 })
                    }
                  >
                    <Plus size={14} />
                  </button>
                </div>
              </div>
            ))}
            {!listed.length && <p className="empty">No matching supplies.</p>}
          </div>
        </section>
      ) : !member ? <p className="panel empty">No crew assigned.</p> : (
        <section className="panel">
          <div className="plate-body">
            <label className="field">
              Crew assignment
              <select
                value={member.id}
                onChange={(e) =>
                  dispatch({ type: "select", id: e.target.value })
                }
              >
                {state.crew.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} / {c.status}
                  </option>
                ))}
              </select>
            </label>
            {member.status !== "Nominal" && (
              <Callout warn>
                Sleep is {(member.baseSleep - member.sleep).toFixed(1)} h below personal baseline.
              </Callout>
            )}
            <div className="protocol-shelf">
            {protocols.map((p, i) => {
              const Symbol = p.resource === null ? CalendarClock : ScanLine;
              const status = state.actions[member.id + "/" + i];
              const blocked =
                !status && p.resource !== null && state.stock[p.resource] === 0;
              return (
                <article className="record protocol" key={p.name}>
                  <div className="record-meta">
                    <Symbol size={36} strokeWidth={1.4} aria-hidden="true" />
                    <Badge value={status || (blocked ? "Empty" : "Ready")} />
                  </div>
                  <h3>{p.name}</h3>
                  <p>{p.description}</p>
                  <div className="datum">
                    <span>Allocation</span>
                    <b>
                      {p.resource === null
                        ? "Schedule only"
                        : state.stock[p.resource] + " sensors available"}
                    </b>
                  </div>
                  <button
                    className="command"
                    disabled={blocked || status === "Completed"}
                    onClick={() => dispatch({ type: "protocol", index: i, crew: member.id })}
                  >
                    {blocked
                      ? "Insufficient stock"
                      : status === "Completed"
                        ? "Completed"
                        : status
                          ? "Complete protocol"
                          : "Start protocol"}
                  </button>
                  {blocked && <Link className="text-link" to="/commander/medical-inventory">Inspect stores <ArrowRight size={14} /></Link>}
                </article>
              );
            })}
            </div>
          </div>
        </section>
      )}
    </div>
  );
}

export function Communications({ state, dispatch, earth }) {
  const profile = linkProfiles[state.profile];
  const [filter, setFilter] = useState("All");
  const [selected, setSelected] = useState(null);
  const packets = orderedPackets(state.packets).filter(
    (p) => !earth || ["Received", "Acknowledged"].includes(p.state),
  );
  const listed = packets.filter((p) => filter === "All" || p.state === filter);
  const detail = listed.find((p) => p.id === selected) || listed[0];
  return (
    <div className="ops-grid comms-desk">
      <section className="panel">
        <PanelHead icon={Radio}>
          {earth ? "Transmissions received" : "Transmission queue"}
        </PanelHead>
        <div className="plate-body">
          <div className="toolbar">
            <select
              aria-label="Filter packets"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            >
              {(earth
                ? ["All", "Received", "Acknowledged"]
                : ["All", "Queued", "In flight", "Received", "Acknowledged"]
              ).map((f) => (
                <option key={f}>{f}</option>
              ))}
            </select>
          </div>
          {listed.map((p) => (
            <button
              key={p.id}
              onClick={() => setSelected(p.id)}
              aria-pressed={detail?.id === p.id}
              className="packet-row"
            >
              <span className="tiny">PKT–{p.id}</span>
              <strong>{p.title}</strong>
              <Badge value={p.level} />
              <span>{p.state}</span>
            </button>
          ))}
          {!listed.length && <p className="empty">No packets in this state.</p>}
          {detail && (
            <div className="record">
              <h3>PKT–{detail.id}</h3>
              <p>
                {detail.crew
                  ? "Source · " +
                    state.crew.find((c) => c.id === detail.crew)?.name
                  : "Source · Spacecraft instruments"}
              </p>
              {detail.sent != null && (
                <p>
                  Transmitted {stamp(detail.sent, true)} · Earth arrival{" "}
                  {stamp(detail.arrived ?? detail.sent + (detail.delay ?? 22), true)}
                </p>
              )}
              <ol className="packet-transit" aria-label="Packet delivery progress">
                {["Queued", "In flight", "Received", "Acknowledged"].map((stage, index, stages) => (
                  <li key={stage} className={index <= stages.indexOf(detail.state) ? "reached" : ""}
                    aria-current={stage === detail.state ? "step" : undefined}>{stage}</li>
                ))}
              </ol>
              {detail.state === "Received" && <p className="note">
                {detail.ackDue == null ? "Earth will confirm delivery when the connection returns." : "Acknowledgement in flight · arrival " + stamp(detail.ackDue, true)}
              </p>}
            </div>
          )}
        </div>
      </section>
      <section className="panel">
        <PanelHead icon={Satellite}>
          Connection settings
        </PanelHead>
        <div className="plate-body">
          <RelayDiagram state={state} earth={earth} />
          {!earth && <label className="field">
            Spacecraft location
            <select value={state.profile} onChange={e => dispatch({ type: "profile", profile: e.target.value })}>
              {Object.entries(linkProfiles).map(([id, item]) => <option key={id} value={id}>{item.name} · {item.label} one way</option>)}
            </select>
          </label>}
          <div className="datum">
            <span>Signal round-trip time</span>
            <b>{profile.roundTrip}</b>
          </div>
          <div className="datum">
            <span>Simulation time</span>
            <b>{stamp(state.minute, true)}</b>
          </div>
          <p className="note">
            Critical packets transmit first. In-flight packets continue during blackout.
          </p>
          <div className="actions">
            {!earth && (
              <button
                className="command"
                onClick={() => dispatch({ type: "link" })}
              >
                {state.online ? "Simulate blackout" : "Restore link"}
              </button>
            )}
            <button
              className="command primary"
              onClick={() => dispatch({ type: "advance" })}
            >
              Advance {profile.label} <ArrowRight size={14} />
            </button>
          </div>
        </div>
      </section>
    </div>
  );
}

const scenarios = [
  {
    id: "drift",
    name: "Health alert during a blackout",
    steps: [[HeartPulse, "Pulse, HRV & sleep drift"], [Unplug, "Connection lost"], [Package, "Critical packet queued"]],
  },
  {
    id: "blackout",
    name: "Solar conjunction",
    steps: [[RadioTower, "Solar conjunction"], [Unplug, "Connection lost"], [Package, "Telemetry held aboard"]],
  },
  {
    id: "shortage",
    name: "Sensor shortage",
    steps: [[Boxes, "Sensors depleted"], [ScanLine, "Survey unavailable"], [CirclePause, "Wait for resupply"]],
  },
];

export function Simulation({ state, dispatch, member }) {
  const [id, setId] = useState("drift");
  const [confirm, setConfirm] = useState(false);
  const s = scenarios.find((x) => x.id === id);
  const done = state.scenarios.includes(id);
  return (
    <div className="ops-grid">
      <section className="panel">
        <div className="plate-body">
          {scenarios.map((x) => (
            <button
              className="scenario-choice"
              key={x.id}
              aria-pressed={x.id === id}
              onClick={() => setId(x.id)}
            >
              <strong>{x.name}</strong>
              {state.scenarios.includes(x.id) ? <Check size={16} aria-label="Scenario applied" /> : <ArrowRight size={15} />}
            </button>
          ))}
          <div className="record">
            <ol className="scenario-sequence" aria-label="Scenario effects">
              {s.steps.map(([Icon, label]) => <li key={label}><Icon size={32} strokeWidth={1.5} aria-hidden="true" /><span>{label}</span></li>)}
            </ol>
            {id === "drift" && (
              <label className="field">
                Astronaut
                <select
                  value={member?.id ?? ""}
                  disabled={!member}
                  onChange={(e) =>
                    dispatch({ type: "select", id: e.target.value })
                  }
                >
                  {state.crew.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <button
              className="command primary"
              disabled={done || (id === "drift" && !member)}
              onClick={() => dispatch({ type: "scenario", scenario: id, crew: member?.id })}
            >
              {done ? "Scenario applied" : "Run scenario"}
            </button>
            {done && id === "drift" && <div className="actions">
              <Link className="text-link" to="/commander/health-alerts">Review health alert <ArrowRight size={14} /></Link>
            </div>}
          </div>
        </div>
      </section>
      <section className="panel">
        <PanelHead icon={Workflow}>Mission state</PanelHead>
        <div className="plate-body">
          <div className="datum">
            <span>Scenarios applied</span>
            <b>{state.scenarios.length} / 3</b>
          </div>
          <div className="datum">
            <span>Earth connection</span>
            <Badge value={state.online ? "Connected" : "Blackout"} />
          </div>
          <div className="datum">
            <span>Crew in critical condition</span>
            <b>{state.crew.filter((c) => c.status === "Critical").length}</b>
          </div>
          <div className="datum">
            <span>Diagnostic sensors</span>
            <b>{state.stock[0]}</b>
          </div>
          <div className="actions">
            <Link className="text-link" to="/commander/dtn-communication">
              View transmissions <ArrowRight size={14} />
            </Link>
            <button className="command" onClick={() => setConfirm(true)}>
              Reset simulation
            </button>
          </div>
          {confirm && (
            <div className="record">
              <p>Restore initial telemetry, inventory, packets, and reviews?</p>
              <div className="actions">
                <button
                  className="command"
                  onClick={() => {
                    dispatch({ type: "reset" });
                    setConfirm(false);
                  }}
                >
                  Restore initial state
                </button>
                <button className="command" onClick={() => setConfirm(false)}>
                  Cancel
                </button>
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
