import { useLocation } from "react-router-dom";
import { Globe, Radio } from "lucide-react";

function EarthTopbar() {
  const location = useLocation();

  const pageNames = {
    "/earth": "Earth Dashboard",
    "/earth/mission-overview": "Mission Overview",
    "/earth/received-alerts": "Received Alerts",
    "/earth/packet-monitoring": "Packet Monitoring"
  };

  const title = pageNames[location.pathname] || "Earth Medical Officer";

  return (
    <header className="earth-topbar">
      <div className="earth-topbar-title">
        <span className="earth-topbar-label">EARTH CONTROL CENTER</span>
        <h2>{title}</h2>
      </div>

      <div className="earth-topbar-right">
        <div className="earth-connection-status">
          <span className="connection-dot"></span>
          <Radio size={15} />
          <span>Receiving data</span>
        </div>

        <div className="earth-user-icon">
          <Globe size={19} />
        </div>
      </div>
    </header>
  );
}

export default EarthTopbar;