import { useState } from "react";
import {
  History,
  Search,
  CalendarDays,
  Activity,
  AlertTriangle,
  ShieldCheck,
  MessageSquare,
  Filter
} from "lucide-react";

const historyEvents = [
  {
    id: "EVT-001",
    date: "2026-12-04",
    time: "14:32",
    crew: "James Wilson",
    type: "Health Alert",
    severity: "Critical",
    title: "Heart Rate Deviation",
    description: "A simulated health alert was generated for review.",
    icon: "alert"
  },
  {
    id: "EVT-002",
    date: "2026-12-04",
    time: "13:15",
    crew: "Sarah Chen",
    type: "Health Monitoring",
    severity: "High",
    title: "Oxygen Variation",
    description: "A variation was recorded in the sample monitoring data.",
    icon: "activity"
  },
  {
    id: "EVT-003",
    date: "2026-12-04",
    time: "12:40",
    crew: "Mission System",
    type: "Inventory",
    severity: "Low",
    title: "Inventory Updated",
    description: "A sample medical inventory update was recorded.",
    icon: "shield"
  },
  {
    id: "EVT-004",
    date: "2026-12-03",
    time: "18:20",
    crew: "Alex Morgan",
    type: "Anomaly",
    severity: "Medium",
    title: "Temperature Variation",
    description: "A simulated temperature anomaly was added to the event log.",
    icon: "alert"
  },
  {
    id: "EVT-005",
    date: "2026-12-03",
    time: "16:05",
    crew: "Mission System",
    type: "Communication",
    severity: "Low",
    title: "Health Report Queued",
    description: "A sample health report was added to the DTN message queue.",
    icon: "message"
  },
  {
    id: "EVT-006",
    date: "2026-12-02",
    time: "09:45",
    crew: "Emma Davis",
    type: "Health Monitoring",
    severity: "Low",
    title: "Routine Monitoring",
    description: "A routine sample monitoring record was created.",
    icon: "activity"
  }
];

const iconMap = {
  alert: AlertTriangle,
  activity: Activity,
  shield: ShieldCheck,
  message: MessageSquare
};

function CrewHistory() {
  const [events] = useState(historyEvents);
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("All");
  const [selected, setSelected] = useState(historyEvents[0]);

  const filteredEvents = events.filter((event) => {
    const matchesSearch =
      event.crew.toLowerCase().includes(search.toLowerCase()) ||
      event.title.toLowerCase().includes(search.toLowerCase()) ||
      event.id.toLowerCase().includes(search.toLowerCase());

    const matchesType =
      typeFilter === "All" || event.type === typeFilter;

    return matchesSearch && matchesType;
  });

  return (
    <div className="commander-page">
      

      <div className="history-stats">
        <div className="history-stat-card">
          <History size={20} />
          <span>Total Events</span>
          <strong>{events.length}</strong>
        </div>
        <div className="history-stat-card">
          <Activity size={20} />
          <span>Health Events</span>
          <strong>{events.filter((e) => e.type === "Health Monitoring").length}</strong>
        </div>
        <div className="history-stat-card">
          <AlertTriangle size={20} />
          <span>Alerts</span>
          <strong>{events.filter((e) => e.type === "Health Alert" || e.type === "Anomaly").length}</strong>
        </div>
        <div className="history-stat-card">
          <CalendarDays size={20} />
          <span>Recorded Days</span>
          <strong>{new Set(events.map((e) => e.date)).size}</strong>
        </div>
      </div>

      <div className="history-toolbar">
        <div className="risk-search">
          <Search size={17} />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search crew, event or ID..."
          />
        </div>

        <div className="history-filter">
          <Filter size={16} />
          <select
            className="risk-select"
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
          >
            <option value="All">All event types</option>
            <option value="Health Alert">Health Alert</option>
            <option value="Health Monitoring">Health Monitoring</option>
            <option value="Anomaly">Anomaly</option>
            <option value="Inventory">Inventory</option>
            <option value="Communication">Communication</option>
          </select>
        </div>
      </div>

      <div className="history-layout">
        <section className="dashboard-panel history-timeline-panel">
          <div className="panel-heading">
            <div>
              <h2>Event Timeline</h2>
              <p>Events are displayed from newest to oldest.</p>
            </div>
          </div>

          <div className="history-timeline">
            {filteredEvents.map((event) => {
              const EventIcon = iconMap[event.icon];

              return (
                <button
                  key={event.id}
                  className={`history-event ${
                    selected.id === event.id ? "selected" : ""
                  }`}
                  onClick={() => setSelected(event)}
                >
                  <div className="history-event-marker">
                    <EventIcon size={17} />
                  </div>

                  <div className="history-event-content">
                    <div className="history-event-top">
                      <strong>{event.title}</strong>
                      <span className={`risk-level risk-${event.severity.toLowerCase()}`}>
                        {event.severity}
                      </span>
                    </div>
                    <p>{event.crew}</p>
                    <div className="history-event-meta">
                      <span>{event.date}</span>
                      <span>{event.time}</span>
                      <span>{event.type}</span>
                    </div>
                  </div>
                </button>
              );
            })}

            {filteredEvents.length === 0 && (
              <div className="risk-empty">No history events found.</div>
            )}
          </div>
        </section>

        <section className="dashboard-panel history-detail-panel">
          <div className="panel-heading">
            <div>
              <span className="panel-kicker">EVENT RECORD</span>
              <h2>{selected.title}</h2>
              <p>{selected.id}</p>
            </div>
            <span className={`risk-level risk-${selected.severity.toLowerCase()}`}>
              {selected.severity}
            </span>
          </div>

          <div className="history-detail-icon">
            {(() => {
              const EventIcon = iconMap[selected.icon];
              return <EventIcon size={24} />;
            })()}
          </div>

          <div className="history-detail-fields">
            <div>
              <span>Crew Member</span>
              <strong>{selected.crew}</strong>
            </div>
            <div>
              <span>Event Type</span>
              <strong>{selected.type}</strong>
            </div>
            <div>
              <span>Date</span>
              <strong>{selected.date}</strong>
            </div>
            <div>
              <span>Time</span>
              <strong>{selected.time}</strong>
            </div>
          </div>

          <div className="risk-detail-section">
            <h3>Event Description</h3>
            <p className="risk-explanation">{selected.description}</p>
          </div>

          <div className="history-record-footer">
            <ShieldCheck size={17} />
            <span>Stored in demonstration mission history</span>
          </div>
        </section>
      </div>

     
    </div>
  );
}

export default CrewHistory;