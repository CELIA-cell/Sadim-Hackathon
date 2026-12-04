import { useNavigate } from "react-router-dom";
import { Orbit, Satellite, Stethoscope } from "lucide-react";

import "../styles/login.css";

function Login() {
  const navigate = useNavigate();

  return (
    <main className="login-page">

      {/* Background */}
      <div className="stars stars-one"></div>
      <div className="stars stars-two"></div>
      <div className="login-orb orb-one"></div>
      <div className="login-orb orb-two"></div>

      {/* Header */}
      <header className="login-header">
        <div className="login-brand">
          <div className="brand-symbol">
            <Orbit size={27} />
          </div>

          <div className="brand-text">
            <h2>BIOASTRA</h2>
          </div>
        </div>
      </header>

      {/* Main content */}
      <section className="profile-container">

        <div className="profile-heading">
          <h1>
            Welcome <span className="gradient-text">aboard.</span>
          </h1>

          <p className="profile-slogan">
            Intelligent health monitoring, wherever the mission takes you.
          </p>
        </div>

        {/* Profile selection */}
        <div className="profile-cards">

          <button
            type="button"
            className="profile-card"
            onClick={() => navigate("/commander")}
          >
            <div className="profile-card-icon">
              <Satellite size={34} />
            </div>

            <div className="profile-card-info">
              <h3>Mission Commander</h3>
            </div>
          </button>

          <button
            type="button"
            className="profile-card"
            onClick={() => navigate("/earth")}
          >
            <div className="profile-card-icon">
              <Stethoscope size={34} />
            </div>

            <div className="profile-card-info">
              <h3>Earth Medical Officer</h3>
            </div>
          </button>

        </div>
      </section>

    </main>
  );
}

export default Login;