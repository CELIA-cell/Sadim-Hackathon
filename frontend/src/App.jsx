import {
  BrowserRouter,
  Routes,
  Route,
  Navigate
} from "react-router-dom";

import Login from "./pages/Login";

// Layouts
import CommanderLayout from "./layouts/CommanderLayout";
import EarthLayout from "./layouts/EarthLayout";

// Commander pages
import Dashboard from "./pages/commander/Dashboard";
import CrewMonitoring from "./pages/commander/CrewMonitoring";
import HealthAlerts from "./pages/commander/HealthAlerts";
import RiskAssessment from "./pages/commander/RiskAssessment";
import HealthForecast from "./pages/commander/HealthForecast";
import AnomalyDetection from "./pages/commander/AnomalyDetection";
import Countermeasures from "./pages/commander/Countermeasures";
import MedicalInventory from "./pages/commander/MedicalInventory";
import DTNCommunication from "./pages/commander/DTNCommunication";
import MissionSimulation from "./pages/commander/MissionSimulation";
import CrewHistory from "./pages/commander/CrewHistory";

// Earth pages
import EarthDashboard from "./pages/earth/EarthDashboard";
import MissionOverview from "./pages/earth/MissionOverview";
import ReceivedAlerts from "./pages/earth/ReceivedAlerts";
import PacketMonitoring from "./pages/earth/PacketMonitoring";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Login />} />

        {/* COMMANDER PROFILE */}
        <Route path="/commander" element={<CommanderLayout />}>
          <Route index element={<Dashboard />} />
          <Route path="crew-monitoring" element={<CrewMonitoring />} />
          <Route path="health-alerts" element={<HealthAlerts />} />
          <Route path="risk-assessment" element={<RiskAssessment />} />
          <Route path="health-forecast" element={<HealthForecast />} />
          <Route path="anomaly-detection" element={<AnomalyDetection />} />
          <Route path="countermeasures" element={<Countermeasures />} />
          <Route path="medical-inventory" element={<MedicalInventory />} />
          <Route path="dtn-communication" element={<DTNCommunication />} />
          <Route path="mission-simulation" element={<MissionSimulation />} />
          <Route path="crew-history" element={<CrewHistory />} />
        </Route>

        {/* EARTH MEDICAL OFFICER PROFILE */}
        <Route path="/earth" element={<EarthLayout />}>
          <Route index element={<EarthDashboard />} />
          <Route
            path="mission-overview"
            element={<MissionOverview />}
          />
          <Route
            path="received-alerts"
            element={<ReceivedAlerts />}
          />
          <Route
            path="packet-monitoring"
            element={<PacketMonitoring />}
          />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;