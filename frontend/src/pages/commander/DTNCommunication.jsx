import { useState } from "react";
import {
  Radio,
  Search,
  Send,
  Wifi,
  WifiOff,
  Clock,
  ArrowUp,
  ArrowDown,
  MessageSquare,
  RefreshCw
} from "lucide-react";

const initialMessages = [
  {
    id: "MSG-001",
    title: "Critical Health Alert",
    recipient: "Earth Medical Officer",
    priority: "Critical",
    status: "Queued",
    time: "14:32",
    content: "A critical simulated health event requires review.",
    type: "Health Alert"
  },
  {
    id: "MSG-002",
    title: "Crew Health Summary",
    recipient: "Earth Medical Officer",
    priority: "High",
    status: "Sent",
    time: "13:15",
    content: "Periodic crew health summary for the current mission cycle.",
    type: "Health Report"
  },
  {
    id: "MSG-003",
    title: "Inventory Update",
    recipient: "Earth Medical Officer",
    priority: "Low",
    status: "Queued",
    time: "12:40",
    content: "Updated medical inventory information.",
    type: "Inventory"
  },
  {
    id: "MSG-004",
    title: "Anomaly Report",
    recipient: "Earth Medical Officer",
    priority: "High",
    status: "Sent",
    time: "11:05",
    content: "A simulated anomaly report is available for review.",
    type: "Anomaly"
  }
];

function DTNCommunication() {
  const [messages, setMessages] = useState(initialMessages);
  const [connection, setConnection] = useState("Connected");
  const [selected, setSelected] = useState(initialMessages[0]);
  const [filter, setFilter] = useState("All");
  const [search, setSearch] = useState("");

  const queuedCount = messages.filter((m) => m.status === "Queued").length;
  const sentCount = messages.filter((m) => m.status === "Sent").length;

  const filteredMessages = messages
    .filter((message) => {
      const matchesSearch =
        message.title.toLowerCase().includes(search.toLowerCase()) ||
        message.id.toLowerCase().includes(search.toLowerCase());

      const matchesFilter =
        filter === "All" || message.priority === filter;

      return matchesSearch && matchesFilter;
    })
    .sort((a, b) => {
      const order = { Critical: 0, High: 1, Low: 2 };
      return order[a.priority] - order[b.priority];
    });

  const sendQueuedMessages = () => {
    if (connection !== "Connected") return;

    setMessages((current) =>
      current.map((message) =>
        message.status === "Queued"
          ? { ...message, status: "Sent" }
          : message
      )
    );

    setSelected((current) =>
      current.status === "Queued"
        ? { ...current, status: "Sent" }
        : current
    );
  };

  const toggleConnection = () => {
    setConnection((current) =>
      current === "Connected" ? "Disconnected" : "Connected"
    );
  };

  const connectionIcon =
    connection === "Connected" ? (
      <Wifi size={18} />
    ) : (
      <WifiOff size={18} />
    );

  return (
    <div className="commander-page">
     
      <section className="dtn-connection-panel">
        <div className="dtn-connection-main">
          <div className={`dtn-connection-icon dtn-${connection.toLowerCase()}`}>
            {connectionIcon}
          </div>
          <div>
            <span>Communication Status</span>
            <strong>{connection}</strong>
            <small>
              {connection === "Connected"
                ? "The communication link is available."
                : "Messages remain stored in the local queue."}
            </small>
          </div>
        </div>

        <button className="dtn-connection-button" onClick={toggleConnection}>
          <RefreshCw size={15} />
          Simulate {connection === "Connected" ? "Disconnection" : "Reconnection"}
        </button>
      </section>

      <div className="dtn-stats">
        <div className="dtn-stat-card">
          <MessageSquare size={20} />
          <span>Total Messages</span>
          <strong>{messages.length}</strong>
        </div>
        <div className="dtn-stat-card">
          <Clock size={20} />
          <span>Queued</span>
          <strong>{queuedCount}</strong>
        </div>
        <div className="dtn-stat-card">
          <Send size={20} />
          <span>Sent</span>
          <strong>{sentCount}</strong>
        </div>
      </div>

      <div className="dtn-layout">
        <section className="dashboard-panel dtn-list-panel">
          <div className="panel-heading">
            <div>
              <h2>Message Queue</h2>
              <p>Critical messages are displayed first.</p>
            </div>
          </div>

          <div className="dtn-toolbar">
            <div className="risk-search">
              <Search size={17} />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search messages..."
              />
            </div>

            <select
              className="risk-select"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            >
              <option value="All">All priorities</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Low">Low</option>
            </select>
          </div>

          <div className="dtn-message-list">
            {filteredMessages.map((message) => (
              <button
                key={message.id}
                className={`dtn-message-row ${
                  selected.id === message.id ? "selected" : ""
                }`}
                onClick={() => setSelected(message)}
              >
                <div className="dtn-message-icon">
                  <MessageSquare size={18} />
                </div>

                <div className="dtn-message-info">
                  <strong>{message.title}</strong>
                  <span>{message.id} · {message.time}</span>
                  <small>{message.type}</small>
                </div>

                <div className="dtn-message-tags">
                  <span className={`risk-level risk-${message.priority.toLowerCase()}`}>
                    {message.priority}
                  </span>
                  <span className={`dtn-message-status dtn-status-${message.status.toLowerCase()}`}>
                    {message.status}
                  </span>
                </div>
              </button>
            ))}

            {filteredMessages.length === 0 && (
              <div className="risk-empty">No messages found.</div>
            )}
          </div>
        </section>

        <section className="dashboard-panel dtn-detail-panel">
          <div className="panel-heading">
            <div>
              <span className="panel-kicker">MESSAGE DETAILS</span>
              <h2>{selected.title}</h2>
              <p>{selected.id}</p>
            </div>
            <span className={`risk-level risk-${selected.priority.toLowerCase()}`}>
              {selected.priority}
            </span>
          </div>

          <div className="dtn-detail-field">
            <span>Recipient</span>
            <strong>{selected.recipient}</strong>
          </div>

          <div className="dtn-detail-field">
            <span>Message Type</span>
            <strong>{selected.type}</strong>
          </div>

          <div className="dtn-detail-field">
            <span>Created At</span>
            <strong>{selected.time}</strong>
          </div>

          <div className="dtn-detail-field">
            <span>Delivery Status</span>
            <strong>{selected.status}</strong>
          </div>

          <div className="dtn-message-content">
            <h3>Message Content</h3>
            <p>{selected.content}</p>
          </div>

          <button
            className="risk-review-button"
            onClick={sendQueuedMessages}
            disabled={connection !== "Connected" || queuedCount === 0}
          >
            <Send size={16} />
            Send Queued Messages ({queuedCount})
          </button>

          {connection !== "Connected" && (
            <p className="dtn-warning">
              Reconnect the communication link before sending queued messages.
            </p>
          )}
        </section>
      </div>

      
    </div>
  );
}

export default DTNCommunication;