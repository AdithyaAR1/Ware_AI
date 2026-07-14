const BASE = "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  if (res.status === 204) return null;
  return res.json();
}

// ── Products  (prefix: /api/v1/products) ─────────────────────────────────────
export const productsApi = {
  list: (params = {}) => {
    const q = new URLSearchParams();
    if (params.skip !== undefined) q.set("skip", params.skip);
    if (params.limit !== undefined) q.set("limit", params.limit);
    if (params.category) q.set("category", params.category);
    if (params.min_price !== undefined) q.set("min_price", params.min_price);
    if (params.max_price !== undefined) q.set("max_price", params.max_price);
    return request(`/api/v1/products?${q}`);
  },
  get: (id) => request(`/api/v1/products/${id}`),
  create: (body) => request("/api/v1/products", { method: "POST", body: JSON.stringify(body) }),
  update: (id, body) => request(`/api/v1/products/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  remove: (id) => request(`/api/v1/products/${id}`, { method: "DELETE" }),
  lowStock: (threshold = 10) => request(`/api/v1/products/low-stock/${threshold}`),
  statistics: () => request("/api/v1/products/statistics/inventory"),
  bulkCreate: (products) =>
    request("/api/v1/products/bulk/create", { method: "POST", body: JSON.stringify({ products }) }),
  bulkUpdateQty: (updates) =>
    request("/api/v1/products/bulk/update-quantity", { method: "POST", body: JSON.stringify({ updates }) }),
};

// ── Dashboard  (prefix: /api/v1/dashboard) ───────────────────────────────────
export const dashboardApi = {
  stats: () => request("/api/v1/dashboard/stats"),
  detailed: () => request("/api/v1/dashboard/stats/detailed"),
  categories: () => request("/api/v1/dashboard/stats/by-category"),
  priceRanges: () => request("/api/v1/dashboard/stats/price-ranges"),
  health: () => request("/api/v1/dashboard/health"),
  summary: () => request("/api/v1/dashboard/summary"),
};

// ── AI  (prefix: /api/v1/ai) ─────────────────────────────────────────────────
export const aiApi = {
  query: (body) =>
    request("/api/v1/ai/query", { method: "POST", body: JSON.stringify(body) }),
  analyze: (analysis_type = "general") =>
    request("/api/v1/ai/analyze", { method: "POST", body: JSON.stringify({ analysis_type }) }),
  recommendations: () =>
    request("/api/v1/ai/recommendations", { method: "POST" }),
  predict: (days_ahead = 30) =>
    request(`/api/v1/ai/predict?days_ahead=${days_ahead}`, { method: "POST" }),
  report: (report_type = "executive_summary") =>
    request(`/api/v1/ai/report?report_type=${report_type}`, { method: "POST" }),
  health: () => request("/api/v1/ai/health"),
};

// ── App health ────────────────────────────────────────────────────────────────
export const appApi = {
  health: () => request("/health"),
};