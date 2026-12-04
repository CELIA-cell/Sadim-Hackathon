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
  Radio,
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
  { icon: BellRing, label: "Health alerts", pages: ["health-alerts"] },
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
  "anomaly-detection": "Changes from baseline",
  countermeasures: "Medical bay",
  "medical-inventory": "Medical inventory",
  "dtn-communication": "Communications with Earth",
  "mission-simulation": "Mission simulation",
  "mission-overview": "Mission overview",
  "received-alerts": "Received alerts",
  "packet-monitoring": "Received transmissions",
};
const saveKey = "bioastra.flight-console.v1";
function readMission(fallback) {
  try {
    const saved = JSON.parse(localStorage.getItem(saveKey));
    if (Array.isArray(saved?.crew)) {
      const initial = initialMission();
      const packets = (saved.packets ?? initial.packets).map(packet => ({
        ...initial.packets.find(seed => seed.id === packet.id),
        ...packet,
      }));
      const selected = saved.crew.some(c => c.id === saved.selected) ? saved.selected : saved.crew[0]?.id;
      return { ...initial, ...saved, packets, selected };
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
      <img src="/favicon.svg" width="37" height="37" alt="" />
      <span>BioAstra</span>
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
  const isCrewMonitor = !earth && (!page || page === "crew-monitoring");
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
  let screen;
  if (earth && (!page || page === "mission-overview"))
    screen = <EarthOverview {...props} />;
  else if (isCrewMonitor) screen = <Monitor {...props} />;
  else if (page === "crew-history") screen = <HistoryDesk {...props} />;
  else if (["health-alerts", "received-alerts"].includes(page))
    screen = <AlertDesk {...props} />;
  else if (["countermeasures", "medical-inventory"].includes(page))
    screen = <MedicalBay {...props} />;
  else if (["dtn-communication", "packet-monitoring"].includes(page))
    screen = <Communications key={root} {...props} />;
  else if (page === "mission-simulation") screen = <Simulation {...props} />;
  else screen = <Assessment {...props} />;
  if (!member && !earth && ["", "crew-monitoring", "risk-assessment", "health-forecast", "anomaly-detection"].includes(page)) {
    screen = <p className="panel empty">No crew assigned.</p>;
  }
  return (
    <div className="console" data-module={active.label}>
      <CosmicBackground />
      <a className="skip" href="#instruments">
        Skip to instruments
      </a>
      <header className="masthead">
        <div className="mast-inner">
          <div className="identity">
            <Brand />
          </div>
          <div className="mast-right">
            <div className="met">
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
      <main id="instruments" className="workspace" aria-label={isCrewMonitor ? title : undefined}>
        {!isCrewMonitor && !(member && active.label === "Diagnostics") && <div className="page-title">
          <h1>{title}</h1>
        </div>}
        {screen}
      </main>
      <footer className="station-footer">
        <div>
          <CircuitBoard size={15} />
          Local simulation
        </div>
        {isCrewMonitor && <Link to="/commander/crew-history">Mission history</Link>}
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
