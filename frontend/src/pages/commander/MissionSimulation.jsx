import { useState } from "react";
import {
  Play,
  RotateCcw,
  Rocket,
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock
} from "lucide-react";

const scenarios = [
  {
    id: "SC-001",
    name: "Crew Health Degradation",
    description: "Simulate a gradual change in crew health indicators.",
    duration: "48 hours",
    initialRisk: 35,
    finalRisk: 78,
    outcome: "Additional monitoring may be required.",
    events: [
      "Initial crew status loaded",
      "Health indicator variation detected",
      "Risk level increased in the simulation",
      "Monitoring recommendation generated"
    ]
  },
  {
    id: "SC-002",
    name: "Communication Disruption",
    description: "Simulate a temporary loss of communication with Earth.",
    duration: "6 hours",
    initialRisk: 20,
    finalRisk: 42,
    outcome: "Messages remain queued until reconnection.",
    events: [
      "Communication link available",
      "Connection interruption simulated",
      "Messages stored in local queue",
      "Communication link restored"
    ]
  },
  {
    id: "SC-003",
    name: "Medical Supply Shortage",
    description: "Simulate a decrease in available medical resources.",
    duration: "24 hours",
    initialRisk: 25,
    finalRisk: 61,
    outcome: "Inventory review is recommended.",
    events: [
      "Initial inventory loaded",
      "Supply consumption simulated",
      "Low-stock threshold reached",
      "Inventory alert generated"
    ]
  }
];

function MissionSimulation() {
  const [selectedId, setSelectedId] = useState("SC-001");
  const [simulationState, setSimulationState] = useState("Idle");
  const [result, setResult] = useState(null);

  const selectedScenario = scenarios.find(
    (scenario) => scenario.id === selectedId
  );

  const runSimulation = () => {
    setResult({
      ...selectedScenario,
      executedAt: new Date().toLocaleTimeString()
    });
    setSimulationState("Completed");
  };

  const resetSimulation = () => {
    setResult(null);
    setSimulationState("Idle");
  };

  return (
    <div className="commander-page">
      

      <div className="simulation-status-panel">
        <div className="simulation-status-left">
          <div className="simulation-status-icon">
            <Activity size={21} />
          </div>
          <div>
            <span>Simulation Status</span>
            <strong>{simulationState}</strong>
          </div>
        </div>

        <span className={`simulation-state-pill simulation-${simulationState.toLowerCase()}`}>
          {simulationState}
        </span>
      </div>

      <div className="simulation-layout">
        <section className="dashboard-panel simulation-scenarios">
          <div className="panel-heading">
            <div>
              <h2>Available Scenarios</h2>
              
            </div>
          </div>

          <div className="simulation-scenario-list">
            {scenarios.map((scenario) => (
              <button
                key={scenario.id}
                className={`simulation-scenario-card ${
                  selectedId === scenario.id ? "selected" : ""
                }`}
                onClick={() => {
                  setSelectedId(scenario.id);
                  setResult(null);
                  setSimulationState("Idle");
                }}
              >
                <div className="simulation-scenario-top">
                  <span>{scenario.id}</span>
                  <Clock size={15} />
                </div>
                <strong>{scenario.name}</strong>
                <p>{scenario.description}</p>
                <div className="simulation-scenario-footer">
                  <span>Duration: {scenario.duration}</span>
                  <span>{selectedId === scenario.id ? "Selected" : "Select"}</span>
                </div>
              </button>
            ))}
          </div>
        </section>

        <section className="dashboard-panel simulation-result-panel">
          <div className="panel-heading">
            <div>
              <span className="panel-kicker">SCENARIO CONFIGURATION</span>
              <h2>{selectedScenario.name}</h2>
              <p>{selectedScenario.id} · {selectedScenario.duration}</p>
            </div>
          </div>

          <div className="simulation-risk-comparison">
            <div>
              <span>Initial Risk</span>
              <strong>{selectedScenario.initialRisk}</strong>
            </div>
            <div className="simulation-comparison-arrow">
              <Activity size={21} />
            </div>
            <div>
              <span>Simulated Risk</span>
              <strong>{selectedScenario.finalRisk}</strong>
            </div>
          </div>

          <div className="simulation-risk-track">
            <div
              className="simulation-risk-fill"
              style={{ width: `${selectedScenario.finalRisk}%` }}
            />
          </div>

          <div className="simulation-outcome">
            <AlertTriangle size={18} />
            <div>
              <strong>Expected Outcome</strong>
              <p>{selectedScenario.outcome}</p>
            </div>
          </div>

          {result && (
            <div className="simulation-execution-result">
              <div className="simulation-result-heading">
                <CheckCircle2 size={18} />
                <strong>Simulation Completed</strong>
              </div>
              <span>Executed at {result.executedAt}</span>

              <div className="simulation-event-list">
                {result.events.map((event, index) => (
                  <div key={event}>
                    <span>{index + 1}</span>
                    <p>{event}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="simulation-actions">
            <button
              className="simulation-run-button"
              onClick={runSimulation}
            >
              <Play size={16} />
              Run Simulation
            </button>

            <button
              className="simulation-reset-button"
              onClick={resetSimulation}
            >
              <RotateCcw size={16} />
              Reset
            </button>
          </div>
        </section>
      </div>

      
    </div>
  );
}

export default MissionSimulation;