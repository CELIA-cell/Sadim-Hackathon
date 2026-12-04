import { useState } from "react";
import {
  ShieldAlert,
  Search,
  Activity,
  TrendingUp,
  AlertTriangle,
  CheckCircle2,
  Clock
} from "lucide-react";

const initialCrew = [
  {
    id: "CR-001",
    name: "James Wilson",
    role: "Commander",
    score: 82,
    level: "Critical",
    confidence: 94,
    factors: ["Heart rate variation", "Sleep pattern change"],
    trend: "Increasing",
    explanation: "Several simulated indicators contribute to an elevated risk score."
  },
  {
    id: "CR-002",
    name: "Sarah Chen",
    role: "Medical Officer",
    score: 64,
    level: "High",
    confidence: 89,
    factors: ["Oxygen variation", "Activity level change"],
    trend: "Stable",
    explanation: "The simulated model detected variations that require monitoring."
  },
  {
    id: "CR-003",
    name: "Alex Morgan",
    role: "Flight Engineer",
    score: 31,
    level: "Low",
    confidence: 91,
    factors: ["Minor temperature variation"],
    trend: "Decreasing",
    explanation: "The simulated indicators remain within the demonstration's low-risk category."
  },
  {
    id: "CR-004",
    name: "Emma Davis",
    role: "Scientist",
    score: 18,
    level: "Low",
    confidence: 96,
    factors: ["No significant variation"],
    trend: "Stable",
    explanation: "No significant simulated risk indicators were detected."
  }
];

function RiskAssessment() {
  const [crew, setCrew] = useState(initialCrew);
  const [selected, setSelected] = useState(initialCrew[0]);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");

  const filteredCrew = crew.filter((member) => {
    const matchesSearch =
      member.name.toLowerCase().includes(search.toLowerCase()) ||
      member.id.toLowerCase().includes(search.toLowerCase());

    const matchesFilter =
      filter === "All" || member.level === filter;

    return matchesSearch && matchesFilter;
  });

  const reviewedCount = crew.filter((member) => member.reviewed).length;

  const markReviewed = () => {
    const updated = crew.map((member) =>
      member.id === selected.id
        ? { ...member, reviewed: !member.reviewed }
        : member
    );

    setCrew(updated);
    setSelected({
      ...selected,
      reviewed: !selected.reviewed
    });
  };

  return (
    <div className="commander-page">
      <div className="page-heading">
        <div>
          <span className="page-eyebrow">CREW SAFETY</span>
          <h1>Risk Assessment</h1>
          <p>Review simulated health risk indicators across the crew.</p>
        </div>
        <div className="risk-heading-icon">
          <ShieldAlert size={25} />
        </div>
      </div>

      <div className="risk-stats">
        <div className="risk-stat-card">
          <span>Total Crew</span>
          <strong>{crew.length}</strong>
          <Activity size={20} />
        </div>
        <div className="risk-stat-card">
          <span>Critical Risk</span>
          <strong>{crew.filter((m) => m.level === "Critical").length}</strong>
          <AlertTriangle size={20} />
        </div>
        <div className="risk-stat-card">
          <span>High Risk</span>
          <strong>{crew.filter((m) => m.level === "High").length}</strong>
          <TrendingUp size={20} />
        </div>
        <div className="risk-stat-card">
          <span>Reviewed</span>
          <strong>{reviewedCount}</strong>
          <CheckCircle2 size={20} />
        </div>
      </div>

      <div className="risk-workspace">
        <section className="dashboard-panel risk-list-panel">
          <div className="panel-heading">
            <div>
              <h2>Crew Risk Overview</h2>
              <p>Select a crew member to inspect the assessment.</p>
            </div>
          </div>

          <div className="risk-toolbar">
            <div className="risk-search">
              <Search size={17} />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search crew..."
              />
            </div>

            <select
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              className="risk-select"
            >
              <option value="All">All levels</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Low">Low</option>
            </select>
          </div>

          <div className="risk-member-list">
            {filteredCrew.map((member) => (
              <button
                key={member.id}
                className={`risk-member-row ${
                  selected.id === member.id ? "selected" : ""
                }`}
                onClick={() => setSelected(member)}
              >
                <div className="risk-member-avatar">
                  {member.name.split(" ").map((n) => n[0]).join("")}
                </div>

                <div className="risk-member-info">
                  <strong>{member.name}</strong>
                  <span>{member.id} · {member.role}</span>
                </div>

                <div className="risk-member-score">
                  <strong>{member.score}</strong>
                  <span>Score</span>
                </div>

                <span className={`risk-level risk-${member.level.toLowerCase()}`}>
                  {member.level}
                </span>
              </button>
            ))}

            {filteredCrew.length === 0 && (
              <div className="risk-empty">No crew members found.</div>
            )}
          </div>
        </section>

        <section className="dashboard-panel risk-detail-panel">
          <div className="panel-heading">
            <div>
              <span className="panel-kicker">SELECTED CREW MEMBER</span>
              <h2>{selected.name}</h2>
              <p>{selected.id} · {selected.role}</p>
            </div>
            <span className={`risk-level risk-${selected.level.toLowerCase()}`}>
              {selected.level}
            </span>
          </div>

          <div className="risk-score-display">
            <div className="risk-score-circle">
              <strong>{selected.score}</strong>
              <span>/ 100</span>
            </div>
            <div>
              <h3>Simulated Risk Score</h3>
              <p>Model confidence: {selected.confidence}%</p>
            </div>
          </div>

          <div className="risk-progress-track">
            <div
              className={`risk-progress-fill risk-fill-${selected.level.toLowerCase()}`}
              style={{ width: `${selected.score}%` }}
            />
          </div>

          <div className="risk-detail-section">
            <h3>Contributing Factors</h3>
            {selected.factors.map((factor) => (
              <div className="risk-factor" key={factor}>
                <AlertTriangle size={16} />
                <span>{factor}</span>
              </div>
            ))}
          </div>

          <div className="risk-detail-section">
            <h3>Assessment Explanation</h3>
            <p className="risk-explanation">{selected.explanation}</p>
          </div>

          <div className="risk-trend">
            <Clock size={17} />
            <span>Trend: {selected.trend}</span>
          </div>

          <button className="risk-review-button" onClick={markReviewed}>
            <CheckCircle2 size={17} />
            {selected.reviewed ? "Mark as Pending" : "Mark as Reviewed"}
          </button>
        </section>
      </div>

      <p className="demo-disclaimer">
        Demonstration data only. Risk scores are fictional and are not medical assessments.
      </p>
    </div>
  );
}

export default RiskAssessment;