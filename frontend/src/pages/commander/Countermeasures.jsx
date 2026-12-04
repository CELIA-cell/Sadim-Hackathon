import { useState } from "react";
import {
  ShieldCheck,
  Search,
  CheckCircle2,
  Clock,
  ClipboardList,
  Activity,
  ArrowRight
} from "lucide-react";

const initialActions = [
  {
    id: "CM-001",
    title: "Enhanced Monitoring",
    crew: "James Wilson",
    related: "Heart Rate Deviation",
    priority: "Critical",
    status: "Pending",
    description: "Increase the frequency of simulated monitoring updates for this crew member.",
    category: "Monitoring"
  },
  {
    id: "CM-002",
    title: "Medical Review Request",
    crew: "Sarah Chen",
    related: "Oxygen Saturation Variation",
    priority: "High",
    status: "In Progress",
    description: "Prepare a review request for the Earth Medical Officer.",
    category: "Communication"
  },
  {
    id: "CM-003",
    title: "Data Reassessment",
    crew: "Alex Morgan",
    related: "Temperature Variation",
    priority: "Medium",
    status: "Completed",
    description: "Reassess the sample data and compare it with the previous observation.",
    category: "Data Analysis"
  },
  {
    id: "CM-004",
    title: "Routine Observation",
    crew: "Emma Davis",
    related: "Activity Pattern Change",
    priority: "Low",
    status: "Pending",
    description: "Keep the event in the routine observation list.",
    category: "Monitoring"
  }
];

const statusOptions = ["Pending", "In Progress", "Completed"];

function Countermeasures() {
  const [actions, setActions] = useState(initialActions);
  const [selected, setSelected] = useState(initialActions[0]);
  const [filter, setFilter] = useState("All");
  const [search, setSearch] = useState("");

  const filtered = actions.filter((action) => {
    const matchesFilter = filter === "All" || action.status === filter;
    const matchesSearch =
      action.title.toLowerCase().includes(search.toLowerCase()) ||
      action.crew.toLowerCase().includes(search.toLowerCase()) ||
      action.id.toLowerCase().includes(search.toLowerCase());

    return matchesFilter && matchesSearch;
  });

  const updateStatus = (newStatus) => {
    const updated = actions.map((action) =>
      action.id === selected.id
        ? { ...action, status: newStatus }
        : action
    );

    setActions(updated);
    setSelected({
      ...selected,
      status: newStatus
    });
  };

  return (
    <div className="commander-page">
     

      <div className="countermeasure-stats">
        <div className="countermeasure-stat-card">
          <ClipboardList size={20} />
          <span>Total Actions</span>
          <strong>{actions.length}</strong>
        </div>
        <div className="countermeasure-stat-card">
          <Clock size={20} />
          <span>Pending</span>
          <strong>{actions.filter((a) => a.status === "Pending").length}</strong>
        </div>
        <div className="countermeasure-stat-card">
          <Activity size={20} />
          <span>In Progress</span>
          <strong>{actions.filter((a) => a.status === "In Progress").length}</strong>
        </div>
        <div className="countermeasure-stat-card">
          <CheckCircle2 size={20} />
          <span>Completed</span>
          <strong>{actions.filter((a) => a.status === "Completed").length}</strong>
        </div>
      </div>

      <div className="countermeasure-layout">
        <section className="dashboard-panel countermeasure-list-panel">
          <div className="panel-heading">
            <div>
              <h2>Response Actions</h2>
              <p>Track the status of each proposed action.</p>
            </div>
          </div>

          <div className="countermeasure-toolbar">
            <div className="risk-search">
              <Search size={17} />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search actions..."
              />
            </div>

            <select
              className="risk-select"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            >
              <option value="All">All statuses</option>
              <option value="Pending">Pending</option>
              <option value="In Progress">In Progress</option>
              <option value="Completed">Completed</option>
            </select>
          </div>

          <div className="countermeasure-list">
            {filtered.map((action) => (
              <button
                key={action.id}
                onClick={() => setSelected(action)}
                className={`countermeasure-row ${
                  selected.id === action.id ? "selected" : ""
                }`}
              >
                <div className="countermeasure-row-icon">
                  <ShieldCheck size={19} />
                </div>

                <div className="countermeasure-row-info">
                  <strong>{action.title}</strong>
                  <span>{action.crew} · {action.id}</span>
                  <small>{action.related}</small>
                </div>

                <span className={`countermeasure-status status-${action.status.toLowerCase().replace(" ", "-")}`}>
                  {action.status}
                </span>
              </button>
            ))}

            {filtered.length === 0 && (
              <div className="risk-empty">No actions found.</div>
            )}
          </div>
        </section>

        <section className="dashboard-panel countermeasure-detail-panel">
          <div className="panel-heading">
            <div>
              <span className="panel-kicker">ACTION DETAILS</span>
              <h2>{selected.title}</h2>
              <p>{selected.id}</p>
            </div>
            <span className={`countermeasure-status status-${selected.status.toLowerCase().replace(" ", "-")}`}>
              {selected.status}
            </span>
          </div>

          <div className="countermeasure-crew">
            <div className="countermeasure-row-icon">
              <Activity size={20} />
            </div>
            <div>
              <span>Related crew member</span>
              <strong>{selected.crew}</strong>
            </div>
          </div>

          <div className="countermeasure-info-grid">
            <div>
              <span>Priority</span>
              <strong className={`risk-level risk-${selected.priority.toLowerCase()}`}>
                {selected.priority}
              </strong>
            </div>
            <div>
              <span>Category</span>
              <strong>{selected.category}</strong>
            </div>
          </div>

          <div className="risk-detail-section">
            <h3>Related Event</h3>
            <p className="risk-explanation">{selected.related}</p>
          </div>

          <div className="risk-detail-section">
            <h3>Action Description</h3>
            <p className="risk-explanation">{selected.description}</p>
          </div>

          <div className="countermeasure-status-editor">
            <h3>Update Action Status</h3>
            <div className="countermeasure-status-options">
              {statusOptions.map((status) => (
                <button
                  key={status}
                  className={selected.status === status ? "active" : ""}
                  onClick={() => updateStatus(status)}
                >
                  {status}
                </button>
              ))}
            </div>
          </div>

          <div className="countermeasure-next-step">
            <span>Current status</span>
            <strong>{selected.status}</strong>
            <ArrowRight size={17} />
          </div>
        </section>
      </div>

      
    </div>
  );
}

export default Countermeasures;