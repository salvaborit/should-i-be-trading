import React from "react";

interface ModeToggleProps {
  mode: "swing" | "day";
  onModeChange: (mode: "swing" | "day") => void;
}

const btnBase: React.CSSProperties = {
  background: "none",
  border: "none",
  fontFamily: "var(--font-mono)",
  fontSize: "var(--font-size-sm)",
  cursor: "pointer",
  padding: "6px 16px",
  borderBottom: "2px solid transparent",
  transition: "color 0.2s, border-color 0.2s",
};

export default function ModeToggle({ mode, onModeChange }: ModeToggleProps) {
  return (
    <div style={{ display: "flex", gap: 0 }}>
      <button
        style={{
          ...btnBase,
          color: mode === "swing" ? "var(--green)" : "var(--text-muted)",
          borderBottomColor:
            mode === "swing" ? "var(--green)" : "transparent",
          fontWeight: mode === "swing" ? 600 : 400,
        }}
        onClick={() => onModeChange("swing")}
      >
        Swing
      </button>
      <button
        style={{
          ...btnBase,
          color: mode === "day" ? "var(--green)" : "var(--text-muted)",
          borderBottomColor:
            mode === "day" ? "var(--green)" : "transparent",
          fontWeight: mode === "day" ? 600 : 400,
        }}
        onClick={() => onModeChange("day")}
      >
        Day
      </button>
    </div>
  );
}
