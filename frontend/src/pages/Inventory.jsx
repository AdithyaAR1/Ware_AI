import { useState, useEffect } from "react";
import ProductTable from "../components/ProductTable";
import { productsApi } from "../services/api";

function LowStockPanel() {
  const [threshold, setThreshold] = useState(10);
  const [items, setItems]         = useState([]);
  const [loading, setLoading]     = useState(false);

  const load = () => {
    setLoading(true);
    productsApi.lowStock(threshold)
      .then(setItems)
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, [threshold]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <label style={{ fontSize: 13, color: "#8888aa" }}>Threshold:</label>
        <input
          type="number" min={1} max={1000} value={threshold}
          onChange={(e) => setThreshold(Number(e.target.value))}
          style={{
            width: 80, background: "#1a1a2e", border: "1px solid #2a2a4a",
            borderRadius: 8, color: "#d0d0f0", padding: "6px 10px", fontSize: 14, outline: "none",
          }}
        />
        <span style={{ fontSize: 13, color: "#8888aa" }}>units</span>
      </div>

      {loading && <p style={{ color: "#8888aa" }}>Loading…</p>}
      {!loading && items.length === 0 && (
        <p style={{ color: "#22d3a5", fontSize: 14 }}>✓ No products below {threshold} units.</p>
      )}
      {!loading && items.length > 0 && (
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {items.map(p => {
            const color = p.quantity === 0 ? "#f87171" : "#fbbf24";
            return (
              <div key={p.id} style={{
                background: color + "11", border: `1px solid ${color}33`,
                borderRadius: 10, padding: "14px 18px",
                display: "flex", justifyContent: "space-between", alignItems: "center",
              }}>
                <div>
                  <div style={{ fontWeight: 600, color: "#d0d0f0", fontSize: 14 }}>{p.name}</div>
                  <div style={{ fontSize: 12, color: "#8888aa", marginTop: 2 }}>{p.category}</div>
                </div>
                <div style={{ textAlign: "right" }}>
                  <div style={{ fontSize: 22, fontWeight: 700, color, fontVariantNumeric: "tabular-nums" }}>
                    {p.quantity}
                  </div>
                  <div style={{ fontSize: 11, color: "#8888aa" }}>units left</div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default function Inventory() {
  const [tab, setTab] = useState("all"); // "all" | "low"

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
      <div>
        <h1 style={{ margin: "0 0 6px", color: "#d0d0f0", fontSize: 22, fontWeight: 700 }}>Inventory</h1>
        <p style={{ margin: 0, color: "#8888aa", fontSize: 14 }}>Manage products, stock, and pricing</p>
      </div>

      {/* Tabs */}
      <div style={{ display: "flex", gap: 4, borderBottom: "1px solid #2a2a4a", paddingBottom: 0 }}>
        {[
          { key: "all", label: "All Products" },
          { key: "low", label: "⚠ Low Stock" },
        ].map(t => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            style={{
              background: "none", border: "none", padding: "10px 18px",
              fontSize: 14, cursor: "pointer", fontWeight: tab === t.key ? 700 : 400,
              color: tab === t.key ? "#a78bfa" : "#8888aa",
              borderBottom: tab === t.key ? "2px solid #a78bfa" : "2px solid transparent",
              marginBottom: -1,
              transition: "color 0.15s",
            }}
          >{t.label}</button>
        ))}
      </div>

      {tab === "all" && <ProductTable />}
      {tab === "low" && <LowStockPanel />}
    </div>
  );
}