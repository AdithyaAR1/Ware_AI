import { useState, useEffect } from "react";
import ReactMarkdown from "react-markdown";
import { aiApi } from "../services/api";

const QUICK = [
  { label: "Recommendations",   action: () => aiApi.recommendations(),        key: "recommendations" },
  { label: "Health Analysis",   action: () => aiApi.analyze("health"),         key: "analyze" },
  { label: "30-day Forecast",   action: () => aiApi.predict(30),               key: "predict" },
  { label: "Executive Report",  action: () => aiApi.report("executive_summary"), key: "report" },
];

function extractText(result, key) {
  if (!result) return "";
  if (key === "recommendations") {
    const r = result.recommendations || {};
    return Object.entries(r)
      .map(([section, lines]) => `**${section.replace(/_/g, " ")}**\n${(lines || []).join("\n")}`)
      .join("\n\n");
  }
  if (key === "analyze")  return result.analysis   || JSON.stringify(result, null, 2);
  if (key === "predict")  return result.prediction || JSON.stringify(result, null, 2);
  if (key === "report")   return result.report      || JSON.stringify(result, null, 2);
  if (result.response)    return result.response;
  return JSON.stringify(result, null, 2);
}

function Message({ role, text }) {
  const isAI = role === "ai";
  return (
    <div style={{
      alignSelf: isAI ? "flex-start" : "flex-end",
      maxWidth: "85%",
    }}>
      <div style={{
        background: isAI ? "#1a1a2e" : "#a78bfa22",
        border: `1px solid ${isAI ? "#2a2a4a" : "#a78bfa44"}`,
        borderRadius: isAI ? "4px 14px 14px 14px" : "14px 4px 14px 14px",
        padding: "12px 16px",
        color: "#d0d0f0",
        fontSize: 14,
        lineHeight: 1.65,
        wordBreak: "break-word",
      }}>
        {isAI ? (
  <ReactMarkdown>{text}</ReactMarkdown>
) : (
  text
)}
      </div>
      <span style={{ fontSize: 11, color: "#6666aa", marginTop: 4, display: "block",
        textAlign: isAI ? "left" : "right" }}>
        {isAI ? "AI" : "You"}
      </span>
    </div>
  );
}

export default function AIChat() {
  const [messages, setMessages] = useState([
    { role: "ai", text: "Ask me anything about your inventory — stock levels, reorder suggestions, forecasts, or reports." }
  ]);
  const [input, setInput]     = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError]     = useState(null);
  const [aiStatus, setAiStatus] = useState(null); // null | "online" | "offline"

  const push = (role, text) => setMessages(prev => [...prev, { role, text }]);

  const checkHealth = async () => {
    try {
      const h = await aiApi.health();
      setAiStatus(h.available ? "online" : "offline");
    } catch {
      setAiStatus("offline");
    }
  };

  //health check
  useEffect(() => {
  checkHealth();
}, []);

  const sendQuery = async (text) => {
    if (!text.trim() || loading) return;
    push("user", text);
    setInput("");
    setLoading(true);
    setError(null);
    try {
      const result = await aiApi.query({
        query: text,
        include_low_stock: true,
        include_products: false,
        temperature: 0.7,
        max_tokens: 512,
      });
      push("ai", result.response || "No response.");
    } catch (e) {
      setError(e.message);
      push("ai", `⚠ Error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  const runQuick = async (btn) => {
    if (loading) return;
    push("user", btn.label);
    setLoading(true);
    setError(null);
    try {
      const result = await btn.action();
      push("ai", extractText(result, btn.key));
    } catch (e) {
      push("ai", `⚠ Error: ${e.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{
      display: "flex", flexDirection: "column", height: "calc(100vh - 160px)",
      background: "#13132a", border: "1px solid #2a2a4a", borderRadius: 16, overflow: "hidden",
    }}>
      {/* Header */}
      <div style={{
        padding: "16px 20px", borderBottom: "1px solid #2a2a4a",
        display: "flex", alignItems: "center", gap: 12,
      }}>
        <span style={{ fontSize: 18, fontWeight: 700, color: "#d0d0f0" }}>AI Assistant</span>
        <span style={{
          fontSize: 11, padding: "2px 10px", borderRadius: 20, fontWeight: 600,
          background: aiStatus === "online" ? "#22d3a522" : aiStatus === "offline" ? "#f8717122" : "#8888aa22",
          color: aiStatus === "online" ? "#22d3a5" : aiStatus === "offline" ? "#f87171" : "#8888aa",
          border: `1px solid ${aiStatus === "online" ? "#22d3a544" : aiStatus === "offline" ? "#f8717144" : "#8888aa44"}`,
        }}>
          {aiStatus === "online" ? "● Ollama online" : aiStatus === "offline" ? "● Ollama offline" : "● Checking…"}
        </span>
      </div>

      {/* Quick actions */}
      <div style={{ display: "flex", gap: 8, padding: "10px 16px", flexWrap: "wrap", borderBottom: "1px solid #1e1e3a" }}>
        {QUICK.map(btn => (
          <button
            key={btn.key}
            onClick={() => runQuick(btn)}
            disabled={loading}
            style={{
              background: "#1a1a2e", border: "1px solid #3a3a5a",
              color: "#a78bfa", borderRadius: 20, padding: "5px 14px",
              fontSize: 12, cursor: loading ? "not-allowed" : "pointer", fontWeight: 600,
            }}
          >{btn.label}</button>
        ))}
      </div>

      {/* Messages */}
      <div style={{
        flex: 1, overflowY: "auto", padding: 20,
        display: "flex", flexDirection: "column", gap: 14,
      }}>
        {messages.map((m, i) => <Message key={i} role={m.role} text={m.text} />)}
        {loading && (
          <div style={{ alignSelf: "flex-start", color: "#8888aa", fontSize: 13 }}>
            <span style={{ animation: "pulse 1.2s infinite" }}>AI is thinking…</span>
          </div>
        )}
      </div>

      {/* Input */}
      <div style={{
        padding: "12px 16px", borderTop: "1px solid #2a2a4a",
        display: "flex", gap: 10,
      }}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendQuery(input); } }}
          placeholder="Ask about stock levels, reorders, trends…"
          style={{
            flex: 1, background: "#0f0f24", border: "1px solid #2a2a4a",
            borderRadius: 10, color: "#d0d0f0", padding: "10px 14px",
            fontSize: 14, outline: "none",
          }}
        />
        <button
          onClick={() => sendQuery(input)}
          disabled={loading || !input.trim()}
          style={{
            background: "#a78bfa33", border: "1px solid #a78bfa88",
            color: "#a78bfa", borderRadius: 10, padding: "10px 20px",
            fontSize: 14, fontWeight: 700,
            cursor: loading || !input.trim() ? "not-allowed" : "pointer",
          }}
        >Send</button>
      </div>
    </div>
  );
}