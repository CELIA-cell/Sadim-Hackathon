import { useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Boxes,
  ClipboardList,
  FlaskConical,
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
    <div className="plate-stack">
      <div className="tabs">
        <Link
          to="/commander/countermeasures"
          aria-current={!inventory ? "page" : undefined}
        >
          Authorized protocols
        </Link>
        <Link
          to="/commander/medical-inventory"
          aria-current={inventory ? "page" : undefined}
        >
          Supply inventory
        </Link>
      </div>
      {inventory ? (
        <section className="panel">
          <PanelHead icon={Boxes} end="DECK B">
            Medical stores
          </PanelHead>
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
                  MED–00{i + 1}
                  <br />
                  {bay}
                </span>
                <div>
                  <h3>{name}</h3>
                  <small>Reserve threshold {min}</small>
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
      ) : (
        <section className="panel">
          <PanelHead icon={ClipboardList} end="SIMULATED">
            Onboard countermeasures
          </PanelHead>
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
                {member.name} has a sleep deficit of {(member.baseSleep - member.sleep).toFixed(1)} h
                against the personal baseline. The work / rest protocol uses crew scheduling time only.
              </Callout>
            )}
            {protocols.map((p, i) => {
              const status = state.actions[member.id + "/" + i];
              const blocked =
                !status && p.resource !== null && state.stock[p.resource] === 0;
              return (
                <div className="record" key={p.name}>
                  <div className="record-meta">
                    <span>PROTOCOL / 0{i + 1}</span>
                    <Badge value={status || "Ready"} />
                  </div>
                  <h3>{p.name}</h3>
                  <p>{p.description}</p>
                  <div className="datum">
                    <span>Resource check</span>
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
                          : "Start simulated protocol"}
                  </button>
                  {blocked && <Link className="text-link" to="/commander/medical-inventory">Inspect stores <ArrowRight size={14} /></Link>}
                </div>
              );
            })}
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
    <div className="ops-grid">
      <section className="panel">
        <PanelHead icon={Radio} end="DTN">
          {earth ? "Ground receiver" : "Store-and-forward queue"}
        </PanelHead>
        <div className="plate-body">
          <div className="toolbar">
            <span className="tiny">{packets.length} PACKETS</span>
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
              <div className="record-meta">
                <span>PACKET DETAIL</span>
                <span>PKT–{detail.id}</span>
              </div>
              <h3>{detail.title}</h3>
              <p>
                {detail.crew
                  ? "Source · " +
                    state.crew.find((c) => c.id === detail.crew)?.name
                  : "Source · Vessel telemetry"}{" "}
                / {detail.state}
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
                {detail.ackDue == null ? "Receipt held at Earth until carrier recovery." : "Acknowledgement in flight · arrival " + stamp(detail.ackDue, true)}
              </p>}
            </div>
          )}
        </div>
      </section>
      <section className="panel">
        <PanelHead icon={Satellite} end="BSA–001">
          Relay control
        </PanelHead>
        <div className="plate-body">
          {!earth && <label className="field">
            Relay profile
            <select value={state.profile} onChange={e => dispatch({ type: "profile", profile: e.target.value })}>
              {Object.entries(linkProfiles).map(([id, item]) => <option key={id} value={id}>{item.name} · {item.label} one way</option>)}
            </select>
          </label>}
          <RelayDiagram state={state} earth={earth} />
          <div className="datum">
            <span>Earth carrier</span>
            <Badge value={state.online ? "Connected" : "Blackout"} />
          </div>
          <div className="datum">
            <span>Round-trip light time</span>
            <b>{profile.roundTrip}</b>
          </div>
          <div className="datum">
            <span>Relay clock</span>
            <b>{stamp(state.minute, true)}</b>
          </div>
          <p className="note">
            Each step advances {profile.label} on the simulation clock. Critical packets lead the
            waiting queue. Packets already in flight finish their transit.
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
              Advance relay <ArrowRight size={14} />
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
    name: "Drift during blackout",
    text: "Inject a combined pulse, HRV, and sleep deviation. A critical packet enters the local queue while Earth is unreachable.",
  },
  {
    id: "blackout",
    name: "Solar conjunction",
    text: "Interrupt the Earth carrier. Queued telemetry stays aboard until the relay is restored.",
  },
  {
    id: "shortage",
    name: "Supply depletion",
    text: "Deplete diagnostic sensors. New survey protocols must wait for available stock.",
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
        <PanelHead icon={FlaskConical} end="LOCAL">
          Scenario injector
        </PanelHead>
        <div className="plate-body">
          {scenarios.map((x, i) => (
            <button
              className="scenario-choice"
              key={x.id}
              aria-pressed={x.id === id}
              onClick={() => setId(x.id)}
            >
              <span className="tiny">SIM–0{i + 1}</span>
              <strong>{x.name}</strong>
              <ArrowRight size={15} />
            </button>
          ))}
          <div className="record">
            <h3>{s.name}</h3>
            <p>{s.text}</p>
            {id === "drift" && (
              <label className="field">
                Target crew
                <select
                  value={member.id}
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
              disabled={done}
              onClick={() => dispatch({ type: "scenario", scenario: id, crew: member.id })}
            >
              {done ? "Scenario injected" : "Inject scenario"}
            </button>
            {done && id === "drift" && <div className="actions">
              <Link className="text-link" to="/commander/health-alerts">Review injected alert <ArrowRight size={14} /></Link>
            </div>}
          </div>
        </div>
      </section>
      <section className="panel">
        <PanelHead icon={Workflow}>Simulation state</PanelHead>
        <div className="plate-body">
          <div className="datum">
            <span>Scenarios injected</span>
            <b>{state.scenarios.length} / 3</b>
          </div>
          <div className="datum">
            <span>Carrier status</span>
            <Badge value={state.online ? "Connected" : "Blackout"} />
          </div>
          <div className="datum">
            <span>Critical crew states</span>
            <b>{state.crew.filter((c) => c.status === "Critical").length}</b>
          </div>
          <div className="datum">
            <span>Diagnostic sensors</span>
            <b>{state.stock[0]}</b>
          </div>
          <Callout>
            Scenario changes are shared across the onboard instruments and saved
            in this browser.
          </Callout>
          <div className="actions">
            <Link className="text-link" to="/commander/dtn-communication">
              Inspect relay <ArrowRight size={14} />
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
