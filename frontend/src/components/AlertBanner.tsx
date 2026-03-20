import type { AlertData } from "../types/dashboard";

interface AlertBannerProps {
  alert: AlertData | null;
}

function alertText(alert: AlertData): string {
  const eventName = alert.event;
  const days = alert.days_until;
  const dayStr = days === 1 ? "1 day" : `${days} days`;
  return `${eventName} in ${dayStr} \u2014 volatility may increase`;
}

export default function AlertBanner({ alert }: AlertBannerProps) {
  if (!alert) return null;

  return (
    <div
      style={{
        background: "var(--amber-dim)",
        borderLeft: "4px solid var(--amber)",
        padding: "10px 16px",
        marginBottom: 8,
        display: "flex",
        alignItems: "center",
        gap: 10,
        fontSize: "var(--font-size-sm)",
        borderRadius: "0 var(--panel-radius) var(--panel-radius) 0",
      }}
    >
      <span
        style={{
          fontSize: "var(--font-size-lg)",
          animation: "pulse-alert 2s ease-in-out infinite",
        }}
      >
        {"\u26A0"}
      </span>
      <span style={{ color: "var(--amber)", fontWeight: 500 }}>
        {alertText(alert)}
      </span>
      <style>{`
        @keyframes pulse-alert {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.4; }
        }
      `}</style>
    </div>
  );
}
