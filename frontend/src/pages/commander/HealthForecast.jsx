import { useState } from "react";
import {
  Activity,
  Clock,
  TrendingUp,
  TrendingDown,
  CalendarClock,
  UserRound
} from "lucide-react";

const forecasts = [
  {
    id: "CR-001",
    name: "James Wilson",
    status: "Attention",
    summary: "A simulated increase in risk indicators is expected.",
    periods: [
      { time: "Now", value: 82 },
      { time: "+12h", value: 85 },
      { time: "+24h", value: 88 },
      { time: "+36h", value: 79 },
      { time: "+48h", value: 74 }
    ],
    factors: ["Heart rate variation", "Sleep pattern change"]
  },
  {
    id: "CR-002",
    name: "Sarah Chen",
    status: "Monitor",
    summary: "The simulated forecast remains relatively stable.",
    periods: [
      { time: "Now", value: 64 },
      { time: "+12h", value: 62 },
      { time: "+24h", value: 65 },
      { time: "+36h", value: 60 },
      { time: "+48h", value: 58 }
    ],
    factors: ["Oxygen variation", "Activity level change"]
  },
  {
    id: "CR-003",
    name: "Alex Morgan",
    status: "Stable",
    summary: "No major change is predicted by the demonstration model.",
    periods: [
      { time: "Now", value: 31 },
      { time: "+12h", value: 30 },
      { time: "+24h", value: 29 },
      { time: "+36h", value: 28 },
      { time: "+48h", value: 27 }
    ],
    factors: ["Minor temperature variation"]
  },
  {
    id: "CR-004",
    name: "Emma Davis",
    status: "Stable",
    summary: "The simulated indicators remain stable.",
    periods: [
      { time: "Now", value: 18 },
      { time: "+12h", value: 18 },
      { time: "+24h", value: 17 },
      { time: "+36h", value: 17 },
      { time: "+48h", value: 16 }
    ],
    factors: ["No significant variation"]
  }
];

function HealthForecast() {
  const [selected, setSelected] = useState(forecasts[0]);
  const [horizon, setHorizon] = useState("48h");

  const visiblePeriods =
    horizon === "24h"
      ? selected.periods.slice(0, 3)
      : selected.periods;

  return (
    <div className="commander-page">
      <div className="page-heading">
        <div>
          <span className="page-eyebrow">PREDICTIVE MONITORING</span>
          <h1>Health Forecast</h1>
          <p>Explore the simulated health forecast for the next 48 hours.</p>
        </div>
        <div className="risk-heading-icon">
          <CalendarClock size={25} />
        </div>
      </div>

      <div className="forecast-summary-grid">
        <div className="forecast-summary-card">
          <Clock size={20} />
          <span>Forecast Horizon</span>
          <strong>48 Hours</strong>
        </div>
        <div className="forecast-summary-card">
          <UserRound size={20} />
          <span>Crew Members</span>
          <strong>{forecasts.length}</strong>
        </div>
        <div className="forecast-summary-card">
          <TrendingUp size={20} />
          <span>Needs Attention</span>
          <strong>{forecasts.filter((f) => f.status === "Attention").length}</strong>
        </div>
      </div>

      <div className="forecast-layout">
        <section className="dashboard-panel forecast-crew-panel">
          <div className="panel-heading">
            <div>
              <h2>Crew Forecasts</h2>
              <p>Select a member to view the forecast.</p>
            </div>
          </div>

          <div className="forecast-crew-list">
            {forecasts.map((member) => (
              <button
                key={member.id}
                onClick={() => setSelected(member)}
                className={`forecast-crew-item ${
                  selected.id === member.id ? "selected" : ""
                }`}
              >
                <div className="forecast-avatar">
                  {member.name.split(" ").map((n) => n[0]).join("")}
                </div>
                <div>
                  <strong>{member.name}</strong>
                  <span>{member.id}</span>
                </div>
                <span className={`forecast-status forecast-${member.status.toLowerCase()}`}>
                  {member.status}
                </span>
              </button>
            ))}
          </div>
        </section>

        <section className="dashboard-panel forecast-detail-panel">
          <div className="forecast-detail-heading">
            <div>
              <span className="panel-kicker">HEALTH PROJECTION</span>
              <h2>{selected.name}</h2>
              <p>{selected.id}</p>
            </div>

            <div className="forecast-horizon-switch">
              <button
                className={horizon === "24h" ? "active" : ""}
                onClick={() => setHorizon("24h")}
              >
                24h
              </button>
              <button
                className={horizon === "48h" ? "active" : ""}
                onClick={() => setHorizon("48h")}
              >
                48h
              </button>
            </div>
          </div>

          <div className="forecast-current-value">
            <div>
              <span>Current simulated score</span>
              <strong>{selected.periods[0].value}/100</strong>
            </div>
            <span className="forecast-current-label">{selected.status}</span>
          </div>

          <div className="forecast-chart">
            {visiblePeriods.map((period, index) => (
              <div className="forecast-chart-column" key={period.time}>
                <div className="forecast-bar-area">
                  <div
                    className="forecast-bar"
                    style={{ height: `${period.value}%` }}
                  >
                    <span>{period.value}</span>
                  </div>
                </div>
                <span className="forecast-time">{period.time}</span>
              </div>
            ))}
          </div>

          <div className="forecast-chart-legend">
            <span />
            Simulated risk indicator
          </div>

          <div className="forecast-insight">
            <Activity size={19} />
            <div>
              <strong>Forecast Summary</strong>
              <p>{selected.summary}</p>
            </div>
          </div>

          <div className="forecast-factors">
            <h3>Factors considered</h3>
            {selected.factors.map((factor) => (
              <div key={factor}>
                <span>{factor}</span>
                <TrendingDown size={16} />
              </div>
            ))}
          </div>
        </section>
      </div>

      <p className="demo-disclaimer">
        Forecast values are fictional demonstration data, not real predictions or medical advice.
      </p>
    </div>
  );
}

export default HealthForecast;