import { useEffect, useRef, useState } from "react";
import "../styles/cosmic-background.css";

export default function CosmicBackground() {
  const backdrop = useRef(null);
  const [ripple, setRipple] = useState(null);

  useEffect(() => {
    const layer = backdrop.current;
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    let frame = 0;
    let x = 0;
    let y = 0;
    let sequence = 0;

    function move(event) {
      if (reducedMotion.matches || event.pointerType === "touch") return;
      x = (event.clientX / window.innerWidth - 0.5) * 24;
      y = (event.clientY / window.innerHeight - 0.5) * 24;
      if (frame) return;
      frame = requestAnimationFrame(() => {
        layer.style.setProperty("--cosmic-x", x + "px");
        layer.style.setProperty("--cosmic-y", y + "px");
        frame = 0;
      });
    }

    function pulse(event) {
      if (reducedMotion.matches || !event.isPrimary || event.button !== 0) return;
      if (event.target.closest("button, a, input, select, textarea, label, .masthead, .nav, .panel")) return;
      setRipple({ id: ++sequence, x: event.clientX, y: event.clientY });
    }

    function motionChanged() {
      if (reducedMotion.matches) setRipple(null);
    }
    reducedMotion.addEventListener("change", motionChanged);
    window.addEventListener("pointermove", move, { passive: true });
    window.addEventListener("pointerdown", pulse, { passive: true });
    return () => {
      cancelAnimationFrame(frame);
      reducedMotion.removeEventListener("change", motionChanged);
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerdown", pulse);
    };
  }, []);

  return (
    <div className="cosmic-background-effects" aria-hidden="true" ref={backdrop}>
      <div className="cosmic-nebula" />
      <div className="cosmic-stars cosmic-stars-back" />
      <div className="cosmic-stars cosmic-stars-middle" />
      <div className="cosmic-stars cosmic-stars-front" />
      {ripple && (
        <div key={ripple.id} className="cosmic-click-ripple"
          style={{ left: ripple.x, top: ripple.y }} onAnimationEnd={() => setRipple(null)} />
      )}
    </div>
  );
}
