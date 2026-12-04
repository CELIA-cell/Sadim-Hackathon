import { useEffect, useState } from "react";

// Compare successive observations at this station. A restored mission or a
// newly opened screen is a baseline, not a fresh arrival.
export function useMissionCue(mission, detect) {
  const [observation, setObservation] = useState({ mission, cue: null });
  if (mission !== observation.mission) {
    const previous = observation.mission;
    const reset = mission.minute < previous.minute || mission.scenarios.length < previous.scenarios.length;
    const change = detect(previous, mission);
    const cue = reset ? null : change === undefined ? observation.cue : change;
    setObservation({ mission, cue });
  }
  const cue = observation.cue;
  useEffect(() => {
    if (!cue) return;
    const timer = window.setTimeout(() => {
      setObservation(current => current.cue === cue ? { ...current, cue: null } : current);
    }, 3600);
    return () => window.clearTimeout(timer);
  }, [cue]);
  return cue;
}

export const isDelivered = packet => packet.state === "Received" || packet.state === "Acknowledged";

export function relayChanges(before, after) {
  const changes = { sent: [], received: [], returning: [], confirmed: [] };
  for (const packet of after.packets) {
    const previous = before.packets.find(p => p.id === packet.id);
    if (!previous) continue;
    if (previous.state === "Queued" && packet.state === "In flight") changes.sent.push(packet.id);
    if (!isDelivered(previous) && isDelivered(packet)) changes.received.push(packet.id);
    if (previous.ackDue == null && packet.ackDue != null) changes.returning.push(packet.id);
    if (previous.state !== "Acknowledged" && packet.state === "Acknowledged") changes.confirmed.push(packet.id);
  }
  if (Object.values(changes).some(ids => ids.length)) return { ...changes, minute: after.minute };
  if (before.online !== after.online) return null;
}
