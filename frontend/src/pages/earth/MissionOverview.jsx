import { useState } from "react";
import {
  Users,
  Satellite,
  Activity,
  HeartPulse,
  Thermometer,
  Wind,
  Clock,
  MapPin,
  ShieldCheck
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
    update: "08:15 UTC"
  },
  {
    id: "AST-002",
    name: "Sarah Chen",
    role: "Flight Engineer",
    initials: "SC",
    status: "Advisory",
    heartRate: 91,
    oxygen: 97,
    temperature: 37.1,
    update: "08:12 UTC"
  },
  {
    id: "AST-003",
    name: "James Wilson",
    role: "Medical Officer",
    initials: "JW",
    status: "Nominal",
    heartRate: 68,
    oxygen: 99,
    temperature: 36.5,
    update: "08:10 UTC"
  },
  {
    id: "AST-004",
    name: "Elena Petrova",
    role: "Scientist",
    initials: "EP",
    status: "Nominal",
    heartRate: 75,
    oxygen: 98,
    temperature: 36.8,
    update: "08:05 UTC"
  }
];

function MissionOverview() {
  const [selectedCrew, setSelectedCrew] = useState(crewMembers[0]);

  const nominalCount = crewMembers.filter(
    (member) => member.status === "Nominal"
  ).length;

  const advisoryCount = crewMembers.filter(
    (member) => member.status === "Advisory"
  ).length;

  return (
    <div className="earth-page">
      <div className="earth-page-heading">
        <div>
          <span className="earth-eyebrow">MISSION CONTROL</span>
          <h1>Mission Overview</h1>
          <p>Monitor the overall mission status and crew health indicators.</p>
        </div>

        <span className="earth-status nominal">
          <span className="connection-dot"></span>
          Operational
        </span>
      </div>

      <div className="earth-mission-info-grid">
        <div className="earth-panel earth-mission-info-card">
          <div className="earth-stat-icon purple">
            <Satellite size={21} />
          </div>
          <span>Mission identifier</span>
          <h3>BSA-001</h3>
          <small>Deep Space Mission</small>
        </div>

        <div className="earth-panel earth-mission-info-card">
          <div className="earth-stat-icon blue">
            <Clock size={21} />
          </div>
          <span>Mission duration</span>
          <h3>124 Days</h3>
          <small>Current mission day</small>
        </div>

        <div className="earth-panel earth-mission-info-card">
          <div className="earth-stat-icon green">
            <Users size={21} />
          </div>
          <span>Crew members</span>
          <h3>04</h3>
          <small>All registered members</small>
        </div>

        <div className="earth-panel earth-mission-info-card">
          <div className="earth-stat-icon purple">
            <ShieldCheck size={21} />
          </div>
          <span>Mission status</span>
          <h3 className="earth-green-text">Active</h3>
          <small>Monitoring enabled</small>
        </div>
      </div>

      <section className="earth-panel">
        <div className="earth-panel-heading">
          <div>
            <h3>Crew health overview</h3>
            <p>Current health status reported by the onboard system.</p>
          </div>

          <span className="earth-count">{crewMembers.length} members</span>
        </div>

        <div className="earth-mission-health-summary">
          <div>
            <span className="earth-summary-dot green-dot"></span>
            <strong>{nominalCount}</strong>
            <span>Nominal</span>
          </div>

          <div>
            <span className="earth-summary-dot yellow-dot"></span>
            <strong>{advisoryCount}</strong>
            <span>Advisory</span>
          </div>
        </div>

        <div className="earth-mission-crew-grid">
          {crewMembers.map((member) => (
            <button
              key={member.id}
              className={`earth-mission-crew-card ${
                selectedCrew.id === member.id ? "selected" : ""
              }`}
              onClick={() => setSelectedCrew(member)}
            >
              <div className="earth-mission-crew-top">
                <div className="earth-avatar">{member.initials}</div>

                <span
                  className={`earth-status ${
                    member.status === "Nominal" ? "nominal" : "advisory"
                  }`}
                >
                  {member.status}
                </span>
              </div>

              <strong>{member.name}</strong>
              <span>{member.role}</span>
              <small>{member.id}</small>
            </button>
          ))}
        </div>
      </section>

      <section className="earth-panel earth-selected-health">
        <div className="earth-panel-heading">
          <div>
            <span className="earth-eyebrow">SELECTED CREW MEMBER</span>
            <h3>{selectedCrew.name}</h3>
          </div>

          <span className="earth-count">{selectedCrew.id}</span>
        </div>

        <div className="earth-health-grid">
          <div className="earth-health-metric">
            <div className="earth-metric-top">
              <HeartPulse size={18} />
              <span>Heart rate</span>
            </div>
            <strong>{selectedCrew.heartRate} <small>bpm</small></strong>
          </div>

          <div className="earth-health-metric">
            <div className="earth-metric-top">
              <Wind size={18} />
              <span>Oxygen saturation</span>
            </div>
            <strong>{selectedCrew.oxygen} <small>%</small></strong>
          </div>

          <div className="earth-health-metric">
            <div className="earth-metric-top">
              <Thermometer size={18} />
              <span>Temperature</span>
            </div>
            <strong>{selectedCrew.temperature} <small>°C</small></strong>
          </div>

          <div className="earth-health-metric">
            <div className="earth-metric-top">
              <Activity size={18} />
              <span>Monitoring status</span>
            </div>
            <strong>{selectedCrew.status}</strong>
          </div>
        </div>

        <div className="earth-last-update">
          <Clock size={15} />
          Last report received: {selectedCrew.update}
        </div>
      </section>

      <section className="earth-panel">
        <div className="earth-panel-heading">
          <div>
            <h3>Mission information</h3>
            <p>General mission information.</p>
          </div>
          <MapPin size={19} color="var(--purple-light)" />
        </div>

        <div className="earth-mission-information">
          <div>
            <span>Mission name</span>
            <strong>Deep Space Mission</strong>
          </div>
          <div>
            <span>Mission ID</span>
            <strong>BSA-001</strong>
          </div>
          <div>
            <span>Monitoring center</span>
            <strong>Earth Medical Control</strong>
          </div>
          <div>
            <span>Data source</span>
            <strong>Onboard health system</strong>
          </div>
        </div>
      </section>
    </div>
  );
}

export default MissionOverview;