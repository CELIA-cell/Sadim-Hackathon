import { useState } from "react";
import {
  Package,
  Search,
  Plus,
  Minus,
  AlertTriangle,
  CheckCircle2,
  Boxes
} from "lucide-react";

const initialItems = [
  { id: "MED-001", name: "First Aid Kit", category: "Emergency", quantity: 8, minimum: 3, location: "Medical Bay", expiry: "2027-08-12" },
  { id: "MED-002", name: "Oxygen Supply", category: "Respiratory", quantity: 12, minimum: 5, location: "Storage A", expiry: "2027-11-20" },
  { id: "MED-003", name: "Bandage Pack", category: "Wound Care", quantity: 2, minimum: 5, location: "Medical Bay", expiry: "2028-02-15" },
  { id: "MED-004", name: "Diagnostic Sensor", category: "Equipment", quantity: 6, minimum: 2, location: "Storage B", expiry: "2028-06-30" },
  { id: "MED-005", name: "Medical Gloves", category: "Protection", quantity: 1, minimum: 4, location: "Storage A", expiry: "2027-04-10" },
  { id: "MED-006", name: "Emergency Blanket", category: "Emergency", quantity: 10, minimum: 3, location: "Medical Bay", expiry: "2029-01-05" }
];

function MedicalInventory() {
  const [items, setItems] = useState(initialItems);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");

  const updateQuantity = (id, amount) => {
    setItems((current) =>
      current.map((item) =>
        item.id === id
          ? { ...item, quantity: Math.max(0, item.quantity + amount) }
          : item
      )
    );
  };

  const filteredItems = items.filter((item) => {
    const matchesSearch =
      item.name.toLowerCase().includes(search.toLowerCase()) ||
      item.id.toLowerCase().includes(search.toLowerCase());

    const status =
      item.quantity === 0
        ? "Out of Stock"
        : item.quantity <= item.minimum
          ? "Low Stock"
          : "Available";

    return (
      matchesSearch &&
      (filter === "All" || status === filter)
    );
  });

  const lowStock = items.filter(
    (item) => item.quantity > 0 && item.quantity <= item.minimum
  ).length;

  const outOfStock = items.filter((item) => item.quantity === 0).length;

  return (
    <div className="commander-page">
     

      <div className="inventory-stats">
        <div className="inventory-stat-card">
          <Boxes size={20} />
          <span>Total Items</span>
          <strong>{items.length}</strong>
        </div>
        <div className="inventory-stat-card">
          <CheckCircle2 size={20} />
          <span>Available</span>
          <strong>{items.filter((i) => i.quantity > i.minimum).length}</strong>
        </div>
        <div className="inventory-stat-card">
          <AlertTriangle size={20} />
          <span>Low Stock</span>
          <strong>{lowStock}</strong>
        </div>
        <div className="inventory-stat-card">
          <Package size={20} />
          <span>Out of Stock</span>
          <strong>{outOfStock}</strong>
        </div>
      </div>

      <section className="dashboard-panel inventory-panel">
        <div className="panel-heading">
          <div>
            <h2>Supply Inventory</h2>
            <p>Update quantities and monitor stock levels.</p>
          </div>
        </div>

        <div className="inventory-toolbar">
          <div className="risk-search">
            <Search size={17} />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by item or ID..."
            />
          </div>

          <select
            className="risk-select"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          >
            <option value="All">All items</option>
            <option value="Available">Available</option>
            <option value="Low Stock">Low stock</option>
            <option value="Out of Stock">Out of stock</option>
          </select>
        </div>

        <div className="inventory-table-wrap">
          <table className="inventory-table">
            <thead>
              <tr>
                <th>Item</th>
                <th>Category</th>
                <th>Quantity</th>
                <th>Location</th>
                <th>Expiry Date</th>
                <th>Status</th>
                <th>Update</th>
              </tr>
            </thead>
            <tbody>
              {filteredItems.map((item) => {
                const status =
                  item.quantity === 0
                    ? "Out of Stock"
                    : item.quantity <= item.minimum
                      ? "Low Stock"
                      : "Available";

                return (
                  <tr key={item.id}>
                    <td>
                      <div className="inventory-item-name">
                        <strong>{item.name}</strong>
                        <span>{item.id}</span>
                      </div>
                    </td>
                    <td>{item.category}</td>
                    <td>
                      <strong>{item.quantity}</strong>
                      <span className="inventory-minimum">
                        {" "} / min. {item.minimum}
                      </span>
                    </td>
                    <td>{item.location}</td>
                    <td>{item.expiry}</td>
                    <td>
                      <span className={`inventory-status inventory-${status.toLowerCase().replaceAll(" ", "-")}`}>
                        {status}
                      </span>
                    </td>
                    <td>
                      <div className="inventory-quantity-controls">
                        <button
                          onClick={() => updateQuantity(item.id, -1)}
                          disabled={item.quantity === 0}
                          aria-label={`Decrease ${item.name} quantity`}
                        >
                          <Minus size={14} />
                        </button>
                        <button
                          onClick={() => updateQuantity(item.id, 1)}
                          aria-label={`Increase ${item.name} quantity`}
                        >
                          <Plus size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>

          {filteredItems.length === 0 && (
            <div className="risk-empty">No inventory items found.</div>
          )}
        </div>
      </section>

     
    </div>
  );
}

export default MedicalInventory;