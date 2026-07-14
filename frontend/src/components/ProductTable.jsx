import { useEffect, useState } from "react";
import { productsApi } from "../services/api";
import ProductForm from "./ProductForm";

const TH = ({ children }) => (
  <th style={{
    padding: "10px 14px", textAlign: "left", fontSize: 11,
    color: "#8888aa", letterSpacing: "0.08em", textTransform: "uppercase",
    borderBottom: "1px solid #2a2a4a", fontWeight: 600,
  }}>{children}</th>
);

const TD = ({ children, accent }) => (
  <td style={{
    padding: "12px 14px", fontSize: 14, color: accent || "#d0d0f0",
    borderBottom: "1px solid #1e1e3a",
  }}>{children}</td>
);

function StockBadge({ qty }) {
  const color = qty === 0 ? "#f87171" : qty < 10 ? "#fbbf24" : "#22d3a5";
  const label = qty === 0 ? "Out" : qty < 10 ? "Low" : "OK";
  return (
    <span style={{
      background: color + "22", color, border: `1px solid ${color}55`,
      borderRadius: 6, padding: "2px 8px", fontSize: 11, fontWeight: 600,
    }}>{label} · {qty}</span>
  );
}

export default function ProductTable() {
  const [products, setProducts] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState(null); // product object or null
  const [deleteId, setDeleteId] = useState(null);
  const LIMIT = 10;

  const load = () => {
    setLoading(true);
    setError(null);
    productsApi
      .list({ skip: page * LIMIT, limit: LIMIT, category: category || undefined })
      .then((data) => {
        setProducts(data);
        // backend doesn't return total count in list — use length heuristic
        if (data.length === LIMIT) setTotal((page + 1) * LIMIT + 1);
        else setTotal(page * LIMIT + data.length);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, [page, category]);

  const handleDelete = async (id) => {
    if (!window.confirm("Delete this product?")) return;
    try {
      await productsApi.remove(id);
      load();
    } catch (e) {
      alert("Delete failed: " + e.message);
    }
  };

  const handleSaved = () => {
    setShowForm(false);
    setEditing(null);
    load();
  };

  return (
    <div>
      {/* Toolbar */}
      <div style={{ display: "flex", gap: 12, marginBottom: 16, alignItems: "center", flexWrap: "wrap" }}>
        <input
          placeholder="Filter by category…"
          value={category}
          onChange={(e) => { setCategory(e.target.value); setPage(0); }}
          style={inputStyle}
        />
        <button
          onClick={() => { setEditing(null); setShowForm(true); }}
          style={btnStyle("#a78bfa")}
        >
          + Add Product
        </button>
      </div>

      {/* Form modal */}
      {showForm && (
        <ProductForm
          initial={editing}
          onSaved={handleSaved}
          onCancel={() => { setShowForm(false); setEditing(null); }}
        />
      )}

      {error && <p style={{ color: "#f87171", marginBottom: 10 }}>{error}</p>}

      {/* Table */}
      <div style={{ overflowX: "auto", borderRadius: 12, border: "1px solid #2a2a4a" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", background: "#13132a" }}>
          <thead>
            <tr>
              <TH>ID</TH>
              <TH>Name</TH>
              <TH>Category</TH>
              <TH>Stock</TH>
              <TH>Price</TH>
              <TH>Actions</TH>
            </tr>
          </thead>
          <tbody>
            {loading && (
              <tr><td colSpan={6} style={{ padding: 24, textAlign: "center", color: "#8888aa" }}>Loading…</td></tr>
            )}
            {!loading && products.length === 0 && (
              <tr><td colSpan={6} style={{ padding: 24, textAlign: "center", color: "#8888aa" }}>
                No products found. Add one to get started.
              </td></tr>
            )}
            {!loading && products.map((p) => (
              <tr key={p.id} style={{ transition: "background 0.15s" }}
                onMouseEnter={e => e.currentTarget.style.background = "#1a1a3a"}
                onMouseLeave={e => e.currentTarget.style.background = "transparent"}
              >
                <TD accent="#6666aa">#{p.id}</TD>
                <TD>{p.name}</TD>
                <TD accent="#a78bfa">{p.category}</TD>
                <TD><StockBadge qty={p.quantity} /></TD>
                <TD accent="#22d3a5">
                  ₹{p.price.toLocaleString("en-IN", { minimumFractionDigits: 2 })}
                </TD>
                <td style={{ padding: "12px 14px", borderBottom: "1px solid #1e1e3a" }}>
                  <div style={{ display: "flex", gap: 8 }}>
                    <button
                      onClick={() => { setEditing(p); setShowForm(true); }}
                      style={btnStyle("#60a5fa", true)}
                    >Edit</button>
                    <button
                      onClick={() => handleDelete(p.id)}
                      style={btnStyle("#f87171", true)}
                    >Delete</button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div style={{ display: "flex", gap: 10, marginTop: 14, alignItems: "center" }}>
        <button
          onClick={() => setPage(p => Math.max(0, p - 1))}
          disabled={page === 0}
          style={btnStyle("#8888aa", true)}
        >← Prev</button>
        <span style={{ color: "#8888aa", fontSize: 13 }}>Page {page + 1}</span>
        <button
          onClick={() => setPage(p => p + 1)}
          disabled={products.length < LIMIT}
          style={btnStyle("#8888aa", true)}
        >Next →</button>
      </div>
    </div>
  );
}

const inputStyle = {
  background: "#1a1a2e", border: "1px solid #2a2a4a", borderRadius: 8,
  color: "#d0d0f0", padding: "8px 14px", fontSize: 14, outline: "none",
  flex: 1, minWidth: 200,
};

const btnStyle = (color, small = false) => ({
  background: color + "22", border: `1px solid ${color}55`, color,
  borderRadius: 8, padding: small ? "6px 14px" : "9px 20px",
  fontSize: small ? 12 : 14, cursor: "pointer", fontWeight: 600,
  transition: "background 0.15s",
});