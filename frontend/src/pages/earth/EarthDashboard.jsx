import {
  Users,
  Activity,
  AlertTriangle,
  Radio,
  ArrowUpRight,
  Clock,
  CheckCircle2,
  Satellite,
  ChevronRight
} from "lucide-react";
import { Link } from "react-router-dom";

const recentAlerts = [
  {
    id: "ALT-204",
    title: "Elevated heart rate",
    astronaut: "Sarah Chen",
    priority: "High",
    time: "08:12 UTC"
  },
  {
    id: "ALT-203",
    title: "Irregular health pattern",
    astronaut: "Alex Morgan",
    priority: "Critical",
    time: "07:48 UTC"
  },
  {
    id: "ALT-202",
    title: "Communication delay",
    astronaut: "Elena Petrova",
    priority: "Low",
    time: "07:30 UTC"
  }
];

function EarthDashboard() {
  return (
    <div className="earth-page">
      <div className="earth-page-heading">
        <div>
          <span className="earth-eyebrow">EARTH CONTROL CENTER</span>
          <h1>Earth Dashboard</h1>
          <p>Monitor mission activity and incoming crew health information.</p>
        </div>

        <div className="earth-live-indicator">
          <span className="connection-dot"></span>
          Mission monitoring
        </div>
      </div>

      <section className="earth-mission-banner">
        <div className="earth-banner-content">
          <span className="earth-eyebrow">CURRENT MISSION</span>
          <h2>Deep Space Mission</h2>
          <p>Continuous monitoring of crew health and spacecraft communications.</p>

          <div className="earth-banner-details">
            <span><Satellite size={15} /> Mission ID: BSA-001</span>
            <span><Clock size={15} /> Mission Day: 124</span>
          </div>
        </div>

        <div className="earth-banner-visual">
          <div className="earth-orbit orbit-one"></div>
          <div className="earth-orbit orbit-two"></div>
          <div className="earth-planet">
            <Satellite size={35} />
          </div>
        </div>
      </section>

      <div className="earth-stats-grid">
        <div className="earth-stat-card">
          <div className="earth-stat-icon purple">
            <Users size={21} />
          </div>
          <div>
            <span>Crew members</span>
            <h2>04</h2>
            <small>Registered astronauts</small>
          </div>
        </div>

        <div className="earth-stat-card">
          <div className="earth-stat-icon green">
            <Activity size={21} />
          </div>
          <div>
            <span>Nominal status</span>
            <h2>03</h2>
            <small>Stable health reports</small>
          </div>
        </div>

        <div className="earth-stat-card">
          <div className="earth-stat-icon red">
            <AlertTriangle size={21} />
          </div>
          <div>
            <span>Active alerts</span>
            <h2>02</h2>
            <small>Require attention</small>
          </div>
        </div>

        <div className="earth-stat-card">
          <div className="earth-stat-icon blue">
            <Radio size={21} />
          </div>
          <div>
            <span>Pending packets</span>
            <h2>03</h2>
            <small>Waiting for delivery</small>
          </div>
        </div>
      </div>

      <div className="earth-dashboard-grid">
        <section className="earth-panel">
          <div className="earth-panel-heading">
            <div>
              <h3>Recent alerts</h3>
              <p>Latest notifications received from the spacecraft.</p>
            </div>

            <Link to="/earth/received-alerts" className="earth-view-link">
              View all <ChevronRight size={15} />
            </Link>
          </div>

          <div className="earth-dashboard-alerts">
            {recentAlerts.map((alert) => (
              <div className="earth-dashboard-alert" key={alert.id}>
                <div className={`earth-alert-symbol ${alert.priority.toLowerCase()}`}>
                  <AlertTriangle size={18} />
                </div>

                <div className="earth-dashboard-alert-info">
                  <strong>{alert.title}</strong>
                  <span>{alert.astronaut} · {alert.time}</span>
                </div>

                <span className={`earth-priority ${alert.priority.toLowerCase()}`}>
                  {alert.priority}
                </span>
              </div>
            ))}
          </div>
        </section>

        <section className="earth-panel">
          <div className="earth-panel-heading">
            <div>
              <h3>Communication status</h3>
              <p>Spacecraft data transmission overview.</p>
            </div>
            <Radio size={19} color="var(--purple-light)" />
          </div>

          <div className="earth-communication-status">
            <div className="earth-communication-icon">
              <CheckCircle2 size={25} />
            </div>

            <div>
              <strong>Link available</strong>
              <span>Last communication: 08:15 UTC</span>
            </div>

            <span className="earth-status nominal">Connected</span>
          </div>

          <div className="earth-communication-stats">
            <div>
              <span>Packets received</span>
              <strong>128</strong>
            </div>
            <div>
              <span>Packets pending</span>
              <strong>03</strong>
            </div>
          </div>

          <Link to="/earth/packet-monitoring" className="earth-panel-link">
            Open packet monitoring <ArrowUpRight size={15} />
          </Link>
        </section>
      </div>

      <section className="earth-panel earth-dashboard-bottom">
        <div className="earth-panel-heading">
          <div>
            <h3>Mission overview</h3>
            <p>Quick access to the mission monitoring page.</p>
          </div>
        </div>

        <div className="earth-overview-summary">
          <div className="earth-overview-item">
            <span>Mission status</span>
            <strong className="earth-green-text">Operational</strong>
          </div>

          <div className="earth-overview-item">
            <span>Crew health</span>
            <strong>Under monitoring</strong>
          </div>

          <div className="earth-overview-item">
            <span>Communication</span>
            <strong className="earth-green-text">Connected</strong>
          </div>

          <Link to="/earth/mission-overview" className="earth-primary-button">
            Mission details <ArrowUpRight size={16} />
          </Link>
        </div>
      </section>
    </div>
  );
}

export default EarthDashboard;