import { useEffect, useState } from "react";
import StatsCards from "../components/StatsCards";
import { dashboardApi } from "../services/api";

function CategoryRow({ cat }) {
  const barMax = 100;
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 12, padding: "10px 0", borderBottom: "1px solid #1e1e3a" }}>
      <span style={{ width: 140, fontSize: 13, color: "#d0d0f0", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
        {cat.category}
      </span>
      <span style={{ width: 48, fontSize: 12, color: "#8888aa", textAlign: "right" }}>
        {cat.product_count}
      </span>
      <div style={{ flex: 1, background: "#1a1a2e", borderRadius: 4, height: 8, overflow: "hidden" }}>
        <div style={{
          width: `${Math.min(100, (cat.total_quantity / 500) * 100)}%`,
          height: "100%", background: "#a78bfa", borderRadius: 4, transition: "width 0.6s ease",
        }} />
      </div>
      <span style={{ width: 80, fontSize: 12, color: "#22d3a5", textAlign: "right", fontVariantNumeric: "tabular-nums" }}>
        ₹{cat.total_value.toLocaleString("en-IN", { maximumFractionDigits: 0 })}
      </span>
    </div>
  );
}

function PriceRangeTable({ ranges }) {
  return (
    <div style={{ background: "#1a1a2e", borderRadius: 12, border: "1px solid #2a2a4a", overflow: "hidden" }}>
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            {["Range", "Products", "Units", "Total Value"].map(h => (
              <th key={h} style={{
                padding: "10px 16px", textAlign: "left", fontSize: 11,
                color: "#8888aa", letterSpacing: "0.08em", textTransform: "uppercase",
                borderBottom: "1px solid #2a2a4a",
              }}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {ranges.map(r => (
            <tr key={r.range_name}>
              <td style={{ padding: "10px 16px", fontSize: 13, color: "#d0d0f0" }}>{r.range_name}</td>
              <td style={{ padding: "10px 16px", fontSize: 13, color: "#a78bfa" }}>{r.product_count}</td>
              <td style={{ padding: "10px 16px", fontSize: 13, color: "#60a5fa" }}>{r.total_quantity}</td>
              <td style={{ padding: "10px 16px", fontSize: 13, color: "#22d3a5" }}>
                ₹{r.total_value.toLocaleString("en-IN", { maximumFractionDigits: 0 })}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function Dashboard() {
  const [cats, setCats]     = useState([]);
  const [ranges, setRanges] = useState([]);
  const [health, setHealth] = useState(null);
  const [loadErr, setErr]   = useState(null);

  useEffect(() => {
    Promise.all([
      dashboardApi.categories(),
      dashboardApi.priceRanges(),
      dashboardApi.health(),
    ])
      .then(([c, r, h]) => { setCats(c); setRanges(r); setHealth(h); })
      .catch((e) => setErr(e.message));
  }, []);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 28 }}>
      <div>
        <h1 style={{ margin: "0 0 6px", color: "#d0d0f0", fontSize: 22, fontWeight: 700 }}>Dashboard</h1>
        <p style={{ margin: 0, color: "#8888aa", fontSize: 14 }}>Live snapshot of your warehouse</p>
      </div>

      <StatsCards />

      {loadErr && <p style={{ color: "#f87171" }}>{loadErr}</p>}

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
        {/* Categories */}
        <div style={{ background: "#13132a", border: "1px solid #2a2a4a", borderRadius: 12, padding: 20 }}>
          <h3 style={{ margin: "0 0 16px", color: "#d0d0f0", fontSize: 15, fontWeight: 700 }}>By Category</h3>
          <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
            <span style={{ width: 140, fontSize: 11, color: "#6666aa", textTransform: "uppercase" }}>Name</span>
            <span style={{ width: 48,  fontSize: 11, color: "#6666aa", textTransform: "uppercase", textAlign: "right" }}>SKUs</span>
            <div style={{ flex: 1 }} />
            <span style={{ width: 80,  fontSize: 11, color: "#6666aa", textTransform: "uppercase", textAlign: "right" }}>Value</span>
          </div>
          {cats.length === 0 && <p style={{ color: "#8888aa", fontSize: 13 }}>No categories yet.</p>}
          {cats.map(c => <CategoryRow key={c.category} cat={c} />)}
        </div>

        {/* Health */}
        <div style={{ background: "#13132a", border: "1px solid #2a2a4a", borderRadius: 12, padding: 20 }}>
          <h3 style={{ margin: "0 0 16px", color: "#d0d0f0", fontSize: 15, fontWeight: 700 }}>Inventory Health</h3>
          {health ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
              <div style={{ display: "flex", gap: 16 }}>
                {[
                  { label: "Out of Stock", value: health.critical_items, color: "#f87171" },
                  { label: "Low Stock",    value: health.warning_items,  color: "#fbbf24" },
                  { label: "Healthy",      value: health.healthy_items,  color: "#22d3a5" },
                ].map(s => (
                  <div key={s.label} style={{
                    flex: 1, background: s.color + "11", border: `1px solid ${s.color}33`,
                    borderRadius: 10, padding: "12px 14px", textAlign: "center",
                  }}>
                    <div style={{ fontSize: 24, fontWeight: 700, color: s.color }}>{s.value}</div>
                    <div style={{ fontSize: 11, color: "#8888aa", marginTop: 2 }}>{s.label}</div>
                  </div>
                ))}
              </div>
              <div style={{ marginTop: 8 }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                  <span style={{ fontSize: 12, color: "#8888aa" }}>Health Score</span>
                  <span style={{ fontSize: 12, color: "#d0d0f0", fontWeight: 700 }}>
                    {Math.round(health.health_score)} / 100
                  </span>
                </div>
                <div style={{ background: "#1e1e3a", borderRadius: 6, height: 10, overflow: "hidden" }}>
                  <div style={{
                    width: `${health.health_score}%`, height: "100%", borderRadius: 6,
                    background: health.health_score >= 80 ? "#22d3a5" : health.health_score >= 60 ? "#60a5fa" : health.health_score >= 40 ? "#fbbf24" : "#f87171",
                    transition: "width 0.8s ease",
                  }} />
                </div>
              </div>
              <ul style={{ margin: 0, paddingLeft: 18, display: "flex", flexDirection: "column", gap: 6 }}>
                {health.recommendations.map((r, i) => (
                  <li key={i} style={{ fontSize: 13, color: "#a0a0c0", lineHeight: 1.5 }}>{r}</li>
                ))}
              </ul>
            </div>
          ) : (
            <p style={{ color: "#8888aa", fontSize: 13 }}>Loading health…</p>
          )}
        </div>
      </div>

      {/* Price ranges */}
      <div>
        <h3 style={{ margin: "0 0 12px", color: "#d0d0f0", fontSize: 15, fontWeight: 700 }}>Price Ranges</h3>
        {ranges.length > 0 ? <PriceRangeTable ranges={ranges} /> : <p style={{ color: "#8888aa" }}>Loading…</p>}
      </div>
    </div>
  );
}