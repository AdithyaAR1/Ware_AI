import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";

// Minimal global reset — no external CSS file needed
const style = document.createElement("style");
style.textContent = `
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #0a0a1a; color: #d0d0f0; }
  ::-webkit-scrollbar { width: 6px; }
  ::-webkit-scrollbar-track { background: #0f0f24; }
  ::-webkit-scrollbar-thumb { background: #2a2a4a; border-radius: 3px; }
  input[type=number]::-webkit-inner-spin-button { opacity: 0.4; }
  @keyframes pulse { 0%,100% { opacity:1; } 50% { opacity:0.4; } }
`;
document.head.appendChild(style);

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>
);