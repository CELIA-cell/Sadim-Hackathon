import { NavLink, useNavigate } from "react-router-dom";
import {
  Menu,
  X,
  LayoutDashboard,
  Satellite,
  Siren,
  Radio,
  LogOut,
  Globe
} from "lucide-react";

function EarthSidebar({ collapsed, onToggle }) {
  const navigate = useNavigate();

  const menuItems = [
    {
      label: "Dashboard",
      path: "/earth",
      icon: LayoutDashboard,
      end: true
    },
    {
      label: "Mission Overview",
      path: "/earth/mission-overview",
      icon: Satellite
    },
    {
      label: "Received Alerts",
      path: "/earth/received-alerts",
      icon: Siren
    },
    {
      label: "Packet Monitoring",
      path: "/earth/packet-monitoring",
      icon: Radio
    }
  ];

  return (
    <aside className={`earth-sidebar ${collapsed ? "collapsed" : ""}`}>
      <div className="earth-sidebar-header">
        <div className="earth-brand">
          <div className="earth-brand-icon">
            <Globe size={22} />
          </div>

          {!collapsed && (
            <div className="earth-brand-text">
              <span>BioAstra</span>
              <small>Earth Medical</small>
            </div>
          )}
        </div>

        <button
          className="earth-sidebar-toggle"
          onClick={onToggle}
          title={collapsed ? "Expand menu" : "Collapse menu"}
        >
          {collapsed ? <Menu size={19} /> : <X size={19} />}
        </button>
      </div>

      <div className="earth-sidebar-label">
        {!collapsed && "MEDICAL OPERATIONS"}
      </div>

      <nav className="earth-sidebar-nav">
        {menuItems.map((item) => {
          const Icon = item.icon;

          return (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.end}
              title={collapsed ? item.label : ""}
              className={({ isActive }) =>
                `earth-sidebar-link ${isActive ? "active" : ""}`
              }
            >
              <Icon size={19} />
              {!collapsed && <span>{item.label}</span>}
            </NavLink>
          );
        })}
      </nav>

      <div className="earth-sidebar-bottom">
        <button
          className="earth-logout-button"
          onClick={() => navigate("/")}
          title="Logout"
        >
          <LogOut size={19} />
          {!collapsed && <span>Logout</span>}
        </button>
      </div>
    </aside>
  );
}

export default EarthSidebar;