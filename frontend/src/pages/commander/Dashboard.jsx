
import {
  Users,
  Bell,
  ShieldCheck,
  Radio
} from "lucide-react";

const stats = [
  {
    label: "Crew Members",
    value: "04",
    note: "Total crew members",
    icon: Users
  },
  {
    label: "Active Alerts",
    value: "02",
    note: "Require attention",
    icon: Bell
  },
  {
    label: "Mission Risk",
    value: "Low",
    note: "Current assessment",
    icon: ShieldCheck
  },
  {
    label: "DTN Messages",
    value: "08",
    note: "Messages in queue",
    icon: Radio
  }
];

const crewMembers = [
  { initials: "A1", name: "Crew Member 01", status: "Nominal" },
  { initials: "A2", name: "Crew Member 02", status: "Nominal" },
  { initials: "A3", name: "Crew Member 03", status: "Advisory" },
  { initials: "A4", name: "Crew Member 04", status: "Nominal" }
];

const alerts = [
  {
    title: "Health parameter deviation",
    level: "advisory"
  },
  {
    title: "Medical inventory warning",
   
    level: "critical"
  }
];

function Dashboard() {
  return (
    <div className="dashboard-page">
      <section className="page-heading">
        <h2>Mission Overview</h2>
        <p>
          Monitor crew health, mission risks and onboard communication.
        </p>
      </section>

      <section className="dashboard-stats">
        {stats.map((stat) => {
          const Icon = stat.icon;

          return (
            <article className="stat-card" key={stat.label}>
              <div className="stat-card-top">
                <span className="stat-card-label">{stat.label}</span>

                <div className="stat-card-icon">
                  <Icon size={18} />
                </div>
              </div>

              <div className="stat-card-value">{stat.value}</div>
              <p className="stat-card-note">{stat.note}</p>
            </article>
          );
        })}
      </section>

      <section className="dashboard-grid">
        <article className="dashboard-panel">
          <h3 className="panel-title">Crew Status</h3>

          <div className="crew-list">
            {crewMembers.map((member) => (
              <div className="crew-row" key={member.initials}>
                <div className="crew-member">
                  <div className="crew-avatar">{member.initials}</div>

                  <div>
                    <p className="crew-name">{member.name}</p>
                    <p className="crew-role">{member.role}</p>
                  </div>
                </div>

                <span
                  className={`status-pill ${
                    member.status === "Nominal"
                      ? "status-nominal"
                      : "status-advisory"
                  }`}
                >
                  {member.status}
                </span>
              </div>
            ))}
          </div>
        </article>

        <article className="dashboard-panel">
          <h3 className="panel-title">Recent Alerts</h3>

          {alerts.map((alert) => (
            <div className="alert-item" key={alert.title}>
              <span
                className={`alert-indicator ${
                  alert.level === "critical" ? "critical" : ""
                }`}
              ></span>

              <div>
                <p className="alert-title">{alert.title}</p>
                <p className="alert-description">{alert.description}</p>
              </div>
            </div>
          ))}
        </article>
      </section>
    </div>
  );
}

export default Dashboard;
