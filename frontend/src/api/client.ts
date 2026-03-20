import { useState, useEffect, useCallback, useRef } from "react";
import type { DashboardData } from "../types/dashboard";

const API_BASE = "/api";
const REFRESH_INTERVAL_MS = 45_000;

export async function fetchDashboard(
  mode: "swing" | "day"
): Promise<DashboardData> {
  const res = await fetch(`${API_BASE}/dashboard?mode=${mode}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export function useDashboard(mode: "swing" | "day") {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const dataRef = useRef<DashboardData | null>(null);

  // Keep dataRef in sync so the callback always sees latest data
  dataRef.current = data;

  const refetch = useCallback(async () => {
    const hasExistingData = dataRef.current !== null;
    if (hasExistingData) {
      setIsRefreshing(true);
    }
    try {
      const result = await fetchDashboard(mode);
      setData(result);
      setError(null);
      setLastUpdated(new Date());
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Failed to fetch dashboard";
      // On refresh errors, keep stale data but surface the error
      setError(hasExistingData ? `Refresh failed: ${message}` : message);
    } finally {
      setLoading(false);
      setIsRefreshing(false);
    }
  }, [mode]);

  useEffect(() => {
    setLoading(true);
    setError(null);
    refetch();

    intervalRef.current = setInterval(refetch, REFRESH_INTERVAL_MS);

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [refetch]);

  return { data, loading, isRefreshing, error, refetch, lastUpdated };
}
