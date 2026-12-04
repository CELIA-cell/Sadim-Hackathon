import { useState } from "react";
import { Outlet } from "react-router-dom";
import EarthSidebar from "../components/EarthSidebar";
import EarthTopbar from "../components/EarthTopbar";
import "../styles/earth.css";

function EarthLayout() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const toggleSidebar = () => {
    setSidebarCollapsed((previous) => !previous);
  };

  return (
    <div
      className={`earth-layout ${
        sidebarCollapsed ? "earth-sidebar-collapsed" : ""
      }`}
    >
      <EarthSidebar
        collapsed={sidebarCollapsed}
        onToggle={toggleSidebar}
      />

      <div className="earth-main">
        <EarthTopbar />

        <main className="earth-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default EarthLayout;