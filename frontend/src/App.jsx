import { useState } from "react";
import Dashboard from "./pages/Dashboard";
import Inventory from "./pages/Inventory";
import AIChat    from "./components/AIChat";

const NAV = [
  { key: "dashboard", label: "Dashboard",    icon: "⬡" },
  { key: "inventory", label: "Inventory",    icon: "⊟" },
  { key: "ai",        label: "AI Assistant", icon: "◈" },
];

function NavItem({ item, active, onClick }) {
  return (
    <button
      onClick={onClick}
      style={{
        display: "flex", alignItems: "center", gap: 12,
        width: "100%", background: active ? "#a78bfa22" : "transparent",
        border: active ? "1px solid #a78bfa44" : "1px solid transparent",
        borderRadius: 10, padding: "11px 14px",
        color: active ? "#a78bfa" : "#8888aa",
        fontSize: 14, fontWeight: active ? 700 : 400,
        cursor: "pointer", textAlign: "left", transition: "all 0.15s",
      }}
    >
      <span style={{ fontSize: 18 }}>{item.icon}</span>
      {item.label}
    </button>
  );
}

export default function App() {
  const [page, setPage] = useState("dashboard");

  const pageMap = {
    dashboard: <Dashboard />,
    inventory: <Inventory />,
    ai:        <AIChat />,
  };

  return (
    <div style={{
      display: "flex", minHeight: "100vh",
      background: "#0a0a1a", color: "#d0d0f0",
      fontFamily: "'Inter', 'Segoe UI', system-ui, sans-serif",
    }}>
      {/* Sidebar */}
      <aside style={{
        width: 220, minHeight: "100vh", flexShrink: 0,
        background: "#0f0f24", borderRight: "1px solid #1e1e3a",
        display: "flex", flexDirection: "column", padding: "24px 14px", gap: 6,
      }}>
        {/* Logo */}
        <div style={{ padding: "4px 14px 20px", borderBottom: "1px solid #1e1e3a", marginBottom: 10 }}>
          <div style={{ fontSize: 16, fontWeight: 800, color: "#a78bfa", letterSpacing: "-0.02em" }}>
            WareAI
          </div>
          <div style={{ fontSize: 11, color: "#6666aa", marginTop: 2 }}>Inventory Management</div>
        </div>

        {NAV.map(item => (
          <NavItem
            key={item.key}
            item={item}
            active={page === item.key}
            onClick={() => setPage(item.key)}
          />
        ))}

        <div style={{ flex: 1 }} />
        <div style={{
          padding: "10px 14px", borderTop: "1px solid #1e1e3a",
          fontSize: 11, color: "#6666aa", lineHeight: 1.6,
        }}>
          Backend: localhost:8000<br />
          Model: qwen2.5-coder:7b
        </div>
      </aside>

      {/* Main content */}
      <main style={{
        flex: 1, padding: "32px 36px", overflowY: "auto", maxWidth: "calc(100vw - 220px)",
      }}>
        {pageMap[page]}
      </main>
    </div>
  );
}