import { useEffect, useState } from "react";
import {
  BrowserRouter,
  Link,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  Antenna,
  BellRing,
  ChartNoAxesCombined,
  ChevronDown,
  CircuitBoard,
  Cpu,
  FlaskConical,
  Globe2,
  Layers3,
  Radio,
  ShieldCheck,
  SquareActivity,
  Stethoscope,
} from "lucide-react";
import { initialMission, reduceMission } from "./console/mission";
import { Clock, Monitor } from "./console/Instruments";
import {
  AlertDesk,
  Assessment,
  EarthOverview,
  HistoryDesk,
} from "./console/Analysis";
import { Communications, MedicalBay, Simulation } from "./console/Operations";
import CosmicBackground from "./components/CosmicBackground";
import { isDelivered, useMissionCue } from "./console/useMissionCue";
import "./styles/mission-motion.css";

const onboard = [
  {
    icon: SquareActivity,
    label: "Crew monitor",
    pages: ["", "crew-monitoring", "crew-history"],
  },
  { icon: BellRing, label: "Triage", pages: ["health-alerts"] },
  {
    icon: ChartNoAxesCombined,
    label: "Diagnostics",
    pages: ["risk-assessment", "health-forecast", "anomaly-detection"],
  },
  {
    icon: Stethoscope,
    label: "Medical bay",
    pages: ["countermeasures", "medical-inventory"],
  },
  { icon: Radio, label: "Communications", pages: ["dtn-communication"] },
  { icon: FlaskConical, label: "Simulation", pages: ["mission-simulation"] },
];
const ground = [
  { icon: Globe2, label: "Mission overview", pages: ["", "mission-overview"] },
  { icon: BellRing, label: "Received alerts", pages: ["received-alerts"] },
  { icon: Antenna, label: "Packet monitor", pages: ["packet-monitoring"] },
];
const titles = {
  "": "Crew telemetry",
  "crew-monitoring": "Crew telemetry",
  "crew-history": "Mission history",
  "health-alerts": "Health alerts",
  "risk-assessment": "Risk assessment",
  "health-forecast": "Health forecast",
  "anomaly-detection": "Drift analysis",
  countermeasures: "Medical bay",
  "medical-inventory": "Medical inventory",
  "dtn-communication": "Deep-space communications",
  "mission-simulation": "Mission simulation",
  "mission-overview": "Mission overview",
  "received-alerts": "Received alerts",
  "packet-monitoring": "Packet monitoring",
};
const saveKey = "bioastra.flight-console.v1";
function readMission(fallback) {
  try {
    const saved = JSON.parse(localStorage.getItem(saveKey));
    if (
      saved &&
      Array.isArray(saved.crew) &&
      saved.crew.length === 4 &&
      saved.crew.some((c) => c.id === saved.selected)
    ) {
      const initial = initialMission();
      const packets = (saved.packets ?? initial.packets).map(packet => ({
        ...initial.packets.find(seed => seed.id === packet.id),
        ...packet,
      }));
      return { ...initial, ...saved, packets };
    }
  } catch {
    /* A restricted browser can still run a session in memory. */
  }
  return fallback ?? initialMission();
}

function AlertCounter({ mission, earth, count }) {
  const cue = useMissionCue(mission, (before, after) => {
    let alert;
    if (earth) {
      alert = after.packets.find(p => p.level !== "Routine" && isDelivered(p)
        && !after.earthReviewed.includes(p.id)
        && !before.packets.some(old => old.id === p.id && isDelivered(old)));
    } else {
      alert = after.alerts.find(a => !a.reviewed && !before.alerts.some(old => old.id === a.id));
    }
    if (!alert) return;
    return { id: alert.id, level: earth ? alert.level : alert.status, title: alert.title };
  });
  const active = cue && (earth ? !mission.earthReviewed.includes(cue.id)
    : mission.alerts.some(a => a.id === cue.id && !a.reviewed));
  return (
    <>
      {count > 0 && <b key={active ? cue.id : "count"}
        className={active ? "incoming-alert " + cue.level.toLowerCase() : undefined}>{count}</b>}
      <span className="motion-announcement" role="status">
        {active ? cue.level + " alert · " + cue.title : ""}
      </span>
    </>
  );
}

function Brand() {
  return (
    <div className="brand">
      <svg
        viewBox="0 0 42 39"
        width="39"
        height="37"
        aria-hidden="true"
        fill="currentColor"
      >
        <path d="M2 32 19 3h8L10 32zm13 0 7-12h8l-7 12zm13 0 6-10 6 10z" />
      </svg>
      <span>BIOASTRA</span>
    </div>
  );
}

function Station() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const earth = pathname.startsWith("/earth");
  const page = pathname.split("/")[2] || "";
  const nav = earth ? ground : onboard;
  const active = nav.find((item) => item.pages.includes(page));
  const root = earth ? "/earth" : "/commander";
  const [state, setState] = useState(readMission);
  useEffect(() => {
    function syncStation(event) {
      if (event.key === saveKey || event.key === null) setState(readMission());
    }
    window.addEventListener("storage", syncStation);
    return () => window.removeEventListener("storage", syncStation);
  }, []);
  function dispatch(action) {
    function applyAction() {
      const next = reduceMission(readMission(state), action);
      try {
        localStorage.setItem(saveKey, JSON.stringify(next));
      } catch {
        /* Restricted storage still permits an in-memory simulation. */
      }
      setState(next);
    }
    if (navigator.locks) return navigator.locks.request(saveKey, applyAction);
    applyAction();
  }
  const title = earth && !page ? "Ground medical station" : titles[page];
  useEffect(() => {
    document.title = (title || "Medical console") + " · BioAstra";
    window.scrollTo(0, 0);
  }, [title]);
  if (!active) return <Navigate to={root} replace />;
  const member = state.crew.find((c) => c.id === state.selected);
  const openLevels = earth
    ? state.packets.filter(
        (p) =>
          p.level !== "Routine" &&
          isDelivered(p) &&
          !state.earthReviewed.includes(p.id),
      ).map(p => p.level)
    : state.alerts.filter(a => !a.reviewed).map(a => a.status);
  const bellClass = openLevels.length
    ? "alert-bell-pending" + (openLevels.includes("Critical") ? " critical" : "")
    : undefined;
  const props = { state, dispatch, member, page, earth };
  const monitoring = !earth && (!page || page === "crew-monitoring");
  let screen;
  if (earth && (!page || page === "mission-overview"))
    screen = <EarthOverview {...props} />;
  else if (!page || page === "crew-monitoring") screen = <Monitor {...props} />;
  else if (page === "crew-history") screen = <HistoryDesk {...props} />;
  else if (["health-alerts", "received-alerts"].includes(page))
    screen = <AlertDesk {...props} />;
  else if (["countermeasures", "medical-inventory"].includes(page))
    screen = <MedicalBay {...props} />;
  else if (["dtn-communication", "packet-monitoring"].includes(page))
    screen = <Communications key={root} {...props} />;
  else if (page === "mission-simulation") screen = <Simulation {...props} />;
  else screen = <Assessment {...props} />;
  return (
    <div className="console">
      <CosmicBackground />
      <a className="skip" href="#instruments">
        Skip to instruments
      </a>
      <header className="masthead">
        <div className="mast-inner">
          <div className="identity">
            <Brand />
            <span className="brand-divider" />
            <span className="system-name">
              MEDICAL FLIGHT
              <br />
              SYSTEMS
            </span>
          </div>
          <div className="mast-right">
            <div className="met">
              <span>MISSION DAY</span>
              <b>
                SOL{" "}
                {String(42 + Math.floor(state.minute / 1440)).padStart(3, "0")}
              </b>
              <Clock />
            </div>
            <label className="station-switch">
              <Cpu size={15} />
              <select
                aria-label="Operator station"
                value={root}
                onChange={(e) => navigate(e.target.value)}
              >
                <option value="/commander">Onboard station</option>
                <option value="/earth">Earth station</option>
              </select>
              <ChevronDown size={13} />
            </label>
          </div>
        </div>
      </header>
      <nav className="nav" aria-label="Station modules">
        <div className="nav-inner">
          {nav.map((item) => (
            <Link
              key={item.label}
              to={root + (item.pages[0] ? "/" + item.pages[0] : "")}
              aria-current={active === item ? "page" : undefined}
            >
              <item.icon size={19} strokeWidth={1.5} className={item.icon === BellRing ? bellClass : undefined} />
              <span>{item.label}</span>
              {item.icon === BellRing && <AlertCounter key={root} mission={state} earth={earth} count={openLevels.length} />}
            </Link>
          ))}
        </div>
      </nav>
      <main id="instruments" className="workspace">
        <div className="page-title">
          <div>
            <div className="eyebrow">
              <i />
              {earth
                ? "GROUND MEDICAL OPERATIONS"
                : "FLIGHT MEDICAL OPERATIONS"}
              <span>/</span>
              {earth ? "EARTH" : "DECK B"}
            </div>
            <h1>{title}</h1>
          </div>
          {earth && (
            <div className="autonomy">
              <span className="lamp" />
              <span>Ground receiver</span>
              <i className="bars" aria-hidden="true" />
            </div>
          )}
        </div>
        {monitoring && <div className="bank-label"><span><SquareActivity size={14} /> Crew channels</span><span>04 / 04 LINKED</span></div>}
        {screen}
      </main>
      <footer className="station-footer">
        <div>
          <CircuitBoard size={15} />
          <b>BIOASTRA OS</b>
          <span>/</span> LOCAL SIMULATION
        </div>
        <div>
          <Layers3 size={13} /> BSA-001 <span>/</span> <ShieldCheck size={13} />{" "}
          {earth ? "EARTH MEDICAL" : "ONBOARD MEDICAL"}
        </div>
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Station />} />
        <Route path="/commander/*" element={<Station />} />
        <Route path="/earth/*" element={<Station />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
