import { useMemo, useState } from "react";
import {
  Radio,
  Wifi,
  WifiOff,
  Clock,
  Database,
  ArrowDownToLine,
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  Send,
  ArrowUpFromLine
} from "lucide-react";

const initialPackets = [
  {
    id: "PKT-104",
    title: "Critical health alert",
    sender: "Alex Morgan",
    type: "Emergency",
    priority: "Critical",
    time: "07:48 UTC",
    status: "Pending"
  },
  {
    id: "PKT-103",
    title: "Elevated heart rate report",
    sender: "Sarah Chen",
    type: "Health report",
    priority: "High",
    time: "08:12 UTC",
    status: "Pending"
  },
  {
    id: "PKT-102",
    title: "Daily crew health summary",
    sender: "All crew",
    type: "Daily report",
    priority: "Low",
    time: "06:30 UTC",
    status: "Delivered"
  },
  {
    id: "PKT-101",
    title: "Temperature variation",
    sender: "James Wilson",
    type: "Health report",
    priority: "Medium",
    time: "06:55 UTC",
    status: "Pending"
  }
];

const priorityOrder = {
  Critical: 1,
  High: 2,
  Medium: 3,
  Low: 4
};

function PacketMonitoring() {
  const [packets, setPackets] = useState(initialPackets);
  const [connection, setConnection] = useState("Connected");
  const [filter, setFilter] = useState("All");
  const [selectedPacket, setSelectedPacket] = useState(initialPackets[0]);

  const pendingCount = packets.filter(
    (packet) => packet.status === "Pending"
  ).length;

  const deliveredCount = packets.filter(
    (packet) => packet.status === "Delivered"
  ).length;

  const sortedPackets = useMemo(() => {
    return packets
      .filter((packet) =>
        filter === "All" || packet.status === filter
      )
      .sort(
        (a, b) =>
          priorityOrder[a.priority] - priorityOrder[b.priority]
      );
  }, [packets, filter]);

  const toggleConnection = () => {
    setConnection((previous) =>
      previous === "Connected" ? "Disconnected" : "Connected"
    );
  };

  const transmitPackets = () => {
    if (connection !== "Connected" || pendingCount === 0) return;

    setPackets((previous) =>
      previous.map((packet) =>
        packet.status === "Pending"
          ? { ...packet, status: "Delivered" }
          : packet
      )
    );

    setSelectedPacket((previous) =>
      previous?.status === "Pending"
        ? { ...previous, status: "Delivered" }
        : previous
    );
  };

  return (
    <div className="earth-page">
      <div className="earth-page-heading">
        <div>
          <span className="earth-eyebrow">DELAY-TOLERANT NETWORK</span>
          <h1>Packet Monitoring</h1>
          <p>Track incoming data packets and monitor their delivery status.</p>
        </div>

        <button
          className={`earth-connection-button ${
            connection === "Connected" ? "connected" : "disconnected"
          }`}
          onClick={toggleConnection}
        >
          {connection === "Connected" ? (
            <Wifi size={17} />
          ) : (
            <WifiOff size={17} />
          )}
          {connection}
        </button>
      </div>

      <div className="earth-connection-panel">
        <div className={`earth-connection-icon ${connection.toLowerCase()}`}>
          {connection === "Connected" ? (
            <Radio size={25} />
          ) : (
            <WifiOff size={25} />
          )}
        </div>

        <div className="earth-connection-text">
          <strong>
            {connection === "Connected"
              ? "Communication link available"
              : "Communication link disconnected"}
          </strong>

          <span>
            {connection === "Connected"
              ? "The link is available for packet transmission."
              : "Pending packets remain stored until the connection is restored."}
          </span>
        </div>

        <div className={`earth-connection-indicator ${connection.toLowerCase()}`}>
          <span className="connection-dot"></span>
          {connection}
        </div>
      </div>

      <div className="earth-stats-grid">
        <div className="earth-stat-card">
          <div className="earth-stat-icon purple">
            <Database size={21} />
          </div>
          <div>
            <span>Total packets</span>
            <h2>{packets.length}</h2>
            <small>Stored packets</small>
          </div>
        </div>

        <div className="earth-stat-card">
          <div className="earth-stat-icon yellow">
            <Clock size={21} />
          </div>
          <div>
            <span>Pending packets</span>
            <h2>{pendingCount}</h2>
            <small>Waiting for transmission</small>
          </div>
        </div>

        <div className="earth-stat-card">
          <div className="earth-stat-icon green">
            <CheckCircle2 size={21} />
          </div>
          <div>
            <span>Delivered packets</span>
            <h2>{deliveredCount}</h2>
            <small>Successfully received</small>
          </div>
        </div>

        <div className="earth-stat-card">
          <div className="earth-stat-icon blue">
            <ArrowDownToLine size={21} />
          </div>
          <div>
            <span>Queue capacity</span>
            <h2>{packets.length} / 50</h2>
            <small>Illustrative storage usage</small>
          </div>
        </div>
      </div>

      <div className="earth-dtn-layout">
        <section className="earth-panel earth-queue-panel">
          <div className="earth-panel-heading">
            <div>
              <h3>Incoming packet queue</h3>
              <p>Packets are displayed according to priority.</p>
            </div>

            <span className="earth-count">
              {sortedPackets.length} packets
            </span>
          </div>

          <div className="earth-queue-toolbar">
            <select
              className="earth-select"
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
            >
              <option value="All">All packets</option>
              <option value="Pending">Pending</option>
              <option value="Delivered">Delivered</option>
            </select>

            <button
              className="earth-transmit-button"
              onClick={transmitPackets}
              disabled={connection !== "Connected" || pendingCount === 0}
            >
              <RefreshCw size={16} />
              Transmit pending
            </button>
          </div>

          <div className="earth-queue-list">
            {sortedPackets.map((packet, index) => (
              <button
                key={packet.id}
                className={`earth-queue-item ${
                  selectedPacket?.id === packet.id ? "selected" : ""
                }`}
                onClick={() => setSelectedPacket(packet)}
              >
                <div className="earth-queue-number">
                  {String(index + 1).padStart(2, "0")}
                </div>

                <div className="earth-queue-info">
                  <strong>{packet.title}</strong>
                  <span>{packet.id} · {packet.sender}</span>
                  <small>
                    <Clock size={12} />
                    {packet.time}
                  </small>
                </div>

                <div className="earth-queue-badges">
                  <span className={`earth-priority ${packet.priority.toLowerCase()}`}>
                    {packet.priority}
                  </span>

                  <span className={`earth-message-status ${packet.status.toLowerCase()}`}>
                    {packet.status}
                  </span>
                </div>
              </button>
            ))}

            {sortedPackets.length === 0 && (
              <div className="earth-empty-state">
                No packets in this category.
              </div>
            )}
          </div>
        </section>

        <section className="earth-panel earth-message-detail">
          <div className="earth-panel-heading">
            <div>
              <span className="earth-eyebrow">PACKET INSPECTOR</span>
              <h3>Packet details</h3>
            </div>
            <ArrowDownToLine size={20} color="var(--purple-light)" />
          </div>

          {selectedPacket ? (
            <>
              <div className="earth-message-title">
                <div className="earth-message-icon">
                  <Send size={20} />
                </div>

                <div>
                  <h2>{selectedPacket.title}</h2>
                  <span>{selectedPacket.id}</span>
                </div>
              </div>

              <div className="earth-detail-information">
                <div>
                  <span>Priority</span>
                  <strong>
                    <span className={`earth-priority ${selectedPacket.priority.toLowerCase()}`}>
                      {selectedPacket.priority}
                    </span>
                  </strong>
                </div>

                <div>
                  <span>Packet type</span>
                  <strong>{selectedPacket.type}</strong>
                </div>

                <div>
                  <span>Sender</span>
                  <strong>{selectedPacket.sender}</strong>
                </div>

                <div>
                  <span>Timestamp</span>
                  <strong>{selectedPacket.time}</strong>
                </div>

                <div>
                  <span>Delivery status</span>
                  <strong>{selectedPacket.status}</strong>
                </div>
              </div>

              <div className="earth-priority-explanation">
                <div className="earth-summary-title">
                  <ArrowUpFromLine size={17} />
                  <strong>Transmission information</strong>
                </div>

                <p>
                  {selectedPacket.status === "Delivered"
                    ? "This packet has been marked as delivered in this interface demonstration."
                    : connection === "Connected"
                    ? "This packet is waiting in the queue and can be transmitted."
                    : "This packet is stored locally while the communication link is disconnected."}
                </p>
              </div>

              {connection !== "Connected" &&
                selectedPacket.status === "Pending" && (
                  <div className="earth-alert-note">
                    <AlertTriangle size={17} />
                    <p>
                      Transmission is unavailable while the link is disconnected.
                    </p>
                  </div>
                )}
            </>
          ) : (
            <div className="earth-empty-state">
              Select a packet to inspect it.
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

export default PacketMonitoring;