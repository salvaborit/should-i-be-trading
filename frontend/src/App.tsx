import { useState } from "react";
import { useDashboard } from "./api/client";
import Layout from "./components/Layout";

function App() {
  const [mode, setMode] = useState<"swing" | "day">("swing");
  const { data, loading, isRefreshing, error, refetch, lastUpdated } =
    useDashboard(mode);

  if (loading && !data) {
    return (
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          height: "100vh",
          gap: 16,
        }}
      >
        <div
          style={{
            width: 40,
            height: 40,
            border: "3px solid var(--border)",
            borderTop: "3px solid var(--green)",
            borderRadius: "50%",
            animation: "spin 1s linear infinite",
          }}
        />
        <span
          style={{
            color: "var(--text-secondary)",
            fontSize: "var(--font-size-sm)",
          }}
        >
          Loading market data...
        </span>
        <style>{`
          @keyframes spin {
            from { transform: rotate(0deg); }
            to { transform: rotate(360deg); }
          }
        `}</style>
      </div>
    );
  }

  if (error && !data) {
    return (
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          height: "100vh",
          gap: 16,
        }}
      >
        <span
          style={{
            color: "var(--red)",
            fontSize: "var(--font-size-lg)",
            fontWeight: 600,
          }}
        >
          Connection Error
        </span>
        <span
          style={{
            color: "var(--text-secondary)",
            fontSize: "var(--font-size-sm)",
            maxWidth: 400,
            textAlign: "center",
          }}
        >
          {error}
        </span>
        <button
          onClick={refetch}
          style={{
            marginTop: 8,
            background: "none",
            border: "1px solid var(--green)",
            color: "var(--green)",
            padding: "8px 24px",
            borderRadius: 4,
            cursor: "pointer",
            fontFamily: "var(--font-mono)",
            fontSize: "var(--font-size-sm)",
          }}
        >
          Retry
        </button>
      </div>
    );
  }

  return (
    <>
      {data && (
        <Layout
          data={data}
          mode={mode}
          onModeChange={setMode}
          onRefresh={refetch}
          lastUpdated={lastUpdated}
          isRefreshing={isRefreshing}
        />
      )}
      {error && data && (
        <div
          style={{
            position: "fixed",
            bottom: 16,
            right: 16,
            background: "var(--red-dim)",
            border: "1px solid var(--red)",
            borderRadius: 4,
            padding: "8px 16px",
            fontSize: "var(--font-size-xs)",
            color: "var(--red)",
            zIndex: 1000,
          }}
        >
          Refresh failed: {error}
        </div>
      )}
    </>
  );
}

export default App;
