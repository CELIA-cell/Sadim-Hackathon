
import { useLocation } from "react-router-dom";
import { Radio } from "lucide-react";

const pageNames = {
  "/commander": "Dashboard",
  "/commander/crew-monitoring": "Crew Monitoring",
  "/commander/health-alerts": "Health Alerts",
  "/commander/risk-assessment": "Risk Assessment",
  "/commander/health-forecast": "Health Forecast",
  "/commander/anomaly-detection": "Anomaly Detection",
  "/commander/countermeasures": "Countermeasure Management",
  "/commander/medical-inventory": "Medical Inventory",
  "/commander/dtn-communication": "DTN Communication",
  "/commander/mission-simulation": "Mission Simulation",
  "/commander/crew-history": "Crew History"
};

function Topbar() {
  const location = useLocation();
  const pageTitle = pageNames[location.pathname] || "Mission Commander";

  return (
    <header className="commander-topbar">
      <div>
        <p className="topbar-subtitle">MISSION COMMANDER</p>
        <h1>{pageTitle}</h1>
      </div>

      <div className="dtn-status">
        <span className="dtn-status-dot"></span>
        <Radio size={17} />
        <span>DTN Connected</span>
      </div>
    </header>
  );
}

export default Topbar;
