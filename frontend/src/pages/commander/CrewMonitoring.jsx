
import { useState } from "react";
import {
  Search,
  HeartPulse,
  Activity,
  Thermometer,
  Droplets,
  Clock,
  UserRound,
  ChevronRight,
  X
} from "lucide-react";

const crewMembers = [
  {
    id: "AST-001",
    name: "Alex Morgan",
    role: "Mission Commander",
    initials: "AM",
    status: "Nominal",
    heartRate: 72,
    oxygen: 98,
    temperature: 36.7,
    bloodPressure: "120/80",
    lastUpdate: "2 min ago"
  },
  {
    id: "AST-002",
    name: "Sarah Chen",
    role: "Flight Engineer",
    initials: "SC",
    status: "Nominal",
    heartRate: 68,
    oxygen: 99,
    temperature: 36.5,
    bloodPressure: "118/78",
    lastUpdate: "1 min ago"
  },
  {
    id: "AST-003",
    name: "James Wilson",
    role: "Medical Officer",
    initials: "JW",
    status: "Advisory",
    heartRate: 96,
    oxygen: 96,
    temperature: 37.2,
    bloodPressure: "130/85",
    lastUpdate: "Just now"
  },
  {
    id: "AST-004",
    name: "Maya Patel",
    role: "Mission Specialist",
    initials: "MP",
    status: "Nominal",
    heartRate: 74,
    oxygen: 98,
    temperature: 36.6,
    bloodPressure: "122/79",
    lastUpdate: "3 min ago"
  }
];

function CrewMonitoring() {
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");
  const [selectedCrew, setSelectedCrew] = useState(null);

  const filteredCrew = crewMembers.filter((member) => {
    const matchesSearch =
      member.name.toLowerCase().includes(search.toLowerCase()) ||
      member.id.toLowerCase().includes(search.toLowerCase());

    const matchesFilter =
      filter === "All" || member.status === filter;

    return matchesSearch && matchesFilter;
  });

  return (
    <div className="crew-monitoring-page">

      <section className="page-heading">
        <h2>Crew Monitoring</h2>
        <p>
          Monitor crew members and review their current health parameters.
        </p>
      </section>

      {/* Overview */}
      <section className="crew-overview">
        <article className="crew-overview-card">
          <div className="crew-overview-icon">
            <UserRound size={20} />
          </div>
          <div>
            <p>Total Crew</p>
            <h3>04</h3>
          </div>
        </article>

        <article className="crew-overview-card">
          <div className="crew-overview-icon nominal-icon">
            <HeartPulse size={20} />
          </div>
          <div>
            <p>Nominal</p>
            <h3>03</h3>
          </div>
        </article>

        <article className="crew-overview-card">
          <div className="crew-overview-icon advisory-icon">
            <Activity size={20} />
          </div>
          <div>
            <p>Advisory</p>
            <h3>01</h3>
          </div>
        </article>
      </section>

      {/* Search and filters */}
      <section className="crew-toolbar">
        <div className="crew-search">
          <Search size={18} />
          <input
            type="text"
            placeholder="Search by name or crew ID..."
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
          className="crew-filter"
          value={filter}
          onChange={(event) => setFilter(event.target.value)}
          aria-label="Filter by health status"
        >
          <option value="All">All stats</option>
          <option value="Nominal">Nominal</option>
          <option value="Advisory">Advisory</option>
        </select>
      </section>

      {/* Crew members */}
      <section className="crew-members-grid">
        {filteredCrew.length > 0 ? (
          filteredCrew.map((member) => (
            <article
              className={`crew-profile-card ${
                selectedCrew?.id === member.id ? "selected" : ""
              }`}
              key={member.id}
              onClick={() => setSelectedCrew(member)}
            >
              <div className="crew-profile-top">
                <div className="crew-profile-avatar">
                  {member.initials}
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

              <div className="crew-profile-info">
                <h3>{member.name}</h3>
                <p>{member.role}</p>
                <span className="crew-id">{member.id}</span>
              </div>

              <div className="crew-quick-data">
                <div>
                  <HeartPulse size={16} />
                  <span>{member.heartRate} bpm</span>
                </div>

                <div>
                  <Activity size={16} />
                  <span>{member.oxygen}% SpO₂</span>
                </div>
              </div>

              <div className="crew-card-footer">
                <span>View health details</span>
                <ChevronRight size={17} />
              </div>
            </article>
          ))
        ) : (
          <div className="crew-empty-state">
            <Search size={25} />
            <h3>No crew members found</h3>
            <p>Try another name, ID or health status.</p>
          </div>
        )}
      </section>

      {/* Selected crew details */}
      {selectedCrew && (
        <section className="crew-detail-panel">
          <div className="crew-detail-header">
            <div>
              <p className="detail-eyebrow">CREW HEALTH PROFILE</p>
              <h3>{selectedCrew.name}</h3>
              <p>{selectedCrew.id} · {selectedCrew.role}</p>
            </div>

            <button
              type="button"
              className="detail-close"
              onClick={() => setSelectedCrew(null)}
              aria-label="Close crew details"
            >
              <X size={19} />
            </button>
          </div>

          <div className="crew-detail-status">
            <span
              className={`status-pill ${
                selectedCrew.status === "Nominal"
                  ? "status-nominal"
                  : "status-advisory"
              }`}
            >
              {selectedCrew.status}
            </span>

            <span className="last-update">
              <Clock size={14} />
              Updated {selectedCrew.lastUpdate}
            </span>
          </div>

          <div className="health-parameters-grid">
            <div className="health-parameter">
              <HeartPulse size={19} />
              <p>Heart Rate</p>
              <h4>{selectedCrew.heartRate} <small>bpm</small></h4>
            </div>

            <div className="health-parameter">
              <Activity size={19} />
              <p>Oxygen Saturation</p>
              <h4>{selectedCrew.oxygen}<small>%</small></h4>
            </div>

            <div className="health-parameter">
              <Thermometer size={19} />
              <p>Temperature</p>
              <h4>{selectedCrew.temperature}<small>°C</small></h4>
            </div>

            <div className="health-parameter">
              <Droplets size={19} />
              <p>Blood Pressure</p>
              <h4>{selectedCrew.bloodPressure}</h4>
            </div>
          </div>
        </section>
      )}

    </div>
  );
}

export default CrewMonitoring;
