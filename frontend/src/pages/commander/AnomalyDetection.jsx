import { useState } from "react";
import {
  ScanSearch,
  Search,
  AlertTriangle,
  Activity,
  CheckCircle2,
  Clock,
  Eye
} from "lucide-react";

const initialAnomalies = [
  {
    id: "ANM-001",
    title: "Heart Rate Deviation",
    crew: "James Wilson",
    category: "Cardiovascular",
    severity: "Critical",
    time: "14:32",
    confidence: 96,
    description: "The demonstration model detected an unusual variation in the heart rate data.",
    source: "Wearable sensor"
  },
  {
    id: "ANM-002",
    title: "Oxygen Saturation Variation",
    crew: "Sarah Chen",
    category: "Respiratory",
    severity: "High",
    time: "13:48",
    confidence: 91,
    description: "A simulated oxygen saturation pattern differs from the reference pattern.",
    source: "Oxygen sensor"
  },
  {
    id: "ANM-003",
    title: "Temperature Variation",
    crew: "Alex Morgan",
    category: "Body Temperature",
    severity: "Medium",
    time: "12:16",
    confidence: 87,
    description: "A small temperature variation was detected in the sample data.",
    source: "Temperature sensor"
  },
  {
    id: "ANM-004",
    title: "Activity Pattern Change",
    crew: "Emma Davis",
    category: "Activity",
    severity: "Low",
    time: "10:05",
    confidence: 83,
    description: "The activity pattern differs slightly from the simulated baseline.",
    source: "Activity tracker"
  }
];

function AnomalyDetection() {
  const [anomalies, setAnomalies] = useState(initialAnomalies);
  const [selected, setSelected] = useState(initialAnomalies[0]);
  const [filter, setFilter] = useState("All");
  const [search, setSearch] = useState("");

  const filtered = anomalies.filter((item) => {
    const matchesFilter = filter === "All" || item.severity === filter;
    const matchesSearch =
      item.title.toLowerCase().includes(search.toLowerCase()) ||
      item.crew.toLowerCase().includes(search.toLowerCase()) ||
      item.id.toLowerCase().includes(search.toLowerCase());

    return matchesFilter && matchesSearch;
  });

  const acknowledge = () => {
    const updated = anomalies.map((item) =>
      item.id === selected.id
        ? { ...item, acknowledged: !item.acknowledged }
        : item
    );

    setAnomalies(updated);
    setSelected({
      ...selected,
      acknowledged: !selected.acknowledged
    });
  };

  return (
    <div className="commander-page">
  

      <div className="anomaly-stats">
        <div className="anomaly-stat-card">
          <Activity size={20} />
          <span>Total Anomalies</span>
          <strong>{anomalies.length}</strong>
        </div>
        <div className="anomaly-stat-card">
          <AlertTriangle size={20} />
          <span>Critical</span>
          <strong>{anomalies.filter((a) => a.severity === "Critical").length}</strong>
        </div>
        <div className="anomaly-stat-card">
          <Eye size={20} />
          <span>Under Review</span>
          <strong>{anomalies.filter((a) => !a.acknowledged).length}</strong>
        </div>
        <div className="anomaly-stat-card">
          <CheckCircle2 size={20} />
          <span>Acknowledged</span>
          <strong>{anomalies.filter((a) => a.acknowledged).length}</strong>
        </div>
      </div>

      <div className="anomaly-layout">
        <section className="dashboard-panel anomaly-list-panel">
          <div className="panel-heading">
            <div>
              <h2>Detected Events</h2>
              <p>Choose an event to inspect its details.</p>
            </div>
          </div>

          <div className="anomaly-toolbar">
            <div className="risk-search">
              <Search size={17} />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search anomalies..."
              />
            </div>

            <select
              className="risk-select"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            >
              <option value="All">All severity</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
          </div>

          <div className="anomaly-list">
            {filtered.map((item) => (
              <button
                key={item.id}
                className={`anomaly-row ${
                  selected.id === item.id ? "selected" : ""
                }`}
                onClick={() => setSelected(item)}
              >
                <div className={`anomaly-indicator anomaly-indicator-${item.severity.toLowerCase()}`}>
                  <AlertTriangle size={18} />
                </div>

                <div className="anomaly-row-info">
                  <strong>{item.title}</strong>
                  <span>{item.crew} · {item.time}</span>
                  <small>{item.id}</small>
                </div>

                <span className={`risk-level risk-${item.severity.toLowerCase()}`}>
                  {item.severity}
                </span>
              </button>
            ))}

            {filtered.length === 0 && (
              <div className="risk-empty">No anomalies found.</div>
            )}
          </div>
        </section>

        <section className="dashboard-panel anomaly-detail-panel">
          <div className="panel-heading">
            <div>
              <span className="panel-kicker">ANOMALY DETAILS</span>
              <h2>{selected.title}</h2>
              <p>{selected.id}</p>
            </div>
            <span className={`risk-level risk-${selected.severity.toLowerCase()}`}>
              {selected.severity}
            </span>
          </div>

          <div className="anomaly-detail-highlight">
            <AlertTriangle size={23} />
            <div>
              <strong>{selected.crew}</strong>
              <span>{selected.category}</span>
            </div>
          </div>

          <div className="anomaly-information-grid">
            <div>
              <span>Detection Time</span>
              <strong>{selected.time}</strong>
            </div>
            <div>
              <span>Model Confidence</span>
              <strong>{selected.confidence}%</strong>
            </div>
            <div>
              <span>Data Source</span>
              <strong>{selected.source}</strong>
            </div>
          </div>

          <div className="risk-detail-section">
            <h3>Detection Explanation</h3>
            <p className="risk-explanation">{selected.description}</p>
          </div>

          <div className="anomaly-detection-status">
            <Clock size={17} />
            {selected.acknowledged
              ? "This event has been acknowledged."
              : "This event is awaiting review."}
          </div>

          <button className="risk-review-button" onClick={acknowledge}>
            <CheckCircle2 size={17} />
            {selected.acknowledged ? "Mark as Pending" : "Acknowledge Anomaly"}
          </button>
        </section>
      </div>

      
    </div>
  );
}

export default AnomalyDetection;