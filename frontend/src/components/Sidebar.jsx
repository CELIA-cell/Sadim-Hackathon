import { NavLink, useNavigate } from "react-router-dom";
import {
  LayoutDashboard,
  Users,
  Bell,
  ShieldAlert,
  TrendingUp,
  ScanSearch,
  ClipboardList,
  Package,
  Radio,
  Rocket,
  History,
  ChevronLeft,
  ChevronRight,
  LogOut
} from "lucide-react";

const menuItems = [
  {
    title: "Dashboard",
    path: "/commander",
    icon: LayoutDashboard,
    end: true
  },
  {
    title: "Crew Monitoring",
    path: "/commander/crew-monitoring",
    icon: Users
  },
  {
    title: "Health Alerts",
    path: "/commander/health-alerts",
    icon: Bell
  },
  {
    title: "Risk Assessment",
    path: "/commander/risk-assessment",
    icon: ShieldAlert
  },
  {
    title: "Health Forecast",
    path: "/commander/health-forecast",
    icon: TrendingUp
  },
  {
    title: "Anomaly Detection",
    path: "/commander/anomaly-detection",
    icon: ScanSearch
  },
  {
    title: "Countermeasures",
    path: "/commander/countermeasures",
    icon: ClipboardList
  },
  {
    title: "Medical Inventory",
    path: "/commander/medical-inventory",
    icon: Package
  },
  {
    title: "DTN Communication",
    path: "/commander/dtn-communication",
    icon: Radio
  },
  {
    title: "Mission Simulation",
    path: "/commander/mission-simulation",
    icon: Rocket
  },
  {
    title: "Crew History",
    path: "/commander/crew-history",
    icon: History
  }
];

function Sidebar({ collapsed, onToggle }) {
  const navigate = useNavigate();

  const handleLogout = () => {
    navigate("/");
  };

  return (
    <aside className={`commander-sidebar ${collapsed ? "collapsed" : ""}`}>
      <div className="sidebar-header">
        <div className="sidebar-brand">
          <div className="sidebar-brand-icon">B</div>

          {!collapsed && (
            <span className="gradient-text">BioAstra</span>
          )}
        </div>

        <button
          className="sidebar-toggle"
          onClick={onToggle}
          title={collapsed ? "Expand menu" : "Collapse menu"}
          aria-label={collapsed ? "Expand menu" : "Collapse menu"}
        >
          {collapsed ? (
            <ChevronRight size={17} />
          ) : (
            <ChevronLeft size={17} />
          )}
        </button>
      </div>

      <div className="sidebar-section-label">
        {!collapsed && "MISSION CONTROL"}
      </div>

      <nav className="sidebar-nav">
        {menuItems.map((item) => {
          const Icon = item.icon;

          return (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.end}
              title={collapsed ? item.title : ""}
              className={({ isActive }) =>
                `sidebar-link ${isActive ? "active" : ""}`
              }
            >
              <Icon size={19} />
              {!collapsed && <span>{item.title}</span>}
            </NavLink>
          );
        })}
      </nav>

      <div className="sidebar-bottom">
        <button
          className="sidebar-logout"
          onClick={handleLogout}
          title="Logout"
        >
          <LogOut size={19} />
          {!collapsed && <span>Logout</span>}
        </button>
      </div>
    </aside>
  );
}

export default Sidebar;