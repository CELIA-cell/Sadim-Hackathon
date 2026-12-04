import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";
import "./styles/console.css";
import "./styles/stations.css";
import "./styles/flight-deck.css";
import "./styles/instrument-palette.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);

if (import.meta.env.PROD && "serviceWorker" in navigator) {
  const workers = navigator.serviceWorker;
  let controller = workers.controller;
  workers.addEventListener("controllerchange", () => {
    const previous = controller;
    controller = workers.controller;
    if (previous && controller && previous !== controller) window.location.reload();
  });
  window.addEventListener("load", () => {
    workers.register("/offline-worker.js", { updateViaCache: "none" }).then(registration => {
      const checkForUpdate = () => registration.update().catch(() => {
        /* An offline station continues using its installed version. */
      });
      if (controller) checkForUpdate();
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible") checkForUpdate();
      });
    }).catch((error) => {
      console.warn("Offline asset cache unavailable", error);
    });
  });
}
