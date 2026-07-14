import { useState } from "react";
import { productsApi } from "../services/api";

const field = (label, key, type, placeholder, state, setState, error) => (
  <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
    <label style={{ fontSize: 12, color: "#8888aa", letterSpacing: "0.06em", textTransform: "uppercase" }}>
      {label}
    </label>
    <input
      type={type}
      placeholder={placeholder}
      value={state[key] ?? ""}
      min={type === "number" ? 0 : undefined}
      step={key === "price" ? "0.01" : undefined}
      onChange={(e) =>
        setState((prev) => ({
          ...prev,
          [key]: type === "number" ? (e.target.value === "" ? "" : Number(e.target.value)) : e.target.value,
        }))
      }
      style={{
        background: "#0f0f24", border: `1px solid ${error ? "#f87171" : "#2a2a4a"}`,
        borderRadius: 8, color: "#d0d0f0", padding: "10px 14px", fontSize: 14, outline: "none",
      }}
    />
    {error && <span style={{ fontSize: 11, color: "#f87171" }}>{error}</span>}
  </div>
);

export default function ProductForm({ initial, onSaved, onCancel }) {
  const isEdit = !!initial;

  const [form, setForm] = useState({
    name:     initial?.name     ?? "",
    category: initial?.category ?? "",
    quantity: initial?.quantity ?? "",
    price:    initial?.price    ?? "",
  });
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [serverError, setServerError] = useState(null);

  const validate = () => {
    const e = {};
    if (!form.name.trim())     e.name     = "Name is required";
    if (!form.category.trim()) e.category = "Category is required";
    if (form.quantity === "" || form.quantity < 0) e.quantity = "Quantity must be ≥ 0";
    if (form.price === ""     || form.price < 0)    e.price    = "Price must be ≥ 0";
    return e;
  };

  const handleSubmit = async () => {
    const e = validate();
    if (Object.keys(e).length) { setErrors(e); return; }
    setSaving(true);
    setServerError(null);
    try {
      if (isEdit) {
        await productsApi.update(initial.id, form);
      } else {
        await productsApi.create(form);
      }
      onSaved();
    } catch (err) {
      setServerError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    // Backdrop
    <div
      onClick={(e) => { if (e.target === e.currentTarget) onCancel(); }}
      style={{
        position: "fixed", inset: 0, background: "#00000088",
        display: "flex", alignItems: "center", justifyContent: "center", zIndex: 100,
      }}
    >
      <div style={{
        background: "#13132a", border: "1px solid #2a2a4a", borderRadius: 16,
        padding: 32, width: "100%", maxWidth: 440, display: "flex", flexDirection: "column", gap: 18,
      }}>
        <h2 style={{ margin: 0, color: "#d0d0f0", fontSize: 18, fontWeight: 700 }}>
          {isEdit ? `Edit — ${initial.name}` : "Add Product"}
        </h2>

        {field("Product Name",   "name",     "text",   "e.g. USB-C Hub",   form, setForm, errors.name)}
        {field("Category",       "category", "text",   "e.g. Electronics", form, setForm, errors.category)}
        {field("Quantity",       "quantity", "number", "0",                form, setForm, errors.quantity)}
        {field("Price (₹)",      "price",    "number", "0.00",             form, setForm, errors.price)}

        {serverError && (
          <p style={{ margin: 0, color: "#f87171", fontSize: 13 }}>{serverError}</p>
        )}

        <div style={{ display: "flex", gap: 10, marginTop: 4 }}>
          <button
            onClick={handleSubmit}
            disabled={saving}
            style={{
              flex: 1, background: "#a78bfa33", border: "1px solid #a78bfa88",
              color: "#a78bfa", borderRadius: 8, padding: "10px 0",
              fontSize: 14, fontWeight: 700, cursor: saving ? "not-allowed" : "pointer",
            }}
          >
            {saving ? "Saving…" : isEdit ? "Save Changes" : "Create Product"}
          </button>
          <button
            onClick={onCancel}
            style={{
              background: "transparent", border: "1px solid #2a2a4a",
              color: "#8888aa", borderRadius: 8, padding: "10px 18px",
              fontSize: 14, cursor: "pointer",
            }}
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}