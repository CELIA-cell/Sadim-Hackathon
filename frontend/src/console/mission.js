export const roster = [
  {
    id: "01",
    name: "Alex Morgan",
    role: "Mission commander",
    hr: 72,
    spo: 98,
    temp: 36.7,
    bp: "120/80",
    resp: 16,
    hrv: 55,
    sleep: 7.4,
    dose: 0.38,
    exercise: 52,
    base: 71,
    baseHrv: 56,
    baseSleep: 7.5,
    status: "Nominal",
  },
  {
    id: "02",
    name: "Sarah Chen",
    role: "Flight engineer",
    hr: 68,
    spo: 99,
    temp: 36.5,
    bp: "118/78",
    resp: 15,
    hrv: 62,
    sleep: 7.6,
    dose: 0.36,
    exercise: 48,
    base: 68,
    baseHrv: 61,
    baseSleep: 7.5,
    status: "Nominal",
  },
  {
    id: "03",
    name: "James Wilson",
    role: "Medical officer",
    hr: 96,
    spo: 96,
    temp: 37.2,
    bp: "130/85",
    resp: 19,
    hrv: 34,
    sleep: 5.3,
    dose: 0.41,
    exercise: 36,
    base: 76,
    baseHrv: 52,
    baseSleep: 7.2,
    status: "Advisory",
  },
  {
    id: "04",
    name: "Maya Patel",
    role: "Mission specialist",
    hr: 74,
    spo: 98,
    temp: 36.6,
    bp: "122/79",
    resp: 16,
    hrv: 54,
    sleep: 7.2,
    dose: 0.39,
    exercise: 55,
    base: 73,
    baseHrv: 55,
    baseSleep: 7.3,
    status: "Nominal",
  },
];

export const supplies = [
  { name: "Diagnostic sensors", unit: "sensors", bay: "B-02", min: 2 },
  { name: "First aid kits", unit: "kits", bay: "B-01", min: 3 },
  { name: "Bandage packs", unit: "packs", bay: "B-01", min: 5 },
  { name: "Oxygen reserves", unit: "units", bay: "A-01", min: 5 },
  { name: "Medical gloves", unit: "pairs", bay: "A-02", min: 4 },
  { name: "Emergency blankets", unit: "blankets", bay: "B-03", min: 3 },
];

export const protocols = [
  {
    name: "Repeat biometric survey",
    resource: 0,
    description: "Allocate one diagnostic sensor for a follow-up crew scan.",
  },
  {
    name: "Work / rest review",
    resource: null,
    description:
      "Flag the crew schedule for an onboard review of accumulated sleep debt.",
  },
];

export const linkProfiles = {
  mars: { name: "Mars cruise", delay: 22, label: "22 min", roundTrip: "44 min" },
  leo: { name: "Low Earth orbit", delay: 2 / 60, label: "2 s", roundTrip: "4 s" },
};

export const biomarkers = [
  { field: "hr", name: "Resting pulse", base: "base", unit: "bpm", amplitude: 2 },
  { field: "hrv", name: "Pulse variability", base: "baseHrv", unit: "ms", amplitude: 3 },
  { field: "sleep", name: "Sleep duration", base: "baseSleep", unit: "h", amplitude: 0.3 },
];

// A repeatable two-week training fixture, followed by the current reading.
// The last three samples show the onset of drift for a flagged subject.
export function markerHistory(member, marker) {
  const baseline = member[marker.base];
  const original = roster.find(c => c.id === member.id) ?? member;
  const shape = [-0.6, 0.4, -1, 0.7, 0.5, -0.4, 0.8, -0.8, 1, -0.7, 0.6, -0.5];
  const digits = marker.field === "sleep" ? 1 : 0;
  const numericId = Number(member.id);
  const phase = (Number.isSafeInteger(numericId) ? Math.abs(numericId) % shape.length : 0) + biomarkers.indexOf(marker) * 3;
  const samples = shape.map((_, i) => {
    const fluctuation = shape[(i + phase) % shape.length];
    return Number((baseline + fluctuation * marker.amplitude).toFixed(digits));
  });
  for (const fraction of [0.4, 0.7]) {
    samples.push(Number((baseline + (original[marker.field] - baseline) * fraction).toFixed(digits)));
  }
  return [...samples, member[marker.field]];
}

function crewSnapshot(c) {
  return { id: c.id, hr: c.hr, hrv: c.hrv, sleep: c.sleep, status: c.status };
}

const driftFields = ["hr", "hrv", "sleep"];

export function sensorAlerts(alerts, crewId) {
  const levels = new Map();
  for (const alert of alerts) {
    if (alert.crew !== crewId || alert.reviewed) continue;
    // Earlier local saves recorded these two drift detections without their fields.
    const legacyDrift = ["Multivariate drift", "Combined physiological drift"].includes(alert.title);
    for (const field of alert.fields ?? (legacyDrift ? driftFields : [])) {
      if (!levels.has(field) || alert.status === "Critical") levels.set(field, alert.status);
    }
  }
  return levels;
}

export function initialMission() {
  return {
    crew: roster,
    stock: [6, 8, 2, 12, 1, 10],
    selected: "01",
    online: true,
    profile: "mars",
    minute: 14 * 60 + 32,
    alerts: [
      {
        id: 1,
        crew: "03",
        status: "Advisory",
        title: "Multivariate drift",
        fields: driftFields,
        reviewed: false,
        time: "14:28",
      },
    ],
    packets: [
      {
        id: 104,
        title: "Crew drift advisory",
        level: "Advisory",
        state: "Queued",
        crew: "03",
        sampled: 14 * 60 + 28,
        readings: [crewSnapshot(roster[2])],
      },
      { id: 103, title: "Cabin telemetry", level: "Routine", state: "Queued" },
      {
        id: 102,
        title: "Crew health summary",
        level: "Routine",
        state: "Queued",
        sampled: 14 * 60 + 24,
        readings: roster.map(crewSnapshot),
      },
      {
        id: 101,
        title: "Baseline drift report",
        level: "Advisory",
        state: "Acknowledged",
        crew: "03",
        sampled: 13 * 60 + 57,
        readings: [crewSnapshot(roster[2])],
        arrived: 14 * 60 + 19,
      },
    ],
    events: [
      {
        time: "14:28",
        title: "Multivariate drift detected",
        detail: "AST-003 / J. Wilson",
        type: "Advisory",
      },
      {
        time: "14:24",
        title: "Baseline profiles synchronized",
        detail: "All crew",
        type: "System",
      },
      {
        time: "14:19",
        title: "Downlink receipt confirmed",
        detail: "PKT-101 / Earth relay",
        type: "DTN",
      },
    ],
    actions: {},
    earthReviewed: [],
    scenarios: [],
  };
}

export function stamp(minute, seconds = false) {
  const ticks = Math.round(minute * 60);
  const parts = [Math.floor(ticks / 3600) % 24, Math.floor(ticks / 60) % 60];
  if (seconds) parts.push(ticks % 60);
  return parts
    .map((n) => String(n).padStart(2, "0"))
    .join(":");
}

export function orderedPackets(packets) {
  const rank = { Critical: 0, Advisory: 1, Routine: 2 };
  const stage = { Queued: 0, "In flight": 1, Received: 2, Acknowledged: 3 };
  return [...packets].sort(
    (a, b) => stage[a.state] - stage[b.state] || rank[a.level] - rank[b.level] || a.id - b.id,
  );
}

function log(s, title, detail, type = "System") {
  return {
    ...s,
    events: [{ time: stamp(s.minute), title, detail, type }, ...s.events].slice(
      0,
      80,
    ),
  };
}

export function reduceMission(s, a) {
  switch (a.type) {
    case "select":
      return s.crew.some(c => c.id === a.id) ? { ...s, selected: a.id } : s;
    case "cycleCrew": {
      if (s.crew.length < 2) return s;
      const current = s.crew.findIndex(c => c.id === s.selected);
      const next = (current + a.step + s.crew.length) % s.crew.length;
      return { ...s, selected: s.crew[next].id };
    }
    case "profile":
      return linkProfiles[a.profile] ? { ...s, profile: a.profile } : s;
    case "link":
      return log(
        { ...s, online: !s.online },
        s.online ? "Earth link interrupted" : "Earth link restored",
        "Deep-space relay",
        "DTN",
      );
    case "stock":
      return {
        ...s,
        stock: s.stock.map((n, i) =>
          i === a.index ? Math.max(0, n + a.delta) : n,
        ),
      };
    case "review":
      return log(
        {
          ...s,
          alerts: s.alerts.map((x) =>
            x.id === a.id ? { ...x, reviewed: true } : x,
          ),
        },
        "Health alert reviewed",
        "Onboard medical log",
      );
    case "earthReview":
      return { ...s, earthReviewed: [...new Set([...s.earthReviewed, a.id])] };
    case "protocol": {
      const p = protocols[a.index];
      const key = (a.crew || s.selected) + "/" + a.index;
      if (s.actions[key] === "Completed") return s;
      if (s.actions[key] === "In progress")
        return log(
          { ...s, actions: { ...s.actions, [key]: "Completed" } },
          "Protocol completed",
          p.name,
        );
      if (p.resource !== null && s.stock[p.resource] < 1) return s;
      return log(
        {
          ...s,
          stock: s.stock.map((n, i) => (i === p.resource ? n - 1 : n)),
          actions: { ...s.actions, [key]: "In progress" },
        },
        "Protocol started",
        p.name,
      );
    }
    case "advance": {
      const profile = linkProfiles[s.profile || "mars"];
      const minute = Math.round((s.minute + profile.delay) * 60) / 60;
      const next =
        s.online && orderedPackets(s.packets).find((p) => p.state === "Queued");
      const packets = s.packets.map((p) => {
        if (p.id === next?.id) {
          return { ...p, state: "In flight", sent: minute, delay: profile.delay };
        }
        const arrival = Math.round((p.sent + (p.delay ?? 22)) * 60) / 60;
        let packet = p;
        if (p.state === "In flight" && minute >= arrival)
          packet = { ...p, state: "Received", arrived: arrival };
        if (packet.state !== "Received") return packet;
        if (packet.ackDue == null && s.online) {
          const released = p.state === "In flight" ? arrival : s.minute;
          packet = { ...packet, ackDue: Math.round((released + profile.delay) * 60) / 60 };
        }
        if (packet.ackDue != null && minute >= packet.ackDue)
          return { ...packet, state: "Acknowledged" };
        return packet;
      });
      return log(
        { ...s, minute, packets },
        next ? "Packet transmitted" : "Relay clock advanced",
        next ? "PKT-" + next.id : "+" + profile.label,
        "DTN",
      );
    }
    case "scenario": {
      if (s.scenarios.includes(a.scenario)) return s;
      const state = { ...s, scenarios: [...s.scenarios, a.scenario] };
      if (a.scenario === "shortage")
        return log(
          { ...state, stock: state.stock.map((n, i) => (i === 0 ? 0 : n)) },
          "Diagnostic sensors depleted",
          "Supply injection",
          "Advisory",
        );
      if (a.scenario === "blackout")
        return log(
          { ...state, online: false },
          "Solar conjunction blackout",
          "Earth relay / 0 kbps",
          "DTN",
        );
      const id = Math.max(...s.packets.map((p) => p.id)) + 1;
      const member = s.crew.find((c) => c.id === (a.crew || s.selected));
      const affected = {
        ...member, status: "Critical", hr: member.base + 32,
        hrv: member.baseHrv - 23, sleep: 4.1,
      };
      return log(
        {
          ...state,
          online: false,
          crew: s.crew.map((c) => c.id === member.id ? affected : c),
          alerts: [
            {
              id,
              crew: member.id,
              status: "Critical",
              title: "Combined physiological drift",
              fields: driftFields,
              reviewed: false,
              time: stamp(s.minute),
            },
            ...s.alerts,
          ],
          packets: [
            ...s.packets,
            {
              id,
              title: "Critical drift alert",
              level: "Critical",
              state: "Queued",
              crew: member.id,
              sampled: s.minute,
              readings: [crewSnapshot(affected)],
            },
          ],
        },
        "Critical drift during blackout",
        member.name,
        "Critical",
      );
    }
    case "reset":
      return initialMission();
    default:
      return s;
  }
}
