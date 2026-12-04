
import { useMemo, useState } from "react";
import {
  AlertTriangle,
  Bell,
  CheckCircle2,
  Clock,
  Search,
  ShieldAlert,
  Activity,
  X,
  Check,
  ChevronRight
} from "lucide-react";

const initialAlerts = [
  {
    id: "ALT-001",
    title: "Heart Rate Deviation",
    crew: "James Wilson",
    crewId: "AST-003",
    priority: "High",
    status: "Active",
    time: "08:42",
    date: "Today",
    description:
      "The recorded heart rate is above the configured monitoring threshold.",
    parameter: "Heart Rate",
    observed: "96 bpm",
    category: "Cardiovascular"
  },
  {
    id: "ALT-002",
    title: "Oxygen Level Variation",
    crew: "Maya Patel",
    crewId: "AST-004",
    priority: "Critical",
    status: "Active",
    time: "08:15",
    date: "Today",
    description:
      "An oxygen saturation variation has been flagged for medical review.",
    parameter: "Oxygen Saturation",
    observed: "94%",
    category: "Respiratory"
  },
  {
    id: "ALT-003",
    title: "Temperature Variation",
    crew: "Sarah Chen",
    crewId: "AST-002",
    priority: "Low",
    status: "Resolved",
    time: "07:30",
    date: "Today",
    description:
      "A small temperature variation was detected and has been reviewed.",
    parameter: "Body Temperature",
    observed: "37.1 °C",
    category: "Temperature"
  },
  {
    id: "ALT-004",
    title: "Blood Pressure Review",
    crew: "Alex Morgan",
    crewId: "AST-001",
    priority: "High",
    status: "Active",
    time: "Yesterday · 21:10",
    date: "Yesterday",
    description:
      "A blood pressure reading was flagged for a follow-up review.",
    parameter: "Blood Pressure",
    observed: "130/85 mmHg",
    category: "Cardiovascular"
  }
];

function HealthAlerts() {
  const [alerts, setAlerts] = useState(initialAlerts);
  const [search, setSearch] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [selectedAlertId, setSelectedAlertId] = useState(null);

  const activeCount = alerts.filter(
    (alert) => alert.status === "Active"
  ).length;

  const criticalCount = alerts.filter(
    (alert) => alert.priority === "Critical" && alert.status === "Active"
  ).length;

  const resolvedCount = alerts.filter(
    (alert) => alert.status === "Resolved"
  ).length;

  const filteredAlerts = useMemo(() => {
    return alerts.filter((alert) => {
      const searchText = search.toLowerCase();

      const matchesSearch =
        alert.title.toLowerCase().includes(searchText) ||
        alert.crew.toLowerCase().includes(searchText) ||
        alert.id.toLowerCase().includes(searchText);

      const matchesPriority =
        priorityFilter === "All" || alert.priority === priorityFilter;

      const matchesStatus =
        statusFilter === "All" || alert.status === statusFilter;

      return matchesSearch && matchesPriority && matchesStatus;
    });
  }, [alerts, search, priorityFilter, statusFilter]);

  const selectedAlert = alerts.find(
    (alert) => alert.id === selectedAlertId
  );

  function markAsResolved(alertId) {
    setAlerts((previousAlerts) =>
      previousAlerts.map((alert) =>
        alert.id === alertId
          ? { ...alert, status: "Resolved" }
          : alert
      )
    );
  }

  return (
    <div className="health-alerts-page">

      {/* Page heading */}
      <section className="page-heading">
        <h2>Health Alerts</h2>
        <p>
          Review health notifications, monitor priorities and track alert status.
        </p>
      </section>

      {/* Alert overview */}
      <section className="alert-overview-grid">
        <article className="alert-overview-card">
          <div className="alert-overview-icon">
            <Bell size={20} />
          </div>
          <div>
            <p>Total Active Alerts</p>
            <h3>{activeCount.toString().padStart(2, "0")}</h3>
          </div>
        </article>

        <article className="alert-overview-card">
          <div className="alert-overview-icon critical-overview-icon">
            <ShieldAlert size={20} />
          </div>
          <div>
            <p>Critical Alerts</p>
            <h3>{criticalCount.toString().padStart(2, "0")}</h3>
          </div>
        </article>

        <article className="alert-overview-card">
          <div className="alert-overview-icon resolved-overview-icon">
            <CheckCircle2 size={20} />
          </div>
          <div>
            <p>Resolved Alerts</p>
            <h3>{resolvedCount.toString().padStart(2, "0")}</h3>
          </div>
        </article>
      </section>

      {/* Search and filters */}
      <section className="alerts-toolbar">
        <div className="alerts-search">
          <Search size={18} />
          <input
            type="text"
            placeholder="Search alerts, crew member or ID..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />

          {search && (
            <button
              type="button"
              onClick={() => setSearch("")}
              aria-label="Clear search"
            >
              <X size={16} />
            </button>
          )}
        </div>

        <select
          className="alerts-filter"
          value={priorityFilter}
          onChange={(event) => setPriorityFilter(event.target.value)}
          aria-label="Filter by priority"
        >
          <option value="All">All priorities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Low">Low</option>
        </select>

        <select
          className="alerts-filter"
          value={statusFilter}
          onChange={(event) => setStatusFilter(event.target.value)}
          aria-label="Filter by status"
        >
          <option value="All">All statuses</option>
          <option value="Active">Active</option>
          <option value="Resolved">Resolved</option>
        </select>
      </section>

      {/* Alerts list */}
      <section className="alerts-list-panel">
        <div className="alerts-list-heading">
          <div>
            <h3>Recent Alerts</h3>
            <p>{filteredAlerts.length} alert(s) found</p>
          </div>

          <span className="alerts-live-indicator">
            <span></span>
            Monitoring
          </span>
        </div>

        <div className="alerts-list">
          {filteredAlerts.length > 0 ? (
            filteredAlerts.map((alert) => (
              <article
                className={`alert-record ${
                  selectedAlertId === alert.id ? "selected" : ""
                }`}
                key={alert.id}
              >
                <div className={`alert-priority-marker ${alert.priority.toLowerCase()}`}></div>

                <div className="alert-record-main">
                  <div className="alert-record-title-row">
                    <div>
                      <h4>{alert.title}</h4>
                      <p className="alert-record-crew">
                        {alert.crew} · {alert.crewId}
                      </p>
                    </div>

                    <span className={`priority-badge ${alert.priority.toLowerCase()}`}>
                      {alert.priority}
                    </span>
                  </div>

                  <div className="alert-record-meta">
                    <span>
                      <Clock size={13} />
                      {alert.date} · {alert.time}
                    </span>

                    <span className={`alert-status ${alert.status.toLowerCase()}`}>
                      {alert.status}
                    </span>
                  </div>
                </div>

                <button
                  type="button"
                  className="alert-view-button"
                  onClick={() => setSelectedAlertId(alert.id)}
                  aria-label={`View ${alert.title}`}
                >
                  <ChevronRight size={19} />
                </button>
              </article>
            ))
          ) : (
            <div className="alerts-empty-state">
              <Search size={25} />
              <h3>No alerts found</h3>
              <p>Try changing your search or filters.</p>
            </div>
          )}
        </div>
      </section>

      {/* Alert details */}
      {selectedAlert && (
        <section className="alert-detail-panel">
          <div className="alert-detail-header">
            <div>
              <p className="detail-eyebrow">ALERT DETAILS · {selectedAlert.id}</p>
              <h3>{selectedAlert.title}</h3>
              <p>{selectedAlert.crew} · {selectedAlert.crewId}</p>
            </div>

            <button
              type="button"
              className="alert-detail-close"
              onClick={() => setSelectedAlertId(null)}
              aria-label="Close alert details"
            >
              <X size={19} />
            </button>
          </div>

          <div className="alert-detail-badges">
            <span className={`priority-badge ${selectedAlert.priority.toLowerCase()}`}>
              {selectedAlert.priority} Priority
            </span>

            <span className={`alert-status ${selectedAlert.status.toLowerCase()}`}>
              {selectedAlert.status}
            </span>
          </div>

          <p className="alert-detail-description">
            {selectedAlert.description}
          </p>

          <div className="alert-detail-data">
            <div>
              <span>Category</span>
              <strong>{selectedAlert.category}</strong>
            </div>

            <div>
              <span>Parameter</span>
              <strong>{selectedAlert.parameter}</strong>
            </div>

            <div>
              <span>Observed value</span>
              <strong>{selectedAlert.observed}</strong>
            </div>

            <div>
              <span>Detected</span>
              <strong>{selectedAlert.date} · {selectedAlert.time}</strong>
            </div>
          </div>

          {selectedAlert.status === "Active" ? (
            <button
              type="button"
              className="resolve-alert-button"
              onClick={() => markAsResolved(selectedAlert.id)}
            >
              <Check size={17} />
              Mark as resolved
            </button>
          ) : (
            <div className="resolved-message">
              <CheckCircle2 size={17} />
              This alert has been marked as resolved.
            </div>
          )}
        </section>
      )}

      <p className="alerts-demo-note">
        Demonstration data only · Alert status changes are temporary.
      </p>

    </div>
  );
}

export default HealthAlerts;
