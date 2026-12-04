import { Link } from "react-router-dom";
import useCountUp from "../hooks/useCountUp";

export default function StatCard({ label, value, icon: Icon, to, tone = "" }) {
  const isNumber = typeof value === "number";
  const counted = useCountUp(isNumber ? value : 0);
  const shown = isNumber ? String(counted).padStart(2, "0") : value;

  const body = (
    <>
      <div className="stat-card-top">
        <span className="stat-card-label">{label}</span>
        <div className="stat-card-icon"><Icon size={18} /></div>
      </div>
      <div className="stat-card-value">{shown}</div>
    </>
  );

  return to ? (
    <Link to={to} className={`stat-card stat-link ${tone}`}>{body}</Link>
  ) : (
    <article className={`stat-card ${tone}`}>{body}</article>
  );
}