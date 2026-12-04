
import { useMemo, useState } from "react";
import { Search, AlertCircle, CheckCircle2, Clock3 } from "lucide-react";

const initialAlerts = [
  {
    id: "ALT-204",
    title: "Elevated heart rate",
    astronaut: "Sarah Chen",
    time: "08:12 UTC",
    priority: "High",
    status: "New",
    description:
      "An elevated heart rate was detected during routine crew monitoring.",
  },
  {
    id: "ALT-203",
    title: "Irregular health pattern",
    astronaut: "Alex Morgan",
    time: "07:48 UTC",
    priority: "Critical",
    status: "New",
    description:
      "An unusual health pattern was detected and requires medical review.",
  },
  {
    id: "ALT-202",
    title: "Communication delay",
    astronaut: "Elena Petrova",
    time: "07:30 UTC",
    priority: "Low",
    status: "Reviewed",
    description:
      "A delay was detected in the transmission of spacecraft health data.",
  },
  {
    id: "ALT-201",
    title: "Temperature variation",
    astronaut: "James Wilson",
    time: "07:15 UTC",
    priority: "Medium",
    status: "Reviewed",
    description:
      "A variation in body temperature was reported by the onboard system.",
  },
];

function ReceivedAlerts() {
  const [alerts, setAlerts] = useState(initialAlerts);
  const [selectedId, setSelectedId] = useState("ALT-203");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");

  const filteredAlerts = useMemo(() => {
    return alerts.filter((alert) => {
      const matchesSearch =
        alert.title.toLowerCase().includes(search.toLowerCase()) ||
        alert.astronaut.toLowerCase().includes(search.toLowerCase());

      const matchesFilter =
        filter === "All" ||
        alert.priority === filter ||
        alert.status === filter;

      return matchesSearch && matchesFilter;
    });
  }, [alerts, search, filter]);

  const selectedAlert = alerts.find((alert) => alert.id === selectedId);

  const markAsReviewed = () => {
    setAlerts((previous) =>
      previous.map((alert) =>
        alert.id === selectedId
          ? { ...alert, status: "Reviewed" }
          : alert
      )
    );
  };

  return (
    <div className="earth-page received-alerts-page">
      <div className="earth-page-heading">
        <div>
          <span className="earth-eyebrow">MEDICAL OPERATIONS</span>
          <h1>Received Alerts</h1>
          <p>Review health notifications received from the spacecraft.</p>
        </div>
      </div>

      <div className="received-alerts-summary">
        <div>
          <span>Total alerts</span>
          <strong>{alerts.length}</strong>
        </div>
        <div>
          <span>New alerts</span>
          <strong>{alerts.filter((a) => a.status === "New").length}</strong>
        </div>
        <div>
          <span>Critical alerts</span>
          <strong>
            {alerts.filter((a) => a.priority === "Critical").length}
          </strong>
        </div>
      </div>

      <div className="received-alerts-toolbar">
        <div className="received-alerts-search">
          <Search size={17} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search alerts or crew members..."
          />
        </div>

        <select value={filter} onChange={(event) => setFilter(event.target.value)}>
          <option value="All">All alerts</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
          <option value="New">New only</option>
          <option value="Reviewed">Reviewed</option>
        </select>
      </div>

      <div className="received-alerts-content">
        <section className="received-alerts-list">
          <div className="received-alerts-list-header">
            <h2>Notifications</h2>
            <span>{filteredAlerts.length} alerts</span>
          </div>

          {filteredAlerts.length === 0 ? (
            <div className="received-alerts-empty">
              No alerts found.
            </div>
          ) : (
            filteredAlerts.map((alert) => (
              <button
                key={alert.id}
                className={`received-alert-row ${
                  selectedId === alert.id ? "selected" : ""
                }`}
                onClick={() => setSelectedId(alert.id)}
              >
                <span className={`received-alert-icon ${alert.priority.toLowerCase()}`}>
                  <AlertCircle size={19} />
                </span>

                <span className="received-alert-main">
                  <strong>{alert.title}</strong>
                  <small>{alert.astronaut} · {alert.time}</small>
                </span>

                <span className={`received-priority ${alert.priority.toLowerCase()}`}>
                  {alert.priority}
                </span>

                <span className={`received-status ${alert.status.toLowerCase()}`}>
                  {alert.status}
                </span>
              </button>
            ))
          )}
        </section>

        <aside className="received-alert-details">
          {selectedAlert ? (
            <>
              <div className="received-detail-top">
                <span className={`received-alert-icon large ${selectedAlert.priority.toLowerCase()}`}>
                  <AlertCircle size={22} />
                </span>
                <span className={`received-priority ${selectedAlert.priority.toLowerCase()}`}>
                  {selectedAlert.priority}
                </span>
              </div>

              <span className="received-detail-id">{selectedAlert.id}</span>
              <h2>{selectedAlert.title}</h2>
              <p className="received-detail-description">
                {selectedAlert.description}
              </p>

              <div className="received-detail-divider" />

              <div className="received-detail-info">
                <div>
                  <span>Crew member</span>
                  <strong>{selectedAlert.astronaut}</strong>
                </div>
                <div>
                  <span>Received at</span>
                  <strong>{selectedAlert.time}</strong>
                </div>
                <div>
                  <span>Status</span>
                  <strong>{selectedAlert.status}</strong>
                </div>
              </div>

              {selectedAlert.status === "New" && (
                <button
                  className="received-review-button"
                  onClick={markAsReviewed}
                >
                  <CheckCircle2 size={17} />
                  Mark as reviewed
                </button>
              )}

              {selectedAlert.status === "Reviewed" && (
                <div className="received-reviewed-message">
                  <CheckCircle2 size={17} />
                  This alert has been reviewed.
                </div>
              )}
            </>
          ) : (
            <div className="received-alerts-empty">
              <Clock3 size={25} />
              Select an alert to see its details.
            </div>
          )}
        </aside>
      </div>

      <p className="received-demo-note">
        Demonstration data · Not connected to the backend yet.
      </p>
    </div>
  );
}

export default ReceivedAlerts;
