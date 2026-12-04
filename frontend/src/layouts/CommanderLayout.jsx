import { useState } from "react";
import { Outlet, useLocation } from "react-router-dom";
import Sidebar from "../components/Sidebar";
import Topbar from "../components/Topbar";
import useSpotlight from "../hooks/useSpotlight";
import "../styles/commander.css";

function CommanderLayout() {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const location = useLocation();
  useSpotlight();

  return (
    <div className={`commander-layout ${sidebarCollapsed ? "sidebar-collapsed" : ""}`}>
      <Sidebar collapsed={sidebarCollapsed} onToggle={() => setSidebarCollapsed((p) => !p)} />
      <div className="commander-main">
        <Topbar />
        <main key={location.pathname} className="commander-content page-enter">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default CommanderLayout;