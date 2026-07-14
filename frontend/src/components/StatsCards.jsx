import { useEffect, useState } from "react";
import { dashboardApi } from "../services/api";

function StatCard({ label, value, sub, accent, valueSize  = 32 }) {
  return (
    <div style={{
      background: "#1a1a2e",
      border: `1px solid ${accent}33`,
      borderRadius: 12,
      padding: "24px 28px",
      display: "flex",
      flexDirection: "column",
      gap: 6,
      minWidth: 400,
      flex: 1,
    }}>
      <span style={{ fontSize: 12, color: "#8888aa", letterSpacing: "0.08em", textTransform: "uppercase" }}>
        {label}
      </span>
      <span style={{ fontSize: valueSize, fontWeight: 700, color: accent, fontVariantNumeric: "tabular-nums", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap"}}>
        {value ?? "—"}
      </span>
      {sub && <span style={{ fontSize: 12, color: "#6666aa" }}>{sub}</span>}
    </div>
  );
}

function HealthBadge({ status, score }) {
  const color = status === "excellent" ? "#22d3a5"
    : status === "good" ? "#60a5fa"
    : status === "warning" ? "#fbbf24"
    : "#f87171";
  return (
    <div style={{
      background: "#1a1a2e",
      border: `1px solid ${color}33`,
      borderRadius: 12,
      padding: "24px 28px",
      display: "flex",
      flexDirection: "column",
      gap: 6,
      flex: 1,
      minWidth: 160,
    }}>
      <span style={{ fontSize: 12, color: "#8888aa", letterSpacing: "0.08em", textTransform: "uppercase" }}>
        Inventory Health
      </span>
      <span style={{ fontSize: 32, fontWeight: 700, color, fontVariantNumeric: "tabular-nums" }}>
        {score !== undefined ? `${Math.round(score)}` : "—"}
        <span style={{ fontSize: 16, fontWeight: 400, color: "#8888aa" }}>&nbsp;/ 100</span>
      </span>
      <span style={{ fontSize: 12, color, textTransform: "capitalize" }}>{status ?? "unknown"}</span>
    </div>
  );
}

export default function StatsCards() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    dashboardApi.summary()
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  if (error) return <p style={{ color: "#f87171" }}>Failed to load stats: {error}</p>;
  if (!data) return <p style={{ color: "#8888aa" }}>Loading stats…</p>;

  const { stats, health } = data;

  return (
    <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
      <StatCard label="Total Products"    value={stats.total_products}   accent="#a78bfa" />
      <StatCard label="Total Units"       value={stats.total_units}      accent="#60a5fa" />
      <StatCard
        label="Inventory Value"
        value={`₹${stats.total_inventory_value?.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`}
        accent="#22d3a5"
        valueSize={20}
      />
      <StatCard label="Categories"        value={stats.categories_count} accent="#f472b6" />
      <StatCard label="Low Stock Items"   value={stats.low_stock_count}  accent="#fbbf24"
        sub={stats.low_stock_count > 0 ? "Needs attention" : "All good"}
      />
      <HealthBadge status={health?.status} score={health?.score} />
    </div>
  );
}